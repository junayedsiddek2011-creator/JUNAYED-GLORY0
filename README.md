# JUNAYED TCP WEB

Flask web control panel around the supplied BRYAN CODEX TCP bot source.

## Railway deployment
1. Upload this folder to a GitHub repository.
2. In Railway choose New Project -> Deploy from GitHub Repo.
3. Add a persistent volume mounted at `/app/data` (recommended; stores users, private bot workspaces and logs).
4. Set variables:
   - `SECRET_KEY`: a long random secret
   - `DATA_DIR`: `/app/data`
   - `MAX_ACTIVE_BOTS`: `10` (10 concurrent bot processes; confirm Railway resources can handle this)
5. Deploy. Open the generated domain and register an account.

## Important
- The uploaded `.env` and `accounts.json` were intentionally excluded because they may contain private credentials.
- Each user receives an isolated copy of the bot source and a private accounts.json.
- This panel launches the supplied `main.py` as a separate process. A successful process launch does NOT guarantee game login or server compatibility; check Live Console Logs.
- The bot's original BRYAN CODEX / BRYAN CODER credit files are retained.
- Railway ephemeral storage is lost on redeploy/restart unless a persistent volume is mounted.
- Start with a low `MAX_ACTIVE_BOTS`; each bot process may use significant RAM/CPU.
- Only use game accounts you own or are authorized to access. Review the game's rules before operating automation.
