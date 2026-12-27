"""The web server.

Run from the backend folder:  uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.routing import Route

from . import limits
from .commerce_routes import router as commerce_router
from .db import Base, engine
from .deps import CurrentUser, SessionDep
from .genie.routes import router as genie_router
from .headers import SecurityHeaders
from .mcp_server import mcp_endpoint
from .models import Identity, RecoveryCode, TokenVersion, User
from .schemas import (
    AccountResponse,
    LoginRequest,
    Me,
    ProfileData,
    ProfileResponse,
    ResetRequest,
    SignupRequest,
    TokenResponse,
)
from .security import (
    create_token,
    hash_password,
    hash_recovery_code,
    new_recovery_code,
    password_matches,
    token_version,
)
from .services.errors import OrderError
from .users import apply_profile, create_user


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(engine)  # creates missing tables only
    async with mcp_endpoint.start():
        yield


app = FastAPI(title="SafePlate", lifespan=lifespan)
app.add_middleware(SecurityHeaders)
app.include_router(commerce_router)
app.include_router(genie_router)
app.router.routes.append(Route("/mcp", endpoint=mcp_endpoint))


@app.exception_handler(OrderError)
def order_error(_request: Request, error: OrderError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=error.status)


@app.api_route("/api/health", methods=["GET", "HEAD"])  # uptime monitors send HEAD
def health() -> dict:
    return {"status": "ok"}


def account_response(session: SessionDep, user: User) -> AccountResponse:
    """A login token and a new recovery code; any older code stops working."""
    code = new_recovery_code()
    session.merge(RecoveryCode(user_id=user.id, code_hash=hash_recovery_code(code)))
    session.commit()
    return AccountResponse(token=create_token(user.id, token_version(session, user.id)), recovery_code=code)


@app.post("/api/auth/signup", status_code=201)
def signup(body: SignupRequest, session: SessionDep, request: Request) -> AccountResponse:
    limits.allow("signup", limits.address(request), 100, 600)
    try:
        user = create_user(session, body.email.lower(), hash_password(body.password), body.profile)
    except IntegrityError:  # the email column is unique
        raise HTTPException(409, "This email is already registered") from None
    if name := " ".join(body.name.split()):
        session.add(Identity(user_id=user.id, name=name))
    return account_response(session, user)


@app.post("/api/auth/reset")
def reset_password(body: ResetRequest, session: SessionDep, request: Request) -> AccountResponse:
    limits.allow("guess-address", limits.address(request), 60, 300)
    limits.allow("guess-account", body.email.strip().lower(), 10, 900)
    user = session.scalar(select(User).where(User.email == body.email.strip().lower()))
    saved = session.get(RecoveryCode, user.id) if user else None
    if not saved or saved.code_hash != hash_recovery_code(body.recovery_code):
        # One message for both, so nobody can discover who has an account.
        raise HTTPException(401, "Wrong email or recovery code")
    user.password_hash = hash_password(body.password)
    session.merge(TokenVersion(user_id=user.id, version=token_version(session, user.id) + 1))
    return account_response(session, user)


@app.post("/api/auth/login")
def login(body: LoginRequest, session: SessionDep, request: Request) -> TokenResponse:
    limits.allow("guess-address", limits.address(request), 60, 300)
    limits.allow("guess-account", body.email.strip().lower(), 10, 900)
    user = session.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not password_matches(body.password, user.password_hash if user else None):
        # Same message for both cases, so nobody can discover who has an account.
        raise HTTPException(401, "Wrong email or password")
    return TokenResponse(token=create_token(user.id, token_version(session, user.id)))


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


@app.get("/api/me")
def read_me(user: CurrentUser, session: SessionDep) -> Me:
    saved = session.get(Identity, user.id)
    return Me(name=saved.name, image=saved.image) if saved else Me()


@app.put("/api/me")
def save_me(body: Me, user: CurrentUser, session: SessionDep) -> Me:
    session.merge(Identity(user_id=user.id, name=body.name, image=body.image))
    session.commit()
    return body


@app.post("/api/eval/token")
def eval_token(body: ProfileData, session: SessionDep, request: Request) -> TokenResponse:
    """Required by the competition: a fresh test user with the given profile. No login."""
    limits.allow("eval-token", limits.address(request), 60, 60)  # far above what a judge needs
    user = create_user(session, f"eval-{uuid4().hex}@eval.invalid", None, body)
    return TokenResponse(token=create_token(user.id))


# The web pages, once built with "npm run build". Keep this last: "/" matches everything.
WEB = Path(__file__).resolve().parents[2] / "frontend" / "dist"
PAGES = ("/about", "/login", "/register", "/reset", "/menu", "/chat", "/cart", "/profile")  # the addresses in App.jsx


def page() -> FileResponse:
    return FileResponse(WEB / "index.html")


if WEB.is_dir():
    for address in PAGES:  # without this, opening or refreshing one of them gives 404
        app.get(address, include_in_schema=False)(page)

    @app.exception_handler(StarletteHTTPException)
    async def missing(request: Request, error: StarletteHTTPException):
        """A browser asking for an unknown page gets the app's 404 screen; the API stays JSON."""
        wants_page = "text/html" in request.headers.get("accept", "")
        if error.status_code == 404 and wants_page and not request.url.path.startswith("/api/"):
            return FileResponse(WEB / "index.html", status_code=404)
        return await http_exception_handler(request, error)

    app.mount("/", StaticFiles(directory=WEB, html=True))
