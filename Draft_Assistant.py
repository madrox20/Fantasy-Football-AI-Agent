"""
Yahoo Fantasy Draft Gemini Assistant
-------------------------------------
Sits idle until you press a hotkey, then screenshots your primary monitor,
sends it to Gemini along with your league rules, and prints pick
recommendations to the terminal. No polling, no wasted API calls.

SETUP (see README.md / chat instructions):
  1. pip install google-genai pillow keyboard
  2. Set your API key as an environment variable (never hardcode it):
       macOS/Linux:  export GEMINI_API_KEY="your-real-key"
       Windows CMD:  set GEMINI_API_KEY=your-real-key
       Windows PS:   $env:GEMINI_API_KEY="your-real-key"
  3. python draft_assistant.py
  4. Alt-tab to your Yahoo Draft Room. Whenever you want advice, press the
     hotkey (default: spacebar). Press 'q' to quit.

NOTE: On macOS, the 'keyboard' library needs Accessibility permission
(System Settings > Privacy & Security > Accessibility > allow your terminal
app). On Linux, global hotkeys usually require running with sudo.
"""

import os
from datetime import datetime

import keyboard
from google import genai
from google.genai import types
try:
    import winsound  # Windows-only; used for audible confirmation beeps
    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False


def beep(freq=1000, duration=150):
    """Plays a short beep on Windows so you know the hotkey registered,
    without needing to look at the terminal."""
    if HAS_WINSOUND:
        winsound.Beep(freq, duration)

# ==============================================================================
# CONFIGURATION SETTINGS
# ==============================================================================
# Never hardcode API keys in source code. Set this in your shell/environment.
API_KEY = os.environ.get("GEMINI_API_KEY")

# Optional: path to a rankings/ADP/cheat-sheet PDF to give the AI real reference
# data instead of relying only on its training knowledge. Keep it short (1-3
# pages) — it gets sent with EVERY request, so a huge PDF slows every response.
# Leave as None to skip this entirely.
CHEAT_SHEET_PDF_PATH = None  # e.g. r"C:\Users\Might\Downloads\files\rankings.pdf"

LEAGUE_CONTEXT = """
League Rules & Scoring (Aaron's Amazing League, Yahoo, Head-to-Head, 10 teams):
- Roster: QB, WR, WR, RB, RB, TE, W/R/T (1 flex), K, DEF, 6 BN, 2 IR
- Shallow 10-team format: waiver wire replacement level is strong. Do not overvalue
  mediocre depth; prioritize elite, high-ceiling difference-makers at RB/WR early.
- Playoffs: 6 of 10 teams make it (weeks 15-17). No median-score games, so wins
  matter every week from Week 1 - do not punt early weeks for "long game" builds.

SCORING NUANCES THAT CHANGE PLAYER VALUE VS. DEFAULT LEAGUES:
- Passing TDs = 6pts (not the usual 4). Elite and dual-threat/rushing QBs get a
  real bump even though this is a 1-QB league. Do not undervalue a top-5 QB falling.
- Full PPR (1pt/reception). Target share and reception volume matter a lot -
  pass-catching RBs and high-target WRs/TEs are worth more than raw yardage backs.
- Rushing/Receiving TDs = 6pts, with yardage bonuses at 100/150/200 (rush & rec)
  and 300/400/500 (pass). This rewards true bell-cow workhorses and boom-week
  ceiling players over compilers who rack up empty volume.
- INTs = -2 and Fumbles Lost = -2 (harsher than Yahoo default -1). Turnover-prone
  players (e.g. some deep-ball gunslinger QBs, high-fumble RBs) lose some value -
  weight efficiency/ball security as a mild negative modifier, not just weekly ceiling.
- DEF scoring is unusually strong: sacks = 2pts (double default), and points-allowed
  swings from +10 (shutout) to -4 (35+ allowed). A defense with a good pass rush
  facing a bad offense is a real streaming weapon, not just a late-round afterthought -
  factor upcoming matchup quality into DEF recommendations, not just season-long rank.
- Kickers score on makes across all distance ranges plus PATs - largely
  matchup-independent, deprioritize until very late regardless of team.

Target Strategy: Value-based drafting adjusted for the scoring above. Prioritize
elite RB/WR difference-makers early, lean toward players who catch passes and
score TDs efficiently, be willing to take a top-tier rushing/high-volume passing
QB if one falls past ADP given the 6pt TD bonus, and do not draft K/DEF before
the value tier for start-caliber skill players has dried up.
"""

PROMPT_TEXT = """
Act as an expert fantasy football draft strategist and co-owner of my team.
I have ~60 SECONDS to pick, so be fast and decisive — no essays.

Analyze the attached Yahoo Draft Room screenshot. If a reference PDF (rankings/
ADP/tiers) is also attached, use it as your primary source for player rankings
and tiers instead of relying purely on general knowledge — it's more current.

- Read available players and my current roster/open slots. Don't invent players
  or stats you can't actually see on screen.
- Judge positional scarcity (tier about to drop off / run happening) and my
  roster construction (what I already have plenty of vs. what's thin).
- No K/DEF unless very late. Weigh full-PPR pass-catchers and 6pt-TD-efficient
  players higher than turnover-prone volume players (this league: -2 INT/fumble).
- Estimate how many picks until my next turn (from the draft order/pick number
  visible on screen). Predict which position is most likely to thin out or run
  dry by then, so I know what to prioritize this pick vs. what I can safely wait on.

Output ONLY this, nothing else — no headers beyond what's shown, no board recap,
no reasoning paragraphs, each reason under 8 words:

1. [Player] ([Pos]-[Team]) — [FILL NEED or BPA] — [reason]
2. [Player] ([Pos]-[Team]) — [FILL NEED or BPA] — [reason]
3. [Player] ([Pos]-[Team]) — [FILL NEED or BPA] — [reason]
4. [Player] ([Pos]-[Team]) — [FILL NEED or BPA] — [reason]
UPSIDE SWING: [Player] ([Pos]-[Team]) — [reason]
NEXT PICK: [what position/tier to prioritize when it's my turn again, ≤12 words]

If the available players list isn't visible (wrong tab), reply with only:
"Click Players tab" — nothing else.
"""


def setup_gemini_client():
    """Initializes and configures the Google GenAI Client."""
    if not API_KEY:
        print("[!] ERROR: GEMINI_API_KEY environment variable is not set.")
        print("    Set it before running, e.g.:")
        print('    macOS/Linux:  export GEMINI_API_KEY="your-real-key"')
        print("    Windows CMD:  set GEMINI_API_KEY=your-real-key")
        return None
    return genai.Client(api_key=API_KEY)


def capture_screen():
    """Captures a full screenshot of the primary monitor using Pillow."""
    try:
        from PIL import ImageGrab
    except ImportError:
        print("[!] ERROR: Pillow is not installed. Run: pip install pillow")
        return None

    try:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Capturing screen...")
        return ImageGrab.grab()
    except Exception as e:
        # On Linux, ImageGrab often needs an X11 display / extra deps.
        print(f"[!] ERROR: Screen capture failed ({e}).")
        print("    On Linux you may need: sudo apt install scrot")
        return None


def load_cheat_sheet():
    """Loads the optional reference PDF once at startup, if configured."""
    if not CHEAT_SHEET_PDF_PATH:
        return None
    try:
        with open(CHEAT_SHEET_PDF_PATH, "rb") as f:
            pdf_bytes = f.read()
        print(f"[*] Loaded cheat sheet PDF: {CHEAT_SHEET_PDF_PATH} ({len(pdf_bytes)} bytes)")
        return types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf")
    except FileNotFoundError:
        print(f"[!] WARNING: Cheat sheet PDF not found at {CHEAT_SHEET_PDF_PATH} — continuing without it.")
        return None
    except Exception as e:
        print(f"[!] WARNING: Could not load cheat sheet PDF ({e}) — continuing without it.")
        return None


def get_draft_advice(client, model_id, config, full_prompt, cheat_sheet_part):
    """Captures the screen and requests analysis, on demand."""
    # Immediate low beep + print confirms the key press was registered,
    # even before the API call finishes.
    beep(freq=800, duration=120)
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Hotkey pressed — capturing screen...")

    img = capture_screen()
    if not img:
        return

    print("[*] Analyzing draft room layout with Gemini... (please wait)")
    try:
        contents = [img, full_prompt]
        if cheat_sheet_part:
            contents.append(cheat_sheet_part)

        response = client.models.generate_content(
            model=model_id,
            contents=contents,
            config=config,
        )
        # Higher beep = advice is ready, glance at the terminal now.
        beep(freq=1400, duration=200)
        print(f"\n--- {datetime.now().strftime('%I:%M:%S %p')} ---")
        print(response.text.strip())
        print(f"--- press '=' for next update, 'q' to quit ---\n")
    except Exception as api_err:
        beep(freq=300, duration=400)  # low error tone
        print(f"[!] API Error during generation: {api_err}")


def run_draft_assistant():
    """Waits for a hotkey press, then analyzes the current draft screen."""
    client = setup_gemini_client()
    if not client:
        return

    cheat_sheet_part = load_cheat_sheet()

    HOTKEY = "="
    QUIT_KEY = "q"

    print("==========================================================")
    print("      YAHOO FANTASY FOOTBALL GEMINI DRAFT ASSISTANT       ")
    print("==========================================================")
    print("[*] Script started successfully. THIS TERMINAL WINDOW IS RUNNING.")
    print("[*] Make sure your Yahoo Draft window is visible on your primary monitor.")
    print(f"[*] Press '{HOTKEY}' anytime (even while Yahoo is focused) to get draft advice.")
    print(f"[*] Press '{QUIT_KEY}' to quit.")
    if HAS_WINSOUND:
        print("[*] You'll hear a low beep when a key press registers, a high beep when advice is ready.")
    print()
    beep(freq=1000, duration=150)  # startup confirmation beep

    full_prompt = f"{LEAGUE_CONTEXT}\n\n{PROMPT_TEXT}"
    model_id = "gemini-3.6-flash"

    config = types.GenerateContentConfig(
        temperature=1.0,
        top_p=0.95,
    )

    keyboard.add_hotkey(
        HOTKEY, lambda: get_draft_advice(client, model_id, config, full_prompt, cheat_sheet_part)
    )

    print(f"[*] Listening for '{HOTKEY}'... this window will stay quiet until you press it.\n")
    keyboard.wait(QUIT_KEY)
    beep(freq=500, duration=300)
    print("\n[*] Draft assistant shut down gracefully. Good luck in your league!")


if __name__ == "__main__":
    run_draft_assistant()
