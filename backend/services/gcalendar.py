from datetime import datetime, timezone, timedelta
from typing import Optional
from services.google_auth import get_credentials
from googleapiclient.discovery import build
from datetime import timezone
import pytz

LOCAL_TIMEZONE = "Europe/Berlin"


def _service():
    creds = get_credentials()
    if not creds:
        return None
    return build("calendar", "v3", credentials=creds)


def _not_connected():
    return {"error": "Google Calendar not connected. Say 'connect Google' to link your account."}


def _fmt(dt_str: str) -> str:
    try:
        if "T" in dt_str:
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            return dt.strftime("%A, %B %-d at %-I:%M %p")
        return dt_str
    except Exception:
        return dt_str


async def get_upcoming_events(max_results: int = 5, days_ahead: int = 7) -> dict:
    svc = _service()
    if not svc:
        return _not_connected()
    try:
        now = datetime.now(timezone.utc)
        end = now + timedelta(days=days_ahead)
        events_result = svc.events().list(
            calendarId="primary",
            timeMin=now.isoformat(),
            timeMax=end.isoformat(),
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime"
        ).execute()
        events = events_result.get("items", [])
        if not events:
            return {"events": [], "spoken": f"No events in the next {days_ahead} days."}
        formatted = []
        for e in events:
            start = e["start"].get("dateTime", e["start"].get("date", ""))
            formatted.append({
                "id": e["id"],
                "title": e.get("summary", "Untitled"),
                "start": start,
                "start_pretty": _fmt(start),
                "location": e.get("location", ""),
                "description": e.get("description", "")[:100] if e.get("description") else "",
            })
        spoken = f"You have {len(formatted)} upcoming event{'s' if len(formatted) > 1 else ''}. "
        spoken += f"Next: {formatted[0]['title']} on {formatted[0]['start_pretty']}."
        return {"events": formatted, "count": len(formatted), "spoken": spoken}
    except Exception as e:
        return {"error": str(e)}


async def get_events_for_day(date_str: str) -> dict:
    svc = _service()
    if not svc:
        return _not_connected()
    try:
        berlin = pytz.timezone(LOCAL_TIMEZONE)
        dt = datetime.fromisoformat(date_str)
        start = berlin.localize(dt.replace(hour=0, minute=0, second=0, microsecond=0))
        end = berlin.localize(dt.replace(hour=23, minute=59, second=59, microsecond=0))
        events_result = svc.events().list(
            calendarId="primary",
            timeMin=start.isoformat(),
            timeMax=end.isoformat(),
            singleEvents=True,
            orderBy="startTime"
        ).execute()
        events = events_result.get("items", [])
        day_name = dt.strftime("%A, %B %-d")
        if not events:
            return {"events": [], "spoken": f"No events on {day_name}."}
        formatted = []
        for e in events:
            start_e = e["start"].get("dateTime", e["start"].get("date", ""))
            formatted.append({
                "id": e["id"],
                "title": e.get("summary", "Untitled"),
                "start": start_e,
                "start_pretty": _fmt(start_e),
                "location": e.get("location", ""),
            })
        spoken = f"On {day_name} you have {len(formatted)} event{'s' if len(formatted) > 1 else ''}: "
        spoken += ", ".join([f"{e['title']} at {e['start_pretty']}" for e in formatted[:3]]) + "."
        return {"events": formatted, "count": len(formatted), "spoken": spoken}
    except Exception as e:
        return {"error": str(e)}


async def create_event(title: str, start: str, end: str = None, description: str = "") -> dict:
    svc = _service()
    if not svc:
        return _not_connected()
    try:
        start_dt = datetime.fromisoformat(start)
        if not end:
            end_dt = start_dt + timedelta(hours=1)
        else:
            end_dt = datetime.fromisoformat(end)
        event = {
            "summary": title,
            "description": description,
            "start": {"dateTime": start_dt.isoformat(), "timeZone": LOCAL_TIMEZONE},
            "end": {"dateTime": end_dt.isoformat(), "timeZone": LOCAL_TIMEZONE},
        }
        created = svc.events().insert(calendarId="primary", body=event).execute()
        return {
            "event_id": created["id"],
            "title": title,
            "start": start,
            "start_pretty": _fmt(start_dt.isoformat()),
            "spoken": f"Event '{title}' created for {_fmt(start_dt.isoformat())}."
        }
    except Exception as e:
        return {"error": str(e)}


async def check_free_busy(date_str: str) -> dict:
    svc = _service()
    if not svc:
        return _not_connected()
    try:
        berlin = pytz.timezone(LOCAL_TIMEZONE)
        dt = datetime.fromisoformat(date_str)
        start = berlin.localize(dt.replace(hour=0, minute=0, second=0))
        end = berlin.localize(dt.replace(hour=23, minute=59, second=59))
        body = {
            "timeMin": start.isoformat(),
            "timeMax": end.isoformat(),
            "items": [{"id": "primary"}]
        }
        result = svc.freebusy().query(body=body).execute()
        busy = result.get("calendars", {}).get("primary", {}).get("busy", [])
        day_name = dt.strftime("%A, %B %-d")
        if not busy:
            return {"busy": [], "spoken": f"You are free all day on {day_name}."}
        slots = [{"start": _fmt(b["start"]), "end": _fmt(b["end"])} for b in busy]
        spoken = f"On {day_name} you are busy during: "
        spoken += ", ".join([f"{s['start']} to {s['end']}" for s in slots[:3]]) + "."
        return {"busy": slots, "spoken": spoken}
    except Exception as e:
        return {"error": str(e)}