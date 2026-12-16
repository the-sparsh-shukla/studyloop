"""Tiny JSON store for StudyLoop topics.

One file, no database server, no network. Writes are atomic (write to a
sibling temp file, then replace) so an interrupted save cannot leave a
half-written store behind.
"""

from __future__ import annotations

import json
from pathlib import Path

from .models import Topic

STORE_VERSION = 1


class StorageError(RuntimeError):
    pass


class JsonStore:
    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser()

    def load(self) -> list[Topic]:
        if not self.path.exists():
            return []
        text = self.path.read_text(encoding="utf-8")
        if not text.strip():
            return []  # an touched-but-empty file is an empty store
        try:
            raw = json.loads(text)
        except (OSError, json.JSONDecodeError) as exc:
            raise StorageError(
                f"could not read store {self.path} ({exc}); "
                "fix or delete that file to start again"
            ) from exc
        if not isinstance(raw, dict) or not isinstance(raw.get("topics"), list):
            raise StorageError(f"store {self.path} has an unrecognised format")
        topics: list[Topic] = []
        for item in raw["topics"]:
            try:
                topics.append(Topic.from_dict(item))
            except (TypeError, ValueError) as exc:
                raise StorageError(f"store {self.path} holds an invalid topic: {exc}") from exc
        return topics

    def save(self, topics: list[Topic]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": STORE_VERSION,
            "topics": [topic.to_dict() for topic in topics],
        }
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)
