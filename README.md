# SafePlate

Food ordering through an AI assistant, over MCP. Built for India AI Open, Round 2 (Twiggy Genie).

**Status:** database tables and seeding work. No API yet.

## Run it (Windows, PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r backend\requirements.txt
cd backend
..\.venv\Scripts\python -m app.seed      # load the dataset
..\.venv\Scripts\python -m pytest        # run the tests
```

Without `DATABASE_URL` in `.env`, a local SQLite file `safeplate.db` is used.

## Parts

- Commerce API (FastAPI, Postgres)
- MCP server at `/mcp`
- Genie web app (React)

## Data

`data/twiggy_genie_v1/` holds the organisers' dataset. Its own README describes the fields.
