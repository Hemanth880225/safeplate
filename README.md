# SafePlate

Food ordering through an AI assistant, over MCP. Built for India AI Open, Round 2 (Twiggy Genie).

**Status:** login, commerce API, MCP server and the Genie agent work in tests. No web app yet; Genie not yet tried with a real LLM.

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

## MCP server

Address: `http://127.0.0.1:8000/mcp` (Streamable HTTP). Send `Authorization: Bearer <token>`; get a token as shown above.

Tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`, plus `update_cart_item` to change or remove a dish.

To try it by hand: `npx @modelcontextprotocol/inspector`, choose Streamable HTTP, enter the address and the header.

## Genie

`POST /api/chat` with `{"message": "..."}` and your token. The reply is a stream of events (tool steps, preview, reply). Needs `GEMINI_API_KEY` or `OPENROUTER_API_KEY` in `.env`.

## Web app

`run.bat` builds the pages and serves them at http://127.0.0.1:8000/.
By hand: `cd frontend`, `npm ci`, `npm run build`, then start the backend.
