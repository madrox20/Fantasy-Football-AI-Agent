# Fantasy-Football-AI-Agent
For those of you like me, who may need help drafting during this 2026-2027 fantasy football season, this bot scans your screen and gives you a top 5 players based off of your current team. 

This is a hotkey-triggered draft assistant for Yahoo Fantasy Football. Press a key during your live draft, and it screenshots your screen, sends it to Google's Gemini AI along with your league's scoring rules, and prints ranked pick recommendations straight to your terminal — no polling, no wasted API calls.

## Features

- **On-demand, not automatic** — sits idle until you press a hotkey (default: `=`), so it only runs when you actually want advice
- **Audible confirmation beeps** — low beep when your key press registers, high beep when advice is ready, so you don't need to babysit the terminal
- **Roster-aware recommendations** — reads your current roster and open slots straight off the screenshot and factors positional need into every suggestion
- **Best-player-available vs. fill-need, explicitly labeled** for every pick
- **Optional PDF grounding** — attach a rankings/ADP cheat sheet PDF so recommendations are grounded in real reference data, not just the model's training knowledge

## Setup

1. **Install Python 3.10+** from [python.org](https://www.python.org/downloads/) if you don't already have it. On Windows, check "Add Python to PATH" during install.

2. **Install dependencies:**
   ```bash
   pip install google-genai pillow keyboard
   ```

3. **Get a Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey). Never commit this key to GitHub or hardcode it in the script — always use an environment variable.

4. **Set your API key as an environment variable:**

   macOS/Linux:
   ```bash
   export GEMINI_API_KEY="your-real-key"
   ```

   Windows (Command Prompt):
   ```cmd
   set GEMINI_API_KEY=your-real-key
   ```

   Windows (PowerShell):
   ```powershell
   $env:GEMINI_API_KEY="your-real-key"
   ```

   > This only lasts for your current terminal session. You'll need to re-set it each time you open a new terminal, unless you add it to your system's permanent environment variables.

5. **(Optional) Add a rankings cheat sheet:** open `draft_assistant.py`, find `CHEAT_SHEET_PDF_PATH = None` near the top, and point it at a short (1–3 page) rankings/ADP PDF. Keep it short — it's sent along with every request.

6. **Edit your league settings:** update the `LEAGUE_CONTEXT` block in `draft_assistant.py` with your own scoring rules, roster slots, and strategy notes.

## Running it

```bash
python draft_assistant.py
```

Alt-tab to your Yahoo Draft Room. Whenever you want advice, press `=` (even while the browser is focused — it's a global hotkey). Press `q` to quit.

## Platform notes

- **macOS:** the `keyboard` library needs Accessibility permission (System Settings → Privacy & Security → Accessibility → allow your terminal app), or global hotkeys won't register.
- **Linux:** global hotkeys usually require running with `sudo`.
- **Windows:** run Command Prompt as Administrator for the hotkey to register reliably.

## Security

- **Never hardcode your API key** in the script or commit it to version control. This project reads it exclusively from the `GEMINI_API_KEY` environment variable.
- If you ever accidentally expose your key (e.g. paste it somewhere public), revoke it immediately in Google AI Studio and generate a new one.

## Disclaimer

This is a personal tool for casual fantasy football drafting, not a guarantee of draft success. AI-generated recommendations should supplement your own judgment, not replace it.
