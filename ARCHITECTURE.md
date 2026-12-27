# Architecture

## The one rule

**The AI suggests; code decides.** A language model can misread or be talked into things. So allergies, diet, prices, totals and placing an order are all handled by ordinary code that the model cannot override.

## The parts

```mermaid
flowchart LR
    U[Browser: React app] -->|chat, SSE| G[Genie agent]
    U -->|cart, orders, profile| API[REST API]
    X[Any AI assistant] -->|MCP + token| M[MCP server]
    G -->|MCP + the user's token| M
    G <-->|messages, tool choices| L[LLM]
    M --> S[Services: catalog, cart, orders, safety]
    API --> S
    S --> D[(Postgres)]
```

All of it runs in one FastAPI process. The REST API and the MCP tools are two doors into the same services, so a rule written once applies to both.

Genie uses the same MCP server as an outside assistant would, with the same token check. The call stays inside the process, so it costs no network time.

## One message, step by step

1. The browser sends the message with the user's token.
2. An allergy mentioned in it ("no peanuts") is saved to the profile first, by code.
3. The model picks a tool; the agent runs it and returns the result. At most 8 steps.
4. Each step is streamed to the screen as it happens.
5. When the model previews an order, the loop stops. The summary shown is written by code from the real cart.
6. Only if the next message is a plain "yes" does the code call `place_order`. The model is never given that tool.

## Data model

```mermaid
erDiagram
    users ||--|| profiles : has
    users ||--o{ cart_items : holds
    users ||--o{ confirmations : previews
    users ||--o{ orders : places
    restaurants ||--o{ dishes : serves
    restaurants ||--o{ orders : receives
    dishes ||--o{ cart_items : "is in"
    confirmations ||--o| orders : "used once by"
    orders ||--|{ order_items : contains
```

- `profiles` hold diet, allergens, city, address and budget.
- `order_items` copy the name and price at order time, so old orders never change.
- `orders.confirmation_id` is unique, so one preview can make only one order.
- `recovery_codes`, `token_versions` and `identities` are small extra tables keyed by user.

## Safety

| Risk | What stops it |
|---|---|
| Unsafe dish shown or ordered | `services/safety.py`, checked on search, on add, on preview and on placing |
| Order without consent | Genie cannot call `place_order`; it needs a confirmation id from a preview |
| Cart changed after preview | the preview stores a fingerprint of dishes, prices and address |
| Double order | one order per confirmation id, enforced by the database |
| Large order | above ₹2000 needs a second confirmation |
| Acting as another user | the user comes from the token only, never from a tool argument |
| Password guessing, draining the AI quota | rate limits in `limits.py` |
| A stolen login after a password reset | the reset raises a version number that older tokens do not have |
| Scripts from elsewhere, framing the site | security headers in `headers.py` |
| Instructions hidden in restaurant data | the model is told to treat tool results as data, and cannot place orders anyway |

Over MCP, an outside assistant does call `place_order` itself. The server still requires a fresh confirmation id and runs every check, but asking the user is then that assistant's job.

## Choices and trade-offs

- **Own agent loop, no agent framework.** It is short and every step can be explained and tested.
- **Cheap model with a fallback.** Gemini Flash-Lite, then a second Gemini model, then OpenRouter. A provider that just failed is tried last.
- **Stateless MCP.** No server-side session, so restarts do not matter.
- **Order status from the order's age.** A simulator that survives restarts without a background job.
- **Six exchanges of memory.** Keeps each request small.
- **"Your usual" by counting.** The most frequent past basket that is still safe. No AI guesswork.
- **Sizes grouped on screen only.** Regular, Large and Combo share a card, but stay separate dishes in the data, the API and MCP.
- **Cart page without payment.** It uses the same preview and confirmation id as Genie.
- **Photo stored small.** The browser crops it to a few kilobytes, and it lives in the database because free hosting loses files.
- **Live status over SSE.** The server pushes each change to the chat, one direction being all it needs.

## Where to look

| Folder | Contents |
|---|---|
| `backend/app/services` | the rules: search, cart, orders, safety, delivery |
| `backend/app/mcp_server.py` | MCP tools |
| `backend/app/commerce_routes.py` | REST addresses |
| `backend/app/genie` | agent loop, model calls, code-made decisions |
| `frontend/src` | web app |
| `evals` | evaluation cases and runner |
