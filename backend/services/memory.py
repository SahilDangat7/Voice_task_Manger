import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

MEMORY_FILE = Path(__file__).parent.parent / "jarvis_memory.json"

DEFAULT_MEMORY = {
    "user": {
        "name": None,
        "location": None,
        "timezone": "Europe/Berlin",
        "email": None,
        "preferences": {},
        "contacts": {},
    },
    "facts": [],
    "session_summaries": [],
    "last_updated": None,
}


def _load() -> dict:
    if not MEMORY_FILE.exists():
        _save(DEFAULT_MEMORY)
        return DEFAULT_MEMORY
    try:
        content = MEMORY_FILE.read_text()
        data = json.loads(content)
        if not data:
            _save(DEFAULT_MEMORY)
            return DEFAULT_MEMORY
        return data
    except Exception:
        _save(DEFAULT_MEMORY)
        return DEFAULT_MEMORY


def _save(memory: dict):
    memory["last_updated"] = datetime.now().isoformat()
    MEMORY_FILE.write_text(json.dumps(memory, indent=2))


def get_memory() -> dict:
    return _load()


def get_memory_context() -> str:
    memory = _load()
    lines = []
    user = memory.get("user", {})

    if user.get("name"):
        lines.append(f"User's name: {user['name']}")
    if user.get("location"):
        lines.append(f"User's location: {user['location']}")
    if user.get("email"):
        lines.append(f"User's email: {user['email']}")
    if user.get("timezone"):
        lines.append(f"User's timezone: {user['timezone']}")

    prefs = user.get("preferences", {})
    if prefs:
        lines.append("User preferences:")
        for k, v in prefs.items():
            lines.append(f"  - {k}: {v}")

    contacts = user.get("contacts", {})
    if contacts:
        lines.append("Known contacts:")
        for name, info in contacts.items():
            if isinstance(info, dict):
                lines.append(f"  - {name}: {info.get('email', '')} {info.get('note', '')}")
            else:
                lines.append(f"  - {name}: {info}")

    facts = memory.get("facts", [])
    recent_facts = facts[-10:] if len(facts) > 10 else facts
    if recent_facts:
        lines.append("Things I know about the user:")
        for f in recent_facts:
            lines.append(f"  - {f['fact']} (learned {f['date']})")

    summaries = memory.get("session_summaries", [])
    if summaries:
        last = summaries[-1]
        lines.append(f"Last session summary ({last['date']}): {last['summary']}")

    if not lines:
        return "No memory stored yet."

    return "\n".join(lines)


def remember_fact(fact: str) -> dict:
    memory = _load()
    facts = memory.get("facts", [])
    existing = [f["fact"].lower() for f in facts]
    if fact.lower() in existing:
        return {"status": "already_known", "fact": fact}
    facts.append({
        "fact": fact,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "timestamp": datetime.now().isoformat(),
    })
    memory["facts"] = facts[-50:]
    _save(memory)
    return {"status": "remembered", "fact": fact}


def remember_preference(key: str, value: str) -> dict:
    memory = _load()
    memory["user"]["preferences"][key] = value
    _save(memory)
    return {"status": "remembered", "key": key, "value": value}


def remember_contact(name: str, email: str = None, note: str = None) -> dict:
    memory = _load()
    memory["user"]["contacts"][name.lower()] = {
        "email": email,
        "note": note,
        "added": datetime.now().strftime("%Y-%m-%d"),
    }
    _save(memory)
    return {"status": "remembered", "name": name, "email": email}


def update_user_profile(name: str = None, location: str = None,
                        email: str = None, timezone: str = None) -> dict:
    memory = _load()
    if name:
        memory["user"]["name"] = name
    if location:
        memory["user"]["location"] = location
    if email:
        memory["user"]["email"] = email
    if timezone:
        memory["user"]["timezone"] = timezone
    _save(memory)
    return {"status": "updated", "user": memory["user"]}


def forget(key: str) -> dict:
    memory = _load()
    removed = []

    if key == "all":
        _save(DEFAULT_MEMORY.copy())
        return {"status": "cleared", "removed": "all memory"}

    if key in memory["user"]:
        memory["user"][key] = None
        removed.append(key)

    if key in memory["user"].get("preferences", {}):
        del memory["user"]["preferences"][key]
        removed.append(f"preference: {key}")

    if key.lower() in memory["user"].get("contacts", {}):
        del memory["user"]["contacts"][key.lower()]
        removed.append(f"contact: {key}")

    facts_before = len(memory.get("facts", []))
    memory["facts"] = [
        f for f in memory.get("facts", [])
        if key.lower() not in f["fact"].lower()
    ]
    if len(memory["facts"]) < facts_before:
        removed.append(f"facts mentioning '{key}'")

    _save(memory)
    return {"status": "forgotten", "removed": removed}


def add_session_summary(summary: str) -> dict:
    memory = _load()
    summaries = memory.get("session_summaries", [])
    summaries.append({
        "summary": summary,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "timestamp": datetime.now().isoformat(),
    })
    memory["session_summaries"] = summaries[-10:]
    _save(memory)
    return {"status": "saved", "summary": summary}


def auto_extract_and_store(transcript: str, response: str) -> None:
    if not transcript:
        return
    transcript_lower = transcript.lower().strip()

    try:
        if "my name is" in transcript_lower:
            parts = transcript_lower.split("my name is")
            if len(parts) > 1 and parts[1].strip():
                name = parts[1].strip().split()[0].capitalize()
                if len(name) > 1:
                    update_user_profile(name=name)
    except Exception:
        pass

    try:
        for phrase in ["i live in", "i'm based in", "i am based in", "i stay in"]:
            if phrase in transcript_lower:
                parts = transcript_lower.split(phrase)
                if len(parts) > 1 and parts[1].strip():
                    location = parts[1].strip().split(".")[0].strip().title()
                    if len(location) > 1:
                        update_user_profile(location=location)
                break
    except Exception:
        pass

    try:
        if "remember that" in transcript_lower:
            parts = transcript_lower.split("remember that")
            if len(parts) > 1 and parts[1].strip():
                fact = parts[1].strip().rstrip(".")
                if len(fact) > 3:
                    remember_fact(fact)
    except Exception:
        pass

    try:
        if "my email is" in transcript_lower:
            words = transcript.split()
            for w in words:
                if "@" in w:
                    update_user_profile(email=w.strip(".,"))
                    break
    except Exception:
        pass

    try:
        for phrase in ["i prefer", "i like", "i hate"]:
            if phrase in transcript_lower:
                parts = transcript_lower.split(phrase)
                if len(parts) > 1 and parts[1].strip():
                    pref = parts[1].strip().split(".")[0][:80]
                    if len(pref) > 2:
                        key = phrase.replace("i ", "").strip()
                        remember_preference(key, pref)
                break
    except Exception:
        pass