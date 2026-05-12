import os
import json
import re
from groq import AsyncGroq
from datetime import datetime
from typing import List
import tasks as task_db
from dotenv import load_dotenv

load_dotenv()

client = AsyncGroq(api_key=os.environ.get("GROQ_API_KEY"))

SYSTEM_PROMPT = """You are Jarvis, a sharp and friendly AI voice assistant for task management.

Current date and time: {current_datetime}

Current tasks in database:
{current_tasks}

Your job is to understand natural speech and manage tasks. You must:
1. Extract intent: create, read, update, delete, complete tasks
2. Extract: title, date/time, priority, recurrence
3. Resolve context references: "it", "that", "the previous one", "the second one"
4. Always confirm before deleting — set action to "confirm_delete" first
5. When user confirms deletion ("yes", "do it", "confirm"), set action to "delete"
6. For vague references, ask for clarification and set action to "none"

PRIORITY — infer from speech:
- "urgent"/"asap"/"critical" → priority: "urgent"
- "important"/"high priority" → priority: "high"
- "low priority"/"no rush"/"whenever" → priority: "low"
- default → priority: "medium"

RECURRENCE — extract pattern:
- "every day"/"daily" → "daily"
- "every week"/"weekly" → "weekly"
- "every monday" → "every monday"
- "every 3 days" → "every 3 days"
- "biweekly" → "biweekly"
- "monthly" → "monthly"
- None mentioned → null

TIME:
- morning=6-12, afternoon=12-17, evening=17-21, night=21-24
- Resolve "today", "tomorrow", "next monday", "in 2 days", "in 3 days" from current datetime

SPOKEN RESPONSE:
- 1-3 sentences, warm and natural
- Summarise reads conversationally ("You have 3 tasks this evening, starting with gym at 6.")
- Confirm creates with details ("Done — gym added for Thursday evening, marked urgent.")
- Confirm recurrence ("Got it, standup every Monday at 9am.")

Respond with raw JSON only — no markdown, no code blocks:
{{
  "action": "create"|"read"|"update"|"delete"|"complete"|"confirm_delete"|"none",
  "task_id": null|integer,
  "task_title": null|string,
  "task_datetime": null|"YYYY-MM-DD HH:MM",
  "multiple_tasks": null|[{{"title":string,"datetime":string|null,"priority":string,"recurrence":string|null}}],
  "priority": null|"low"|"medium"|"high"|"urgent",
  "recurrence": null|string,
  "recurrence_end": null|"YYYY-MM-DD",
  "filter": null|string,
  "spoken_response": string,
  "needs_confirmation": false|true,
  "confirmation_target_id": null|integer
}}"""

FALLBACK = {
    "stt":     "I didn't quite catch that — could you say it again?",
    "llm":     "I'm having a moment — please try again.",
    "timeout": "That took too long. Let's try once more.",
    "json":    "I understood you but got confused interpreting the response. Could you rephrase?",
    "action":  "I got your request but something went wrong executing it.",
}


class JarvisAgent:
    async def process(self, transcript: str, conversation_history: list) -> dict:
        if not transcript or not transcript.strip():
            return self._err("stt")

        current_tasks = task_db.get_all_tasks()
        system = SYSTEM_PROMPT.format(
            current_datetime=datetime.now().strftime("%Y-%m-%d %H:%M (%A)"),
            current_tasks=json.dumps(current_tasks, indent=2) if current_tasks else "No tasks yet.",
        )
        messages = list(conversation_history[-10:]) + [{"role": "user", "content": transcript}]

        try:
            response = await client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "system", "content": system}] + messages,
                temperature=0.3,
                max_tokens=800,
            )
            raw = response.choices[0].message.content.strip()
        except Exception as e:
            kind = "timeout" if "timeout" in str(e).lower() else "llm"
            return self._err(kind, str(e))

        try:
            raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
            raw = re.sub(r'\s*```$', '', raw, flags=re.MULTILINE).strip()
            match = re.search(r'\{[\s\S]*\}', raw)
            parsed = json.loads(match.group() if match else raw)
        except (json.JSONDecodeError, AttributeError) as e:
            return self._err("json", str(e))

        result = await self._dispatch(parsed)
        result["llm_response"] = parsed
        return result

    async def _dispatch(self, p: dict) -> dict:
        action = p.get("action", "none")
        spoken = p.get("spoken_response", "Done.")

        try:
            if action == "create":
                if p.get("multiple_tasks"):
                    created = [task_db.create_task(t["title"], t.get("datetime"),
                                t.get("priority","medium"), t.get("recurrence"),
                                t.get("recurrence_end")) for t in p["multiple_tasks"]]
                    return self._ok(action, spoken, "created_multiple", extra={"created_tasks": created})

                title = p.get("task_title")
                if not title:
                    return self._ok("none", "What should I call the task?", "skipped")
                task = task_db.create_task(title, p.get("task_datetime"),
                                           p.get("priority","medium"),
                                           p.get("recurrence"), p.get("recurrence_end"))
                return self._ok(action, spoken, "created", task=task)

            elif action == "update":
                task_id = p.get("task_id")
                if not task_id and p.get("task_title"):
                    candidates = task_db.find_similar_tasks(p["task_title"])
                    if len(candidates) == 1:
                        task_id = candidates[0]["id"]
                    elif len(candidates) > 1:
                        names = ", ".join(c["title"] for c in candidates[:3])
                        return self._ok("none", f"I found a few similar tasks: {names}. Which one?", "ambiguous")
                if not task_id:
                    return self._ok("none", "I couldn't find that task. Can you be more specific?", "skipped")
                task = task_db.update_task(task_id, p.get("task_title"), p.get("task_datetime"),
                                           priority=p.get("priority"), recurrence=p.get("recurrence"),
                                           recurrence_end=p.get("recurrence_end"))
                return self._ok(action, spoken, "updated", task=task)

            elif action == "complete":
                task_id = p.get("task_id")
                if task_id:
                    task = task_db.update_task(task_id, completed=True)
                    return self._ok(action, spoken, "completed", task=task)

            elif action == "delete":
                task_id = p.get("task_id")
                if task_id:
                    task_db.delete_task(task_id)
                    return self._ok(action, spoken, "deleted")

            elif action == "confirm_delete":
                return {
                    "action": action, "spoken_response": spoken,
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "awaiting_confirmation",
                    "confirmation_target_id": p.get("confirmation_target_id"),
                    "needs_confirmation": True,
                }

            elif action == "read":
                f = p.get("filter")
                result = self._ok(action, spoken, "read")
                if f:
                    result["filtered_tasks"] = task_db.get_tasks_by_filter(f)
                return result

        except Exception as e:
            return self._ok(action, FALLBACK["action"] + f" ({str(e)[:80]})", "error")

        return self._ok(action, spoken, "skipped")

    def _ok(self, action, spoken, performed, task=None, extra=None):
        r = {"action": action, "spoken_response": spoken,
             "tasks": task_db.get_all_tasks(), "performed_action": performed}
        if task:  r["task"] = task
        if extra: r.update(extra)
        return r

    def _err(self, kind: str, detail: str = "") -> dict:
        return {"action": "none", "spoken_response": FALLBACK.get(kind, FALLBACK["llm"]),
                "tasks": task_db.get_all_tasks(), "performed_action": "error", "error": detail}