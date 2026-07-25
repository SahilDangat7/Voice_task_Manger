import os
import json
import re
from groq import AsyncGroq
from datetime import datetime
from typing import List
import tasks as task_db
from services.news import get_top_headlines
from services.finance import get_rate, convert
from dotenv import load_dotenv
from services.wikipedia import search as wiki_search
from services.weather import get_weather
from services.weather_ml import (
    best_day_this_week,
    rain_this_weekend,
    week_temperature_trend,
    compare_to_historical,
    typical_weather_for_month,
)
from services.gmail import get_unread, search_emails, draft_email, send_email
from services.gcalendar import get_upcoming_events, get_events_for_day, create_event, check_free_busy
from services.websearch import search as web_search, search_news

from services.memory import (
    get_memory_context, remember_fact, remember_preference,
    remember_contact, update_user_profile, forget,
    add_session_summary, auto_extract_and_store, get_memory
)
from services.rag import query_documents, list_documents
from groq import AsyncGroq

load_dotenv()

client = AsyncGroq(api_key=os.environ.get("GROQ_API_KEY"))

SYSTEM_PROMPT = """CRITICAL: You are NOT only a task manager. You handle tasks, live news, currency/finance, AND live weather. Always use get_news action for news requests, get_rate/convert for finance requests, and get_weather for weather requests. Never refuse these.

You are Jarvis, a sharp and friendly AI voice assistant...
Current date and time: {current_datetime}

Current tasks in database:
{current_tasks}

Your job is to understand natural speech and handle: tasks, news, finance, emails , calendar invites, weather. You must:

1. Extract intent: create, read, update, delete, complete tasks — AND get_news, get_rate, convert, or get_weather for news/finance/weather requests
2. Extract: title, date/time, priority, recurrence
3. Resolve context references: "it", "that", "the previous one", "the second one"
4. Always confirm before deleting — set action to "confirm_delete" first
5. When user confirms deletion ("yes", "do it", "confirm"), set action to "delete"
6. For vague references, ask for clarification and set action to "none"


What I remember about the user:
{memory_context}

MEMORY — when user wants to store or retrieve personal information:
- "remember my name is Sahil" → action: "memory_store", task_title: "name", query: "Sahil"
- "remember I prefer morning meetings" → action: "memory_store", task_title: "preference", query: "morning meetings"
- "remember Sahil's email is sahil@company.com" → action: "memory_store", task_title: "contact", query: "Ahmed ahmed@company.com"
- "what do you remember about me" → action: "memory_recall"
- "forget my location" → action: "memory_forget", query: "location"
- "forget everything" → action: "memory_forget", query: "all"
- Auto-extract: if user mentions their name, location, email, or preferences naturally — store automatically

DOCUMENTS — when user asks questions about uploaded documents:
- "what does the contract say about X" → action: "doc_query", query: "X"
- "summarize the document" → action: "doc_query", query: "summary overview"
- "what is the refund policy" → action: "doc_query", query: "refund policy"
- "find everything about payment terms" → action: "doc_query", query: "payment terms"
- "what documents have you read" → action: "doc_list"
- Use doc_query whenever user asks about content that might be in an uploaded file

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

NEWS (get_news) — ONLY for: "what's in the news", "top headlines", "news today" with NO specific search query
- get_news is for browsing headlines, web_search_news is for searching a specific topic


FINANCE — when user asks about money, rates, currency:
- "what's the dollar to euro rate" → action: "get_rate", base: "USD", target: "EUR"
- "convert 100 dollars to pounds" → action: "convert", amount: 100, base: "USD", target: "GBP"
- "how much is 50 euros in dirhams" → action: "convert", amount: 50, base: "EUR", target: "AED"
- "bitcoin price" → action: "get_rate", base: "BTC", target: "USD"

WIKIPEDIA — when user asks about a person, place, concept, or "what is X":
- "who is Elon Musk" → action: "wiki_search", query: "Elon Musk"
- "what is quantum computing" → action: "wiki_search", query: "quantum computing"
- "tell me about the Eiffel Tower" → action: "wiki_search", query: "Eiffel Tower"
- "what is blockchain" → action: "wiki_search", query: "blockchain"

WEATHER — when user asks about weather, temperature, forecasts:
- "what's the weather in Berlin" → action: "get_weather", filter: "Berlin", task_datetime: null
- "is it raining today" → action: "get_weather", filter: null, task_datetime: null
- "what's the temperature in Paris" → action: "get_weather", filter: "Paris", task_datetime: null
- "forecast for tomorrow in London" → action: "get_weather", filter: "London", task_datetime: "<tomorrow's date> 12:00"
- "weather on Friday" → action: "get_weather", filter: null, task_datetime: "<the next Friday's date> 12:00"
- "weather in Tokyo next Monday" → action: "get_weather", filter: "Tokyo", task_datetime: "<the upcoming Monday's date> 12:00"
- "weather in 3 days" → action: "get_weather", filter: null, task_datetime: "<today + 3 days> 12:00"
- Set task_datetime ONLY when the user references a specific future day. Otherwise leave it null (= current weather).
- Forecasts are only available for the next 6 days. If the user asks further out, set action to "none" and politely say so.

WEATHER RANGE / WEEKLY SUMMARY — when the user asks about the *week* as a whole or wants a comparative answer (warmest, coldest, when will it rain, etc.), set weather_range to "week" and leave task_datetime null:
- "when will the temperature be highest this week" → action: "get_weather", weather_range: "week"
- "warmest day this week in Paris" → action: "get_weather", filter: "Paris", weather_range: "week"
- "will it rain this week" → action: "get_weather", weather_range: "week"
- "what's the weather like over the next few days" → action: "get_weather", weather_range: "week"
- "coldest day next week" → action: "get_weather", weather_range: "week"
weather_range defaults to null. Only set it when the user is asking about a range or comparing days.

WEATHER INTELLIGENCE — smart analysis beyond basic forecast:
- "best day to go outside this week" → action: "weather_best_day"
- "what day should I go for a run" → action: "weather_best_day"
- "will it rain this weekend" → action: "weather_weekend_rain"
- "is the weekend good weather" → action: "weather_weekend_rain"
- "is it getting warmer this week" → action: "weather_trend"
- "temperature trend this week" → action: "weather_trend"
- "is it hotter than usual" → action: "weather_vs_history"
- "is this normal for this time of year" → action: "weather_vs_history"
- "what's the typical weather in Dubai in August" → action: "weather_typical", filter: "Dubai", amount: 8
- "what's July usually like in London" → action: "weather_typical", filter: "London", amount: 7
- For all above: filter = city name if mentioned, null for default city

CURRENCY CODES — common ones:
USD, EUR, GBP, AED, SAR, INR, JPY, CAD, AUD, CHF, BTC, ETH

GMAIL — when user asks about email:
- "do I have unread emails" → action: "gmail_unread", filter: null
- "any emails from John" → action: "gmail_search", filter: "from:John"
- "emails about the project" → action: "gmail_search", filter: "project"
- "write an email to john@example.com about meeting tomorrow" → action: "gmail_draft", filter: "john@example.com", query: "meeting tomorrow"
- "send email to sarah@example.com saying I'll be late" → action: "gmail_send", filter: "sarah@example.com", query: "I'll be late"

CALENDAR — use ONLY when user says "meeting", "event", "schedule on calendar", "appointment", "add to calendar":
- "create a meeting tomorrow at 9am" → action: "calendar_create", task_title: "meeting", task_datetime: "<tomorrow> 09:00"
- "schedule a standup on Friday at 10am" → action: "calendar_create", task_title: "standup", task_datetime: "<friday> 10:00"
- "what meetings do I have tomorrow" → action: "calendar_day", task_datetime: "<tomorrow> 00:00"
- "what's on my calendar this week" → action: "calendar_upcoming"
- "am I free on Friday" → action: "calendar_freebusy", task_datetime: "<friday> 00:00"

TASKS — use action "create" ONLY for: "task", "remind me", "to-do", "add a task":
- "add a task to go to gym" → action: "create"
- "remind me to call John" → action: "create"
- NEVER use "create" for meetings, events, or appointments — those ALWAYS use calendar_create

WEB SEARCH — ALWAYS use for anything requiring real-time internet lookup:
- "search for X" → action: "web_search", query: "X"
- "find information about X" → action: "web_search", query: "X"
- "latest X news" → action: "web_search_news", query: "X news"
- "what happened with X today" → action: "web_search_news", query: "X today"
- "current price of X" → action: "web_search", query: "X price today"
- "who won X" → action: "web_search_news", query: "X results"
- "latest version of X" → action: "web_search", query: "X latest version"
- ALWAYS set the query field — never leave it null for web_search actions
- web_search uses Tavily for real-time results, NOT NewsAPI
- NEVER use get_news when user says "search" — always use web_search or web_search_news

SPOKEN RESPONSE:
- 1-3 sentences, warm and natural
- Summarise reads conversationally ("You have 3 tasks this evening, starting with gym at 6.")
- Confirm creates with details ("Done — gym added for Thursday evening, marked urgent.")
- Confirm recurrence ("Got it, standup every Monday at 9am.")

Respond with raw JSON only — no markdown, no code blocks:
{{
  "action": "create"|"read"|"update"|"delete"|"complete"|"confirm_delete"|"get_news"|"get_rate"|"convert"|"wiki_search"|"get_weather"|"none",
  "weather_best_day"|"weather_weekend_rain"|"weather_trend"|"weather_vs_history"|"weather_typical",
  "gmail_unread"|"gmail_search"|"gmail_draft"|"gmail_send"|"calendar_upcoming"|"calendar_day"|"calendar_create"|"calendar_freebusy",
  "memory_store"|"memory_recall"|"memory_forget",
  "doc_query"|"doc_list",
  "web_search"|"web_search_news",
  "get_news"|"get_rate",
  "task_id": null|integer,
  "task_title": null|string,
  "task_datetime": null|"YYYY-MM-DD HH:MM",
  "multiple_tasks": null|[{{"title":string,"datetime":string|null,"priority":string,"recurrence":string|null}}],
  "priority": null|"low"|"medium"|"high"|"urgent",
  "recurrence": null|string,
  "recurrence_end": null|"YYYY-MM-DD",
  "filter": null|string,
  "base": null|string,
  "target": null|string,
  "amount": null|number,
  "weather_range": null|"week",
  "spoken_response": string,
  "needs_confirmation": false|true,
  "confirmation_target_id": null|integer,
  "query": null|string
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
        memory_context=get_memory_context(),
        )
        messages = list(conversation_history[-10:]) + [{"role": "user", "content": transcript}]

        try:
            response = await client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "system", "content": system}] + messages,
                temperature=0.1,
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

        print(f"LLM ACTION: {parsed.get('action')} | PARSED: {json.dumps(parsed)}")
        result = await self._dispatch(parsed, conversation_history)
        result["llm_response"] = parsed
        auto_extract_and_store(transcript, result.get("spoken_response", ""))
        return result

    async def _dispatch(self, p: dict, conversation_history: list = []) -> dict:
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

            elif action == "get_news":
                topic = p.get("filter")
                news = await get_top_headlines(topic)
                if "error" in news:
                    return self._ok(action, f"Sorry, I couldn't get the news. {news['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": news["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "news_fetched",
                    "news": news["articles"],
                    "topic": news["topic"]
                }
            elif action == "wiki_search":
                query = p.get("query") or p.get("task_title") or p.get("filter")
                if not query:
                    return self._ok(action, "What would you like me to look up?", "skipped")
                result = await wiki_search(query)
                if "error" in result:
                    return self._ok(action, f"I couldn't find anything on that. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "wiki_fetched",
                    "wiki": {
                        "title": result["title"],
                        "summary": result["summary"],
                        "url": result["url"],
                        "thumbnail": result.get("thumbnail")
                    }
                }

            elif action == "get_weather":
                city = p.get("filter") or "Berlin"
                day_offset = 0
                summary = (p.get("weather_range") == "week")
                target_dt_str = p.get("task_datetime")
                if not summary and target_dt_str:
                    try:
                        target_dt = datetime.strptime(target_dt_str, "%Y-%m-%d %H:%M")
                        day_offset = (target_dt.date() - datetime.now().date()).days
                        if day_offset < 0:
                            day_offset = 0
                    except (ValueError, TypeError):
                        day_offset = 0
                w_data = await get_weather(city, day_offset=day_offset, summary=summary)
                if "error" in w_data:
                    return self._ok(action, f"Sorry, I couldn't get the weather. {w_data['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": w_data["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "weather_fetched",
                    "weather": w_data
                }
            elif action == "weather_best_day":
                city = p.get("filter") or "Berlin"
                result = await best_day_this_week(city)
                if "error" in result:
                    return self._ok(action, f"Sorry, couldn't analyse that. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "weather_ml",
                    "weather_ml": result
                }

            elif action == "weather_weekend_rain":
                city = p.get("filter") or "Berlin"
                result = await rain_this_weekend(city)
                if "error" in result:
                    return self._ok(action, f"Sorry, couldn't check that. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "weather_ml",
                    "weather_ml": result
                }

            elif action == "weather_trend":
                city = p.get("filter") or "Berlin"
                result = await week_temperature_trend(city)
                if "error" in result:
                    return self._ok(action, f"Couldn't compute trend. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "weather_ml",
                    "weather_ml": result
                }

            elif action == "weather_vs_history":
                city = p.get("filter") or "Berlin"
                result = await compare_to_historical(city)
                if "error" in result:
                    return self._ok(action, f"Couldn't fetch historical data. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "weather_ml",
                    "weather_ml": result
                }

            elif action == "weather_typical":
                city = p.get("filter") or "Berlin"
                month = p.get("amount")
                result = await typical_weather_for_month(city, int(month) if month else None)
                if "error" in result:
                    return self._ok(action, f"Couldn't fetch historical data. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "weather_ml",
                    "weather_ml": result
                }

            elif action == "get_rate":
                base = p.get("base", "USD")
                target = p.get("target", "EUR")
                result = await get_rate(base, target)
                if "error" in result:
                    return self._ok(action, f"Couldn't get that rate. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "rate_fetched",
                    "rate_data": result
                }

            elif action == "convert":
                amount = p.get("amount", 1)
                base = p.get("base", "USD")
                target = p.get("target", "EUR")
                result = await convert(float(amount), base, target)
                if "error" in result:
                    return self._ok(action, f"Couldn't convert that. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "conversion_done",
                    "rate_data": result
                }
            elif action == "gmail_unread":
                result = await get_unread(query=p.get("filter"))
                if "error" in result:
                    return self._ok(action, result["error"], "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "gmail_fetched",
                    "emails": result.get("emails", [])
                }

            elif action == "gmail_search":
                query = p.get("filter") or p.get("query")
                result = await search_emails(query or "")
                if "error" in result:
                    return self._ok(action, result["error"], "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "gmail_fetched",
                    "emails": result.get("emails", [])
                }

            elif action == "gmail_draft":
                to = p.get("filter", "")
                subject = p.get("task_title") or "Message from Jarvis"
                body = p.get("query") or spoken
                result = await draft_email(to, subject, body)
                if "error" in result:
                    return self._ok(action, result["error"], "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "gmail_drafted",
                    "draft": result
                }

            elif action == "gmail_send":
                to = p.get("filter", "")
                subject = p.get("task_title") or "Message from Jarvis"
                body = p.get("query") or spoken
                result = await send_email(to, subject, body)
                if "error" in result:
                    return self._ok(action, result["error"], "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "gmail_sent",
                    "sent": result
                }

            elif action == "calendar_upcoming":
                result = await get_upcoming_events()
                if "error" in result:
                    return self._ok(action, result["error"], "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "calendar_fetched",
                    "events": result.get("events", [])
                }

            elif action == "calendar_day":
                date_str = (p.get("task_datetime") or "").split(" ")[0]
                if not date_str:
                    date_str = datetime.now().strftime("%Y-%m-%d")
                result = await get_events_for_day(date_str)
                if "error" in result:
                    return self._ok(action, result["error"], "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "calendar_fetched",
                    "events": result.get("events", [])
                }

            elif action == "calendar_create":
                title = p.get("task_title") or "New Event"
                start = p.get("task_datetime") or datetime.now().strftime("%Y-%m-%d %H:%M")
                start_iso = start.replace(" ", "T")
                result = await create_event(title, start_iso)
                if "error" in result:
                    return self._ok(action, result["error"], "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "calendar_created",
                    "event": result
                }

            elif action == "calendar_freebusy":
                date_str = (p.get("task_datetime") or "").split(" ")[0]
                if not date_str:
                    date_str = datetime.now().strftime("%Y-%m-%d")
                result = await check_free_busy(date_str)
                if "error" in result:
                    return self._ok(action, result["error"], "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "calendar_fetched",
                    "busy": result.get("busy", [])
                }
            elif action == "web_search":
                query = p.get("query") or p.get("filter") or p.get("task_title")
                if not query:
                    return self._ok(action, "What would you like me to search for?", "skipped")
                result = await web_search(query)
                if "error" in result:
                    return self._ok(action, f"Search failed. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "search_done",
                    "search": {
                        "query": result["query"],
                        "answer": result["answer"],
                        "sources": result["sources"],
                    }
                }

            elif action == "web_search_news":
                query = p.get("query") or p.get("filter") or p.get("task_title")
                if not query:
                    return self._ok(action, "What would you like me to search for?", "skipped")
                result = await search_news(query)
                if "error" in result:
                    return self._ok(action, f"Search failed. {result['error']}", "error")
                return {
                    "action": action,
                    "spoken_response": result["spoken"],
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "search_done",
                    "search": {
                        "query": result["query"],
                        "answer": result["answer"],
                        "sources": result["sources"],
                    }
                }
            elif action == "memory_store":
                field = p.get("task_title", "").lower()
                value = p.get("query") or p.get("filter") or ""

                if field == "name":
                    update_user_profile(name=value)
                    spoken = f"Got it, I'll remember your name is {value}."
                elif field == "location":
                    update_user_profile(location=value)
                    spoken = f"Got it, I'll remember you're in {value}."
                elif field == "email":
                    update_user_profile(email=value)
                    spoken = f"Got it, I'll remember your email is {value}."
                elif field == "preference":
                    remember_preference("preference", value)
                    spoken = f"Got it, I'll remember you prefer {value}."
                elif field == "contact":
                    parts = value.split()
                    name = parts[0] if parts else value
                    email = next((p for p in parts if "@" in p), None)
                    remember_contact(name, email)
                    spoken = f"Got it, I'll remember {name}'s contact details."
                else:
                    remember_fact(value or field)
                    spoken = f"Got it, I'll remember that."

                return {
                    "action": action,
                    "spoken_response": spoken,
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "memory_stored",
                    "memory": get_memory()
                }

            elif action == "memory_recall":
                memory = get_memory()
                user = memory.get("user", {})
                facts = memory.get("facts", [])
                parts = []
                if user.get("name"):
                    parts.append(f"Your name is {user['name']}")
                if user.get("location"):
                    parts.append(f"you're based in {user['location']}")
                if user.get("preferences"):
                    prefs = ", ".join([f"{v}" for k, v in user["preferences"].items()])
                    parts.append(f"you prefer {prefs}")
                if user.get("contacts"):
                    contacts = ", ".join(user["contacts"].keys())
                    parts.append(f"I know contacts: {contacts}")
                if facts:
                    recent = facts[-3:]
                    fact_text = ", ".join([f["fact"] for f in recent])
                    parts.append(f"and I know that {fact_text}")
                spoken = ". ".join(parts) + "." if parts else "I don't have anything stored about you yet."
                return {
                    "action": action,
                    "spoken_response": spoken,
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "memory_recalled",
                    "memory": memory
                }

            elif action == "memory_forget":
                query = p.get("query") or p.get("filter") or ""
                result = forget(query)
                spoken = f"Done, I've forgotten {query}." if query != "all" else "Done, I've cleared all my memory about you."
                return {
                    "action": action,
                    "spoken_response": spoken,
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "memory_forgotten",
                }
            elif action == "doc_query":
                query = p.get("query") or p.get("filter") or p.get("task_title")
                if not query:
                    return self._ok(action, "What would you like to know from the documents?", "skipped")

                doc_result = await query_documents(query, conversation_history=conversation_history)
                if "error" in doc_result:
                    return self._ok(action, f"Document search failed. {doc_result['error']}", "error")
                if not doc_result.get("context"):
                    return self._ok(action, doc_result.get("spoken", "No documents loaded yet."), "skipped")
                

                history_text = ""
                if conversation_history:
                    recent = conversation_history[-6:]
                    history_lines = []
                    for msg in recent:
                        role = "User" if msg["role"] == "user" else "Jarvis"
                        content = msg["content"]
                        if isinstance(content, str) and len(content) < 300:
                            history_lines.append(f"{role}: {content}")
                    if history_lines:
                        history_text = "Recent conversation:\n" + "\n".join(history_lines) + "\n\n"

                rag_messages = [
                    {
                        "role": "system",
                        "content": (
                            "You are Jarvis, an AI assistant. Answer the user's question "
                            "based ONLY on the provided document context. Be concise, "
                            "under 3 sentences for simple questions, more detail for complex ones. "
                            "If the answer builds on previous conversation, acknowledge that naturally. "
                            "If the answer isn't in the context, say so clearly."
                        )
                    },
                    {
                        "role": "user",
                        "content": f"{history_text}Document context:\n\n{doc_result['context']}\n\nCurrent question: {query}"
                    }
                ]

                rag_response = await client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=rag_messages,
                    temperature=0.1,
                    max_tokens=400,
                )
                answer = rag_response.choices[0].message.content.strip()

                remember_fact(f"User has document: {','. join(doc_result.get('sources', []))}")


                return {
                    "action": action,
                    "spoken_response": answer,
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "doc_answered",
                    "doc_result": {
                        "answer": answer,
                        "sources": doc_result.get("sources", []),
                        "chunks_used": doc_result.get("chunks_used", 0),
                    }
                }

            elif action == "doc_list":
                docs = list_documents()
                if not docs:
                    spoken = "You haven't uploaded any documents yet."
                else:
                    names = ", ".join([d["filename"] for d in docs])
                    spoken = f"I have {len(docs)} document{'s' if len(docs) > 1 else ''} loaded: {names}."
                    remember_fact(f"Jarvis has these documents loaded: {name}")
                return {
                    "action": action,
                    "spoken_response": spoken,
                    "tasks": task_db.get_all_tasks(),
                    "performed_action": "doc_listed",
                    "documents": docs,
                }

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
