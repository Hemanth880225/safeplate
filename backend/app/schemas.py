"""What the API accepts and returns. Pydantic rejects anything else with status 422."""

from base64 import b64decode
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, EmailStr, Field, field_validator

# City centres, used when a user gives no exact location.
CITIES = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}

ALLERGENS = ("gluten", "tree_nut", "peanut", "soy", "dairy", "egg", "shellfish")

# Other ways people write the same allergen.
ALLERGEN_ALIASES = {
    "peanuts": ["peanut"],
    "tree_nuts": ["tree_nut"],
    "nuts": ["peanut", "tree_nut"],  # unclear which, so block both
    "nut": ["peanut", "tree_nut"],
    "milk": ["dairy"],
    "lactose": ["dairy"],
    "wheat": ["gluten"],
    "soya": ["soy"],
    "eggs": ["egg"],
}


def clean_allergens(values: list[str]) -> list[str]:
    found: set[str] = set()
    for value in values:
        key = str(value).strip().lower().replace(" ", "_").replace("-", "_")
        names = ALLERGEN_ALIASES.get(key, [key])
        # Never silently drop an allergy we do not understand.
        if any(name not in ALLERGENS for name in names):
            raise ValueError(f"unknown allergen '{value}', use one of {', '.join(ALLERGENS)}")
        found.update(names)
    return sorted(found)


def clean_diet(value: object) -> object:
    if isinstance(value, str):
        return value.strip().lower().replace("-", "").replace("_", "")
    return value


def clean_city(value: str) -> str:
    wanted = value.strip().lower()
    if wanted == "bangalore":
        wanted = "bengaluru"
    for city in CITIES:
        if city.lower() == wanted:
            return city
    raise ValueError(f"we deliver only in {', '.join(CITIES)}")


Diet = Annotated[Literal["veg", "jain", "eggetarian", "nonveg"], BeforeValidator(clean_diet)]


PROFILE_EXAMPLE = {
    "diet": "veg",
    "allergens": ["peanut"],
    "city": "Pune",
    "address": "FC Road",
    "budget": 500,
}


class ProfileData(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [PROFILE_EXAMPLE]})

    diet: Diet
    allergens: list[str] = Field(default_factory=list)
    city: str
    address: str = Field(default="", max_length=300)
    budget: int | None = Field(default=None, gt=0, le=100_000)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    _allergens = field_validator("allergens")(clean_allergens)
    _city = field_validator("city")(clean_city)


def fits_bcrypt(value: str) -> str:
    if len(value.encode()) > 72:
        raise ValueError("password is too long")
    return value


class SignupRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"email": "me@example.com", "password": "test-password-123", "profile": PROFILE_EXAMPLE}
            ]
        }
    )

    name: str = Field(default="", max_length=60)  # optional
    email: EmailStr
    password: str = Field(min_length=8)
    profile: ProfileData

    _password = field_validator("password")(fits_bcrypt)


class ResetRequest(BaseModel):
    email: str
    recovery_code: str
    password: str = Field(min_length=8)

    _password = field_validator("password")(fits_bcrypt)


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"email": "me@example.com", "password": "test-password-123"}]}
    )

    email: str
    password: str


class TokenResponse(BaseModel):
    token: str


class AccountResponse(TokenResponse):
    recovery_code: str  # shown to the user once; only its hash is stored


class ProfileResponse(BaseModel):
    email: str
    diet: str
    allergens: list[str]
    city: str
    address: str
    budget: int | None
    lat: float
    lng: float


class Me(BaseModel):
    """What the app shows about you. Neither field affects ordering."""

    name: str = Field(default="", max_length=60)
    image: str | None = Field(default=None, max_length=80_000)  # None removes the photo

    @field_validator("name")
    @classmethod
    def tidy(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("image")
    @classmethod
    def only_a_jpeg(cls, value: str | None) -> str | None:
        if value is None:
            return None
        prefix = "data:image/jpeg;base64,"
        try:
            content = b64decode(value.removeprefix(prefix), validate=True)
        except ValueError:
            content = b""
        # Check the file's first bytes too: the label alone proves nothing.
        if not value.startswith(prefix) or not content.startswith(b"\xff\xd8\xff"):
            raise ValueError("send a JPEG picture")
        return value
