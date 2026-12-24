"""Конфигурация backend."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB_PATH = ROOT / "data" / "db" / "health.sqlite"
ADMIN_TOKEN = os.environ.get("URHM_ADMIN_TOKEN", "admin-demo")
