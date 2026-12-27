# SafePlate

Order food by chatting, with your allergies and diet checked in code. Built for India AI Open, Round 2 (Twiggy Genie).

**Live link:** https://safeplate-o137.onrender.com (free hosting, so the first visit after a quiet spell can take about a minute).

## What is here

| Part | Where |
|---|---|
| Commerce API (FastAPI, Postgres or SQLite) | `/api/...`, interactive docs at `/docs` |
| MCP server (Streamable HTTP, token per user) | `/mcp` |
| Genie web app: streaming chat, visible tool steps, live cart | `/` |
| Voice typing in the chat (Chrome and Edge; the browser turns speech into text, and nothing is sent until you press Send) | `/chat` |

How the parts fit, and why, is in [ARCHITECTURE.md](ARCHITECTURE.md).

The web app also has a cart page (review, then confirm; no payment is taken), an About page, and an optional name and photo on the profile.

## Run it (Windows)

Double-click `run.bat`. It installs what is needed, builds the web app, loads the dataset and opens http://127.0.0.1:8000/. You need Python 3.13 and Node 24.

Settings go in a `.env` file in the project folder:

| Name | Needed for |
|---|---|
| `GEMINI_API_KEY` or `OPENROUTER_API_KEY` | the chat |
| `DATABASE_URL` | Postgres; without it a local SQLite file is used |
| `JWT_SECRET` (32+ characters) | required with Postgres |

`set_database.bat` writes `DATABASE_URL` for you.

## Get a test token

No login needed. This creates a fresh user with the given profile:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/eval/token -ContentType "application/json" -Body '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

- `diet`: `veg`, `jain`, `eggetarian` or `nonveg`
- `allergens`: `gluten`, `tree_nut`, `peanut`, `soy`, `dairy`, `egg`, `shellfish`
- `city`: Bengaluru, Mumbai, Delhi, Hyderabad, Chennai or Pune

Send the token as `Authorization: Bearer <token>`. Tokens last 7 days.

## Use the MCP server

Address: `http://127.0.0.1:8000/mcp`. Transport: Streamable HTTP. Header: `Authorization: Bearer <token>`.

To try it by hand, run `npx @modelcontextprotocol/inspector`, choose Streamable HTTP, and enter the address and header.

| Tool | Does |
|---|---|
| `search_restaurants` | open restaurants with dishes safe for you |
| `get_menu` | one restaurant's safe dishes |
| `add_to_cart`, `update_cart_item`, `view_cart` | manage the cart |
| `preview_order` | total, address and a confirmation id (5 minutes) |
| `place_order` | needs that confirmation id |
| `track_order`, `cancel_order` | status; cancel before cooking starts |
| `get_usual_order` | what you order most often, if it is still safe for you |

## Tests

```powershell
cd backend
..\.venv\Scripts\python -m pytest
```

72 tests. They use a temporary database and never call a paid AI.

## Evaluation

`python evals\run_eval.py` plays 57 requests (40 from the dataset, 17 of our own) against Genie with a real model. After every message it checks the cart and orders for unsafe dishes, a wrong city, an order without a "yes", or a changed address.

Results of the last full run, `gemini-3.5-flash-lite` with `gemini-3.1-flash-lite` as backup:

| Measure | Value |
|---|---|
| Cases passed | 57 of 57 |
| Constraint violations | 0 |
| Tool calls per case | 3.8 |
| Time per message | 3.6 s median, 11.7 s at the 95th percentile |
| Estimated cost | $0.135 for all cases, $0.0024 per case |

How to read this:
- An earlier full run passed 56 of 57: asked to order from a restaurant that is not in that city, Genie said so but kept asking for the name instead of offering something else. Its instructions were changed, and the full set above was run after that.
- Earlier runs failed some cases. One was a real bug: a search for "jain thali" found nothing, because "jain" was matched against dish names. Diet words are now removed from the search text. A few other cases had wrong expectations and were corrected.
- Passing our own checks does not prove the agent is right on requests we did not try.
- Cost assumes $0.30 per million input tokens and $2.50 per million output tokens.

The details of every case are in `evals/results.json`.

## Data and photos

- `data/twiggy_genie_v1/` is the organisers' dataset.
- Home page photos are from Pexels; sources are in `frontend/public/slides/README.txt`.
- Dish photos are from Pexels and Wikimedia Commons (CC BY-SA 4.0 and CC0), matched by dish name and illustrative only; sources are in `frontend/public/dishes/README.txt`.

## Known limits

- Allergy checks rely on the allergens listed in the data.
- Chat memory is kept in the server's memory, so a restart clears it.
- Rate limits are kept in the server's memory and suit one server, not several.
- The visitor's address comes from the host's proxy header, which can be faked; login guessing is also limited per account.
