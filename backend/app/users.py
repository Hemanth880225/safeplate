"""Creating users and saving profiles."""

from sqlalchemy.orm import Session

from .models import Profile, User
from .schemas import CITIES, ProfileData


def apply_profile(profile: Profile, data: ProfileData) -> None:
    values = data.model_dump()
    # An exact location needs both numbers; otherwise use the city centre.
    if values["lat"] is None or values["lng"] is None:
        values["lat"], values["lng"] = CITIES[data.city]
    for name, value in values.items():
        setattr(profile, name, value)


def create_user(session: Session, email: str, password_hash: str | None, data: ProfileData) -> User:
    profile = Profile()
    apply_profile(profile, data)
    user = User(email=email, password_hash=password_hash, profile=profile)
    session.add(user)
    session.commit()
    return user
