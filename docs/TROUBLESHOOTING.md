# Troubleshooting

Back to the [README](../README.md).

| Problem | Fix |
|---|---|
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or skip activating and call `.venv\Scripts\python.exe` and `.venv\Scripts\streamlit.exe` directly. |
| `Activate.ps1` opens in Notepad | You're in Command Prompt, not PowerShell. Use `.venv\Scripts\activate.bat`. |
| `No .sav file found in data` | The `.sav` is missing from `data/`. It's in the repo, so check the clone is complete. |
| Your own `.sav` is in `data/` but the log says `Data file: Corvale Consumer Pulse Oct26.sav` | Your file's modified time is older than the supplied file's. See step 2 of [Test with your own .sav file](TESTING_YOUR_OWN_FILE.md#steps). |
| Exit 2, or the app says "Can't load the data" | A file in `inputs/` is missing, or `config/bank_codes.yml` has a typo. The message names the file. |
| The app shows only grey placeholder bars | A stale Streamlit cookie. See [below](#the-app-shows-only-grey-placeholder-bars). |
| `ModuleNotFoundError` when running a script | Run commands from the repo root, with the environment activated. |
| Port 8501 is already in use | Another Streamlit is running. Stop it with Ctrl+C, or run `streamlit run src/app.py --server.port 8502`. |

## The app shows only grey placeholder bars

The page loads but never fills in: you see grey bars where the month
selector, checks and figures should be.

**Cause:** a stale Streamlit cookie in your browser. It is usually left by
another Streamlit app you ran on `localhost` earlier. Browsers share cookies
across ports, so a cookie from an app on port 8501 or 8502 also reaches this
one and stops the page connecting.

**Fix**, quickest first:

1. Open http://127.0.0.1:8501 instead of `localhost`. The browser treats it
   as a different site, so the old cookie isn't sent.
2. Or open the page in a private or incognito window.
3. To fix it for good, delete the cookies for `localhost`:
   - **Chrome / Edge:** open `localhost:8501`, click the icon left of the
     address, choose *Cookies and site data* (Edge: *Cookies*), remove the
     `localhost` entries, then reload.
   - **Firefox:** click the padlock left of the address, choose *Clear
     cookies and site data*, then reload.

Run one Streamlit app at a time to stop it happening again.
