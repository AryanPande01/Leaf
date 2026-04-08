from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
from typing import Any

from app.config import MONGODB_DB_NAME, MONGODB_URI

try:
    from pymongo import MongoClient
except Exception:  # noqa: BLE001
    MongoClient = None  # type: ignore[assignment]


class AnalysisStore:
    def __init__(self) -> None:
        self._local_path = Path(__file__).resolve().parents[2] / "data" / "history.jsonl"
        self._local_path.parent.mkdir(parents=True, exist_ok=True)
        self._mongo_collection = None
        if MONGODB_URI and MongoClient:
            client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=2500)
            try:
                client.admin.command("ping")
                self._mongo_collection = client[MONGODB_DB_NAME]["analyses"]
            except Exception:  # noqa: BLE001
                self._mongo_collection = None

    def save(self, item: dict[str, Any]) -> None:
        payload = {"created_at": datetime.now(timezone.utc).isoformat(), **item}
        if self._mongo_collection is not None:
            self._mongo_collection.insert_one(payload)
            return
        with self._local_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        if self._mongo_collection is not None:
            docs = (
                self._mongo_collection.find({}, {"_id": 0})
                .sort("created_at", -1)
                .limit(limit)
            )
            return list(docs)

        if not self._local_path.exists():
            return []
        lines = self._local_path.read_text(encoding="utf-8").splitlines()
        items = [json.loads(line) for line in lines[-limit:] if line.strip()]
        items.reverse()
        return items
