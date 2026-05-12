from database import get_connection
from datetime import datetime, date, timedelta
from typing import Optional

try:
    from rapidfuzz import process as fuzz_process, fuzz
    FUZZY_AVAILABLE = True
except ImportError:
    FUZZY_AVAILABLE = False

VALID_PRIORITIES = {"low", "medium", "high", "urgent"}

TIME_WINDOWS = {
    "morning":   (6,  12),
    "afternoon": (12, 17),
    "evening":   (17, 21),
    "night":     (21, 24),
}


def infer_priority(text: str) -> str:
    text_lower = text.lower()
    for priority, keywords in {
        "urgent": ["urgent", "asap", "critical", "emergency"],
        "high":   ["high", "important", "must", "need to"],
        "low":    ["low", "whenever", "eventually", "no rush"],
    }.items():
        if any(kw in text_lower for kw in keywords):
            return priority
    return "medium"


def next_occurrence(dt_str: str, recurrence: str) -> Optional[str]:
    if not dt_str or not recurrence:
        return None
    try:
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
    except ValueError:
        try:
            dt = datetime.strptime(dt_str, "%Y-%m-%d")
        except ValueError:
            return None

    r = recurrence.lower()

    if r == "daily":
        next_dt = dt + timedelta(days=1)
    elif r == "weekly":
        next_dt = dt + timedelta(weeks=1)
    elif r == "biweekly":
        next_dt = dt + timedelta(weeks=2)
    elif r == "monthly":
        import calendar
        month = dt.month + 1
        year  = dt.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        max_day = calendar.monthrange(year, month)[1]
        next_dt = dt.replace(year=year, month=month, day=min(dt.day, max_day))
    elif r.startswith("every "):
        parts = r.split()
        if len(parts) == 3 and parts[2] in ("days", "day"):
            try:
                next_dt = dt + timedelta(days=int(parts[1]))
            except ValueError:
                return None
        else:
            weekdays = {"monday":0,"tuesday":1,"wednesday":2,"thursday":3,
                        "friday":4,"saturday":5,"sunday":6}
            target = weekdays.get(parts[-1])
            if target is None:
                return None
            days_ahead = (target - dt.weekday()) % 7 or 7
            next_dt = dt + timedelta(days=days_ahead)
    else:
        return None

    return next_dt.strftime("%Y-%m-%d %H:%M")


def _hour_in_window(datetime_str: str, window: tuple) -> bool:
    if not datetime_str:
        return False
    try:
        dt = datetime.strptime(datetime_str[:16], "%Y-%m-%d %H:%M")
        return window[0] <= dt.hour < window[1]
    except ValueError:
        return False


def get_all_tasks():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks ORDER BY datetime ASC, created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_task_by_id(task_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def create_task(title: str, datetime_str: str = None, priority: str = "medium",
                recurrence: str = None, recurrence_end: str = None):
    if priority not in VALID_PRIORITIES:
        priority = "medium"
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO tasks (title, datetime, priority, recurrence, recurrence_end) VALUES (?, ?, ?, ?, ?)",
        (title, datetime_str, priority, recurrence, recurrence_end),
    )
    conn.commit()
    task_id = cursor.lastrowid
    conn.close()
    return get_task_by_id(task_id)


def update_task(task_id: int, title: str = None, datetime_str: str = None,
                completed: bool = None, priority: str = None,
                recurrence: str = None, recurrence_end: str = None):
    conn = get_connection()
    cursor = conn.cursor()
    updates, params = [], []

    if title is not None:          updates.append("title = ?");          params.append(title)
    if datetime_str is not None:   updates.append("datetime = ?");       params.append(datetime_str)
    if completed is not None:      updates.append("completed = ?");      params.append(int(completed))
    if priority in VALID_PRIORITIES: updates.append("priority = ?");     params.append(priority)
    if recurrence is not None:     updates.append("recurrence = ?");     params.append(recurrence)
    if recurrence_end is not None: updates.append("recurrence_end = ?"); params.append(recurrence_end)

    if updates:
        params.append(task_id)
        cursor.execute(f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()
    conn.close()
    return get_task_by_id(task_id)


def delete_task(task_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()


def get_tasks_by_filter(filter_str: str):
    today        = date.today()
    tomorrow     = today + timedelta(days=1)
    today_str    = today.strftime("%Y-%m-%d")
    tomorrow_str = tomorrow.strftime("%Y-%m-%d")
    f = filter_str.lower()

    conn = get_connection()
    cursor = conn.cursor()

    if "today" in f:
        cursor.execute("SELECT * FROM tasks WHERE datetime LIKE ?", (f"{today_str}%",))
        rows = cursor.fetchall()
    elif "tomorrow" in f:
        cursor.execute("SELECT * FROM tasks WHERE datetime LIKE ?", (f"{tomorrow_str}%",))
        rows = cursor.fetchall()
    elif "this week" in f:
        week_end = today + timedelta(days=7)
        cursor.execute("SELECT * FROM tasks WHERE datetime >= ? AND datetime < ?",
                       (today_str, week_end.strftime("%Y-%m-%d")))
        rows = cursor.fetchall()
    elif any(tod in f for tod in TIME_WINDOWS):
        cursor.execute("SELECT * FROM tasks WHERE completed = 0 AND datetime IS NOT NULL")
        all_rows = cursor.fetchall()
        window_key = next(tod for tod in TIME_WINDOWS if tod in f)
        rows = [r for r in all_rows if _hour_in_window(r["datetime"], TIME_WINDOWS[window_key])]
    elif "urgent" in f:
        cursor.execute("SELECT * FROM tasks WHERE priority = 'urgent' AND completed = 0")
        rows = cursor.fetchall()
    elif "high" in f:
        cursor.execute("SELECT * FROM tasks WHERE priority IN ('urgent','high') AND completed = 0")
        rows = cursor.fetchall()
    elif "completed" in f or "done" in f:
        cursor.execute("SELECT * FROM tasks WHERE completed = 1")
        rows = cursor.fetchall()
    elif "pending" in f or "incomplete" in f or "remaining" in f:
        cursor.execute("SELECT * FROM tasks WHERE completed = 0")
        rows = cursor.fetchall()
    elif "recurring" in f or "repeat" in f:
        cursor.execute("SELECT * FROM tasks WHERE recurrence IS NOT NULL")
        rows = cursor.fetchall()
    else:
        cursor.execute("SELECT * FROM tasks ORDER BY datetime ASC")
        rows = cursor.fetchall()

    conn.close()
    return [dict(r) for r in rows]


def find_similar_tasks(query: str, threshold: int = 55):
    all_tasks = get_all_tasks()
    if not all_tasks:
        return []
    if not FUZZY_AVAILABLE:
        q = query.lower()
        return [t for t in all_tasks if q in t["title"].lower()]
    titles  = [t["title"] for t in all_tasks]
    matches = fuzz_process.extract(query, titles, scorer=fuzz.WRatio, limit=5)
    matched = {m[0] for m in matches if m[1] >= threshold}
    return [t for t in all_tasks if t["title"] in matched]


def spawn_next_recurrence(task: dict) -> Optional[dict]:
    recurrence    = task.get("recurrence")
    current_dt    = task.get("datetime")
    if not recurrence or not current_dt:
        return None
    next_dt = next_occurrence(current_dt, recurrence)
    if not next_dt:
        return None
    end = task.get("recurrence_end")
    if end:
        try:
            if datetime.strptime(next_dt[:10], "%Y-%m-%d").date() > \
               datetime.strptime(end[:10], "%Y-%m-%d").date():
                return None
        except ValueError:
            pass
    return create_task(task["title"], next_dt, task.get("priority", "medium"),
                       recurrence, task.get("recurrence_end"))


def get_due_recurring_tasks():
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM tasks WHERE recurrence IS NOT NULL AND completed = 0 "
        "AND datetime IS NOT NULL AND datetime <= ?", (now,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]