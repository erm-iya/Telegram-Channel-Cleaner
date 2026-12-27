from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CleanerConfig:
    api_id: int
    api_hash: str
    session_path: Path = Path("runtime/cleaner.session")


def load_config(
    api_id: int | None = None,
    api_hash: str | None = None,
    session_path: Path | None = None,
) -> CleanerConfig:
    """Resolve Telegram credentials from explicit flags or environment variables."""
    resolved_id = api_id if api_id is not None else _parse_env_int("TG_API_ID")
    resolved_hash = (api_hash or os.getenv("TG_API_HASH") or "").strip()
    resolved_session = session_path or Path(
        os.getenv("TG_SESSION_PATH") or "runtime/cleaner.session"
    )

    if resolved_id is None or resolved_id <= 0:
        raise ValueError("Missing or invalid Telegram API ID (pass --api-id or set TG_API_ID).")
    if not resolved_hash:
        raise ValueError("Missing Telegram API hash (pass --api-hash or set TG_API_HASH).")

    return CleanerConfig(
        api_id=resolved_id,
        api_hash=resolved_hash,
        session_path=resolved_session,
    )


def _parse_env_int(name: str) -> int | None:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be an integer, got {raw!r}.") from exc
