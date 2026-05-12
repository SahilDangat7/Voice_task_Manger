from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from contextlib import asynccontextmanager

from database import init_db
from agent import JarvisAgent
import tasks as task_db

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger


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