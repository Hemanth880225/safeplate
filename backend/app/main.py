"""The web server.

Run from the backend folder:  uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.routing import Route

from .commerce_routes import router as commerce_router
from .db import Base, engine
from .deps import CurrentUser, SessionDep
from .genie.routes import router as genie_router
from .mcp_server import mcp_endpoint
from .models import User
from .schemas import LoginRequest, ProfileData, ProfileResponse, SignupRequest, TokenResponse
from .security import create_token, hash_password, password_matches
from .services.errors import OrderError
from .users import apply_profile, create_user


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(engine)  # creates missing tables only
    async with mcp_endpoint.start():
        yield


app = FastAPI(title="SafePlate", lifespan=lifespan)
app.include_router(commerce_router)
app.include_router(genie_router)
app.router.routes.append(Route("/mcp", endpoint=mcp_endpoint))


@app.exception_handler(OrderError)
def order_error(_request: Request, error: OrderError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=error.status)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/auth/signup", status_code=201)
def signup(body: SignupRequest, session: SessionDep) -> TokenResponse:
    try:
        user = create_user(session, body.email.lower(), hash_password(body.password), body.profile)
    except IntegrityError:  # the email column is unique
        raise HTTPException(409, "This email is already registered") from None
    return TokenResponse(token=create_token(user.id))


@app.post("/api/auth/login")
def login(body: LoginRequest, session: SessionDep) -> TokenResponse:
    user = session.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not password_matches(body.password, user.password_hash if user else None):
        # Same message for both cases, so nobody can discover who has an account.
        raise HTTPException(401, "Wrong email or password")
    return TokenResponse(token=create_token(user.id))


def profile_response(user: User) -> ProfileResponse:
    return ProfileResponse.model_validate(
        {**{f: getattr(user.profile, f, None) for f in ProfileResponse.model_fields}, "email": user.email}
    )


@app.get("/api/profile")
def read_profile(user: CurrentUser) -> ProfileResponse:
    return profile_response(user)


@app.put("/api/profile")
def update_profile(body: ProfileData, user: CurrentUser, session: SessionDep) -> ProfileResponse:
    apply_profile(user.profile, body)
    session.commit()
    return profile_response(user)


@app.post("/api/eval/token")
def eval_token(body: ProfileData, session: SessionDep) -> TokenResponse:
    """Required by the competition: a fresh test user with the given profile. No login."""
    user = create_user(session, f"eval-{uuid4().hex}@eval.invalid", None, body)
    return TokenResponse(token=create_token(user.id))


# The web pages, once built with "npm run build". Keep this last: "/" matches everything.
WEB = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if WEB.is_dir():
    app.mount("/", StaticFiles(directory=WEB, html=True))
