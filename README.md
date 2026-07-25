# Jarvis — Voice Task Intelligence

A voice-driven AI task manager. Say "Hey Jarvis", speak naturally, and Jarvis creates, updates, deletes, and reads back your tasks using conversational AI.

🔗 **Live Demo**: https://jarvis-frontend-seven.vercel.app

---

## Features

- 🎙️ **Wake word activation** — say "Hey Jarvis" to activate, no clicking required
- 🧠 **Natural language understanding** — powered by Groq (llama-3.3-70b)
- ✅ **Full voice CRUD** — create, read, update, delete tasks by voice
- 🔁 **Recurring tasks** — "every Monday at 9am", "daily standup at 8"
- ⚡ **Task priorities** — urgent, high, medium, low — inferred from speech
- 🔍 **Fuzzy matching** — finds tasks even with typos or partial names
- 🕐 **Time-of-day filtering** — "what are my evening tasks?"
- 🔔 **Browser notifications** — alerts 5 minutes before a task is due
- 🗣️ **ElevenLabs TTS** — real Jarvis-like voice responses (Adam voice)
- 💬 **Context awareness** — understands "move it", "the second one", "that task"
- 🔒 **Confirm before delete** — asks for confirmation before any deletion

---

## Tech Stack

**Backend**
- Python, FastAPI, SQLite
- Groq SDK (llama-3.3-70b-versatile)
- APScheduler (recurring task automation)
- rapidfuzz (fuzzy task matching)
- Deployed on Fly.io

**Frontend**
- React 19 + Vite 6
- Web Speech API (STT)
- ElevenLabs API (TTS)
- Deployed on Vercel

---

## Local Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- Chrome or Edge (Web Speech API required)

### Backend

```bash
cd backend
pip install -r requiremnets.txt
```

Create a `.env` file in `backend/`:
GROQ_API_KEY=your_groq_api_key_here

Run the server:
```bash
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
```

Create a `.env` file in `frontend/`:
VITE_API_URL= http://localhost:8000 
VITE_ELEVENLABS_API_KEY=your_elevenlabs_api_key_here

Run the dev server:
```bash
npm run dev
```

Open http://localhost:5173

---

## Environment Variables

| Variable | Where | Description |
|---|---|---|
| `GROQ_API_KEY` | backend/.env | Groq API key for LLM |
| `VITE_API_URL` | frontend/.env | Backend URL |
| `VITE_ELEVENLABS_API_KEY` | frontend/.env | ElevenLabs API key for voice |

---

## Usage

1. Open the app in Chrome or Edge
2. Click the orb to start
3. Say **"Hey Jarvis"** to activate
4. Speak your command naturally:

| You say | What happens |
|---|---|
| "Create a gym task tomorrow at 7am" | Task created |
| "What are my morning tasks?" | Lists tasks 6am–12pm |
| "Mark the gym task as done" | Task completed |
| "Delete the meeting" | Asks for confirmation |
| "Add a standup every Monday at 9am" | Recurring task created |
| "Move it to 3pm" | Updates last referenced task |
| "What do I have today?" | Reads out today's tasks |

---

## Project Structure
Voice_task_Manger/ ├── backend/ │ ├── main.py # FastAPI app + APScheduler │ ├── agent.py # Groq LLM + action dispatcher │ ├── tasks.py # CRUD + fuzzy matching + filtering │ ├── database.py # SQLite connection + migrations │ ├── models.py # Pydantic models │ ├── Dockerfile # Fly.io deployment │ └── fly.toml # Fly.io config └── frontend/ ├── src/ │ ├── App.jsx # Main layout + notification logic │ ├── hooks/useVoiceAssistant.js # Voice state machine │ ├── services/api.js # Axios client │ └── components/ │ ├── JarvisOrb.jsx │ ├── TaskList.jsx │ ├── Conversation.jsx │ └── StatusBar.jsx └── vite.config.js

---

## Deployment

- **Backend**: Fly.io with persistent SQLite volume at `/data/jarvis.db`
- **Frontend**: Vercel with environment variables set via Vercel dashboard
