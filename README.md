<p align="center">
  <h1 align="center">🧠 IntentFlow AI</h1>
  <p align="center">
    <strong>Turn any natural-language goal into a structured, phased action plan — powered by AI.</strong>
  </p>
  <p align="center">
    <a href="#features">Features</a> •
    <a href="#demo">Demo</a> •
    <a href="#tech-stack">Tech Stack</a> •
    <a href="#getting-started">Getting Started</a> •
    <a href="#api-reference">API Reference</a> •
    <a href="#architecture">Architecture</a> •
    <a href="#license">License</a>
  </p>
</p>

---

## ✨ Overview

**IntentFlow AI** is an intelligent goal-planning application that transforms free-form goals (e.g. *"Prepare for placements in 30 days"*) into detailed, day-by-day or phase-by-phase workflows. If you miss a day, the AI will **rebalance** your entire plan so you stay on track.

Built with a **FastAPI** backend and a **React + Vite** frontend, it leverages **Hugging Face Inference API** to extract intent, generate plans, and adapt schedules on the fly.

---

## 📸 Demo

<p align="center">
  <img src="demo.png" alt="IntentFlow AI Demo" width="700" />
</p>

---

## 🚀 Features

| Feature | Description |
|---------|-------------|
| 🎯 **Intent Extraction** | Parses natural-language goals into structured fields — goal, duration (days), and domain |
| 📋 **Workflow Generation** | Creates detailed, topic-wise day-by-day or phased study/project plans |
| 🔄 **Adaptive Rebalancing** | Missed a day? The AI redistributes remaining tasks without overloading any single day |
| 🛡️ **Deterministic Fallback** | Works even without an API token — falls back to a smart rule-based planner |
| 🌐 **Domain Awareness** | Recognizes domains like Software Engineering, Data Science, Cybersecurity, and Placement Prep |
| ⚡ **Real-time UI** | Clean, responsive dark-themed interface with loading states and error feedback |

---

## 🛠️ Tech Stack

### Backend
- **[FastAPI](https://fastapi.tiangolo.com/)** — High-performance Python web framework
- **[Uvicorn](https://www.uvicorn.org/)** — ASGI server
- **[Hugging Face Hub](https://huggingface.co/docs/huggingface_hub)** — Inference API client
- **[Pydantic](https://docs.pydantic.dev/)** — Data validation
- **[python-dotenv](https://github.com/theskumar/python-dotenv)** — Environment variable management

### Frontend
- **[React 18](https://react.dev/)** — UI library
- **[Vite 5](https://vite.dev/)** — Lightning-fast dev server and bundler

### AI Model
- **[Qwen/Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)** — Default LLM (configurable via `.env`)

---

## 📁 Project Structure

```
IntentFlow-AI/
├── backend/
│   ├── main.py                          # FastAPI app entry point + CORS config
│   ├── requirements.txt                 # Python dependencies
│   ├── .env.example                     # Environment variable template
│   ├── routes/
│   │   ├── intent.py                    # POST /extract-intent
│   │   └── workflow.py                  # POST /generate-workflow & /adapt-workflow
│   └── services/
│       ├── hf_inference_service.py      # HuggingFace inference + fallback logic
│       └── hf_errors.py                 # Error mapping for HF API responses
├── frontend/
│   ├── index.html                       # HTML entry point
│   ├── package.json                     # Node dependencies
│   ├── vite.config.js                   # Vite configuration
│   └── src/
│       ├── main.js                      # React DOM entry
│       ├── App.jsx                      # Main app — orchestrates API flow
│       ├── index.css                    # Global styles (dark theme)
│       └── components/
│           ├── InputBox.jsx             # Goal input textarea + generate button
│           └── WorkflowDisplay.jsx      # Timeline view + missed-day controls
├── .gitignore
└── README.md
```

---

## 🏁 Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** and **npm**
- A **Hugging Face** account with an API token ([get one free](https://huggingface.co/settings/tokens))

### 1. Clone the Repository

```bash
git clone https://github.com/ChittibotulaNiharika/Srijan_IntentFlow_AI.git
cd Srijan_IntentFlow_AI
```

### 2. Backend Setup

```bash
cd backend

# (Optional) Create a virtual environment
python -m venv venv
source venv/bin/activate      # Linux/Mac
# venv\Scripts\activate       # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your Hugging Face token:
#   HUGGING_FACE_HUB_TOKEN=hf_your_token_here
```

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install
```

### 4. Run the Application

Open **two terminals**:

**Terminal 1 — Backend** (runs on port 8000):
```bash
cd backend
uvicorn main:app --reload --port 8000
```

**Terminal 2 — Frontend** (runs on port 5173):
```bash
cd frontend
npm run dev
```

### 5. Open in Browser

Navigate to **[http://localhost:5173](http://localhost:5173)** and start planning! 🎉

---

## ⚙️ Environment Variables

Create a `backend/.env` file based on `.env.example`:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `HUGGING_FACE_HUB_TOKEN` | ✅ | — | Your HuggingFace API token ([get one here](https://huggingface.co/settings/tokens)) |
| `HF_MODEL` | ❌ | `Qwen/Qwen2.5-7B-Instruct` | Model ID to use for inference |
| `HF_INFERENCE_PROVIDER` | ❌ | `auto` | Inference provider routing strategy |

> **Note:** The app includes a deterministic fallback planner, so it will still generate plans even without a valid token — just without AI-powered specificity.

---

## 📡 API Reference

### Health Check

```
GET /health
```
**Response:** `{ "status": "ok" }`

---

### Extract Intent

```
POST /extract-intent
```

Parses a natural-language goal into structured fields.

**Request Body:**
```json
{
  "goal": "Learn React and build a portfolio website in 20 days"
}
```

**Response:**
```json
{
  "goal": "Learn React and build a portfolio website",
  "duration": 20,
  "domain": "software engineering"
}
```

---

### Generate Workflow

```
POST /generate-workflow
```

Generates a detailed phased plan from a goal and duration.

**Request Body:**
```json
{
  "goal": "Learn React and build a portfolio website",
  "duration": 20
}
```

**Response:**
```json
[
  {
    "start_day": 1,
    "end_day": 1,
    "description": "- Set up Node.js and create a React app with Vite\n- Understand JSX syntax and component structure\n- Build your first functional component"
  },
  {
    "start_day": 2,
    "end_day": 2,
    "description": "- Learn props and state management with useState\n- Practice passing data between parent and child components\n- Build a simple counter app"
  }
]
```

---

### Adapt Workflow

```
POST /adapt-workflow
```

Rebalances an existing plan after a missed day.

**Request Body:**
```json
{
  "current_plan": [
    { "start_day": 1, "end_day": 3, "description": "Phase 1 tasks..." },
    { "start_day": 4, "end_day": 7, "description": "Phase 2 tasks..." }
  ],
  "missed_day": 2
}
```

**Response:** Updated plan array with redistributed tasks.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Frontend (React)                  │
│                  http://localhost:5173                │
│                                                      │
│  ┌──────────┐   ┌───────────────────┐               │
│  │ InputBox │──▶│       App.jsx      │               │
│  └──────────┘   │  (state + fetch)   │               │
│                 └────────┬──────────┘               │
│  ┌──────────────────────┐│                          │
│  │  WorkflowDisplay     │◀                          │
│  │  (timeline + adapt)  │                           │
│  └──────────────────────┘                           │
└───────────────────┬─────────────────────────────────┘
                    │ REST API calls
                    ▼
┌─────────────────────────────────────────────────────┐
│                  Backend (FastAPI)                  │
│                  http://localhost:8000              │
│                                                     │
│  ┌──────────────┐  ┌──────────────────┐             │
│  │ /extract-    │  │ /generate-       │             │
│  │  intent      │  │  workflow        │             │
│  └──────┬───────┘  └────────┬─────────┘             │
│         │                   │                       │
│  ┌──────┴───────────────────┴─────────┐             │
│  │      hf_inference_service.py       │             │
│  │  (prompt engineering + parsing)    │             │
│  └──────────────┬─────────────────────┘             │
│                 │                                   │
│  ┌──────────────▼─────────────────────┐             │
│  │    Deterministic Fallback Engine   │             │
│  │  (rule-based plan when AI fails)   │             │
│  └────────────────────────────────────┘             │
└───────────────────┬─────────────────────────────────┘
                    │ Inference API
                    ▼
┌─────────────────────────────────────────────────────┐
│            Hugging Face Inference API               │
│         Qwen/Qwen2.5-7B-Instruct (default)          │
└─────────────────────────────────────────────────────┘
```

---

## 🧩 How It Works

1. **User enters a goal** in natural language (e.g. *"Prepare for placements in 30 days"*)
2. **Intent extraction** — The AI parses the input into structured fields: `goal`, `duration`, and `domain`
3. **Workflow generation** — A detailed day-by-day plan is generated with specific subtopics and activities
4. **Display** — The plan renders as a timeline with color-coded phase cards
5. **Adaptation** — If the user marks a missed day, the AI redistributes tasks across remaining days without overloading

---

## 🔧 Troubleshooting

| Issue | Solution |
|-------|----------|
| `401` / `403` from Hugging Face | Check that your `HUGGING_FACE_HUB_TOKEN` in `.env` is correct and active |
| `429` Rate limited | Wait 1–2 minutes and retry, or switch to a lighter model in `.env` |
| `504` Model timeout | The model may be cold-starting on HF free tier — retry after 30–60 seconds |
| Frontend can't reach backend | Ensure backend is running on port `8000` and CORS origins include your frontend URL |
| Plan looks generic | Upgrade `HF_MODEL` to a larger model for more detailed outputs |

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

<p align="center">
  Built with ❤️ using FastAPI, React, and Hugging Face
</p>
