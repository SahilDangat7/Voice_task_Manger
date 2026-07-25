from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from contextlib import asynccontextmanager

from database import init_db
from agent import JarvisAgent
import tasks as task_db
from services.news import get_top_headlines
from services.finance import get_rate, convert
from services.weather import get_weather

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from services.google_auth import is_connected
from fastapi import File, UploadFile
import shutil
from services.rag import ingest_document, query_documents, list_documents, delete_document
from pathlib import Path


scheduler = AsyncIOScheduler()


async def _process_recurring_tasks():
    due = task_db.get_due_recurring_tasks()
    for task in due:
        task_db.update_task(task["id"], completed=True)
        task_db.spawn_next_recurrence(task)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler.add_job(_process_recurring_tasks, IntervalTrigger(minutes=1),
                      id="recurring", replace_existing=True)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="Jarvis API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = JarvisAgent()


class TranscriptRequest(BaseModel):
    transcript: str
    conversation_history: Optional[List[dict]] = []


@app.post("/transcript")
async def process_transcript(request: TranscriptRequest):
    try:
        return await agent.process(request.transcript, request.conversation_history)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tasks")
async def get_tasks():
    return task_db.get_all_tasks()


@app.get("/tasks/due")
async def get_due_tasks():
    return task_db.get_due_recurring_tasks()


@app.delete("/tasks/{task_id}")
async def delete_task(task_id: int):
    if not task_db.get_task_by_id(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    task_db.delete_task(task_id)
    return {"status": "deleted", "task_id": task_id}


@app.patch("/tasks/{task_id}/complete")
async def complete_task(task_id: int):
    if not task_db.get_task_by_id(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return task_db.update_task(task_id, completed=True)


@app.get("/health")
async def health():
    return {"status": "ok", "scheduler": scheduler.running}


@app.get("/news")
async def get_news(topic: Optional[str] = None):
    result = await get_top_headlines(topic)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@app.get("/rates")
async def get_rates(base: str = "USD", target: str = "EUR"):
    result = await get_rate(base.upper(), target.upper())
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@app.get("/convert")
async def convert_currency(amount: float, base: str = "USD", target: str = "EUR"):
    result = await convert(amount, base.upper(), target.upper())
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@app.get("/weather")
async def get_weather_data(city: Optional[str] = None):
    result = await get_weather(city)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@app.get("/google/connect")
async def google_connect():
    from services.google_auth import authenticate
    try:
        authenticate()
        return {"status": "connected"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/google/status")
async def google_status():
    from services.google_auth import is_connected
    return {"connected": is_connected()}

@app.get("/google/callback")
async def google_callback(code: str):
    from fastapi.responses import HTMLResponse
    try:
        exchange_code(code)
        return HTMLResponse("""...""")
    except Exception as e:
        return HTMLResponse(f"<html><body><h2>❌ Error: {str(e)}</h2></body></html>")


@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    allowed = {".pdf", ".txt"}
    suffix = Path(file.filename).suffix.lower()
    if suffix not in allowed:
        raise HTTPException(status_code=400, detail="Only PDF and TXT files allowed")
    save_path = Path("uploads") / file.filename
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    result = await ingest_document(save_path, file.filename)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@app.get("/documents")
async def get_documents():
    return list_documents()


@app.delete("/documents/{doc_id}")
async def remove_document(doc_id: str):
    result = delete_document(doc_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result