"""Runtime configuration from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "steel_design_pro.db"


@dataclass(frozen=True)
class Settings:
    database_url: str = field(
        default_factory=lambda: os.environ.get("SDP_DATABASE_URL", f"sqlite:///{DEFAULT_DB}")
    )
    # Comma-separated origins for browser clients (Flutter web). "*" in development.
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            o.strip() for o in os.environ.get("SDP_CORS_ORIGINS", "*").split(",") if o.strip()
        )
    )
