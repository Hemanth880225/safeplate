# SafePlate

Food ordering through an AI assistant, over MCP. Built for India AI Open, Round 2 (Twiggy Genie).

**Status:** login, food search, cart, orders, order status and safety rules work locally. No MCP server or web app yet.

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

## Start the server

```powershell
cd backend
..\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs.

## Get a test token

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/eval/token -ContentType "application/json" -Body '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Send it as `Authorization: Bearer <token>`.
