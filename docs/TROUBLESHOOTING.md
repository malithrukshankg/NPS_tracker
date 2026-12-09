# Troubleshooting

Back to the [README](../README.md).

| Problem | Fix |
|---|---|
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or skip activating and call `.venv\Scripts\python.exe` and `.venv\Scripts\streamlit.exe` directly. |
| `Activate.ps1` opens in Notepad | You're in Command Prompt, not PowerShell. Use `.venv\Scripts\activate.bat`. |
| `No .sav file found in data` | The `.sav` is missing from `data/`. It's in the repo, so check the clone is complete. |
| Your own `.sav` is in `data/` but the log says `Data file: Corvale Consumer Pulse Oct26.sav` | Your file's modified time is older than the supplied file's. See step 2 of [Test with your own .sav file](TESTING_YOUR_OWN_FILE.md#steps). |
| Exit 2, or the app says "Can't load the data" | A file in `inputs/` is missing, or `config/bank_codes.yml` has a typo. The message names the file. |
| The app shows only grey placeholder bars | Usually a stale Streamlit cookie, often left by another Streamlit app on `localhost` (browsers share cookies across ports). Delete the cookies for `localhost`, or open http://127.0.0.1:8501 or an incognito window. Run one Streamlit app at a time. |
| `ModuleNotFoundError` when running a script | Run commands from the repo root, with the environment activated. |
| Port 8501 is already in use | Another Streamlit is running. Stop it with Ctrl+C, or run `streamlit run src/app.py --server.port 8502`. |
