import os
from pathlib import Path

PORT = int(os.getenv("BROKER_PORT", "7860"))
HOST = os.getenv("BROKER_HOST", "0.0.0.0")
DB_PATH = os.getenv("BROKER_DB_PATH", ".bridge/broker.db")
API_KEY = os.getenv("BROKER_API_KEY", "")  # empty = disabled

