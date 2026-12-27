# SafePlate

Order food by chatting, with your allergies and diet checked in code. Built for India AI Open, Round 2 (Twiggy Genie).

**Live link:** https://safeplate-o137.onrender.com (free hosting, so the first visit after a quiet spell can take about a minute).

## Try it (test logins)

No shared password is needed. Either:
- **Web:** open the live link, choose sign up, and pick a diet, allergies and city. It takes about a minute.
- **API or MCP:** get a ready-made user from `POST /api/eval/token` (see "Get a test token"). On the live site, use `https://safeplate-o137.onrender.com` in place of `http://127.0.0.1:8000`.

## Feature status

| Item | Status |
|---|---|
| M1 Login and profile | Done |
| M2 Commerce API | Done |
| M3 MCP server | Done. Tested on the live site with the official MCP Python client; not yet tried in Claude Desktop, Cursor or MCP Inspector |
| M4 Agent | Done |
| M5 Guardrails in code (allergens, diet, second yes above ₹2000, instructions hidden in restaurant text) | Done |
| M6 Evaluation (at least 25 requests) | Done: 57 requests |
| G1 Streaming tool steps | Done |
| G2 "Your usual" | Done |
| G3 Live order tracking in the chat | Done |
| Bonus: voice | Voice typing only (speech to text); Genie does not speak |
| Bonus: Hinglish | Tried once with a real model; not part of the evaluation |
| Bonus: group orders, time or weather | Not built |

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

Settings go in a `.env` file in the project folder (copy `.env.example`):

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

## AI usage log

AI was used heavily, and this is what it did.

| Tool | Used for |
|---|---|
| Claude Code | Wrote most of the code, tests, evaluation runner and documents; ran browser and live checks |
| A second AI assistant | Help with deploying to Render |
| Gemini (with OpenRouter as fallback) | The model inside Genie while the app runs |

My part: choosing the features and the look, trying the app and reporting what was wrong, and deploying it. Examples of fixes that came from that: repeated and unrelated restaurant photos, the browser Back button not returning from a restaurant, and adding voice typing.

## Data and photos

- `data/twiggy_genie_v1/` is the organisers' dataset.
- Home page photos are from Pexels; sources are in `frontend/public/slides/README.txt`.
- Dish photos are from Pexels and Wikimedia Commons (CC BY-SA 4.0 and CC0), matched by dish name and illustrative only; sources are in `frontend/public/dishes/README.txt`.

## Known limits

- Allergy checks rely on the allergens listed in the data.
- Chat memory is kept in the server's memory, so a restart clears it.
- Rate limits are kept in the server's memory and suit one server, not several.
- The visitor's address comes from the host's proxy header, which can be faked; login guessing is also limited per account.
