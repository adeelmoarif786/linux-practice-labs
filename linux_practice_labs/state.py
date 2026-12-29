"""Local lab state. Nothing is sent off the machine."""

from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import fcntl


def state_dir() -> Path:
    override = os.environ.get("LINUX_PRACTICE_LABS_STATE")
    if override:
        return Path(override)
    return Path("/var/lib/linux-practice-labs")


def ensure_state_dir() -> Path:
    directory = state_dir()
    directory.mkdir(parents=True, exist_ok=True)
    os.chmod(directory, 0o755)
    return directory


def current_path() -> Path:
    return state_dir() / "current.json"


def history_path() -> Path:
    return state_dir() / "history.json"


def lock_path() -> Path:
    return state_dir() / "lock"


@contextmanager
def locked() -> Iterator[None]:
    ensure_state_dir()
    path = lock_path()
    with open(path, "a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def save_json(path: Path, payload: Any) -> None:
    ensure_state_dir()
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    # History and current state contain no secrets. World-readable files let
    # "lab list" show completion without asking for root.
    os.chmod(tmp, 0o644)
    tmp.replace(path)


def load_current() -> dict[str, Any] | None:
    payload = load_json(current_path(), None)
    if isinstance(payload, dict):
        return payload
    return None


def save_current(payload: dict[str, Any]) -> None:
    payload = dict(payload)
    payload["updated_at"] = int(time.time())
    save_json(current_path(), payload)


def clear_current() -> None:
    try:
        current_path().unlink()
    except FileNotFoundError:
        pass


def load_history() -> list[dict[str, Any]]:
    payload = load_json(history_path(), [])
    if isinstance(payload, list):
        return payload
    return []


def append_history(entry: dict[str, Any]) -> None:
    history = load_history()
    history.append(entry)
    save_json(history_path(), history)


def student_report_dir(home: Path) -> Path:
    return home / ".local" / "share" / "linux-practice-labs"
