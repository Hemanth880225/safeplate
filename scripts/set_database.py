"""Put the database address you just copied into .env. The value is never printed."""

import subprocess
from pathlib import Path
from urllib.parse import urlsplit

ENV = Path(__file__).resolve().parents[1] / ".env"


def clean(text: str) -> str | None:
    """The postgres address inside the copied text, or None."""
    text = text.strip()
    if text.startswith("psql"):
        text = text[4:].strip()
    text = text.removeprefix("DATABASE_URL=").strip("'\"")
    if len(text.split()) != 1:
        return None
    parts = urlsplit(text)
    if parts.scheme not in ("postgresql", "postgres") or not parts.password or set(parts.password) == {"*"}:
        return None
    return text


def save(url: str, env: Path = ENV) -> None:
    lines = env.read_text(encoding="utf-8-sig").splitlines() if env.exists() else []
    lines = [line for line in lines if not line.startswith("DATABASE_URL=")]
    env.write_text("\n".join(lines + [f"DATABASE_URL={url}"]) + "\n", encoding="utf-8")


def main() -> None:
    copied = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"], capture_output=True, text=True
    ).stdout
    url = clean(copied)
    if url is None:
        print("The clipboard does not hold a database address with a visible password.")
        print("In Neon: Connect, then Show password, then Copy. Then run this again.")
        return
    save(url)
    print("Saved to .env. You can tell Claude it is done.")


if __name__ == "__main__":
    main()
