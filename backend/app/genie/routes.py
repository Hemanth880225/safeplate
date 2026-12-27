"""POST /api/chat: send a message, receive events as they happen (Server-Sent Events)."""

import json
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, ConfigDict, Field

from .. import limits
from ..deps import CurrentUser, SessionDep, bearer
from ..services.orders import list_orders
from . import agent, rules

router = APIRouter(prefix="/api", tags=["genie"])


class ChatMessage(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"message": "something spicy under 300"}]})

    message: str = Field(min_length=1, max_length=1000)


def event(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/chat")
def chat(
    body: ChatMessage,
    user: CurrentUser,
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    request: Request,
) -> StreamingResponse:
    # Every message costs AI quota.
    limits.allow("chat-user", user.id, 15, 60)
    limits.allow("chat-address", limits.address(request), 40, 60)
    # An allergy said in chat is saved first, so the tools enforce it in code.
    notice = None
    new = sorted(set(rules.allergies_mentioned(body.message)) - set(user.profile.allergens))
    if new:
        user.profile.allergens = sorted({*user.profile.allergens, *new})
        session.commit()
        notice = f"I added {', '.join(new)} to your allergies. You can change this in your profile."
    user_id, token, budget = user.id, credentials.credentials, user.profile.budget
    # So "where is my order?" works without the user knowing any number.
    orders = ", ".join(f"#{o.order_id} from {o.restaurant_name}" for o in list_orders(session, user.profile)[:3])

    async def stream():
        if notice:
            yield event({"type": "notice", "text": notice})
        try:
            async for item in agent.respond(user_id, token, body.message, budget, orders):
                yield event(item)
        except Exception:  # the stream has started, so report the failure inside it
            logging.exception("Genie failed")
            yield event({"type": "error", "text": "Something went wrong. Please try again."})

    return StreamingResponse(stream(), media_type="text/event-stream")
