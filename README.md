<p align="center">
  <h1 align="center">🧠 IntentFlow AI</h1>
  <p align="center">
    <strong>Turn any natural-language goal into a structured, phased action plan — powered by AI.</strong>
  </p>
  <p align="center">
    <a href="#features">Features</a> •
    <a href="#showcase">Showcase</a> •
    <a href="#tech-stack">Tech Stack</a> •
    <a href="#getting-started">Getting Started</a> •
    <a href="#api-reference">API Reference</a> •
    <a href="#architecture">Architecture</a>
  </p>
</p>

---

## ✨ Overview

**IntentFlow AI** is an intelligent, multi-session goal-planning application that transforms free-form goals (e.g., *"Master Data Structures in 3 weeks"* or *"Learn Guitar"*) into granular, strictly planned daily schedules or learning phases.

It uses a **6-Stage Pipeline** (`Goal` → `Topics` → `Plan` → `Track` → `Adapt` → `Explain`), powered by the **Hugging Face Inference API**, to not only generate custom curriculums but to intelligently **rebalance** them if you ever miss a day.

---

## 📸 Showcase

### 1. Multi-Session Navigation & Smart Goal Analysis
Analyze any goal based on domain, extract durations dynamically, and manage multiple concurrent learning sessions through the sidebar.
<p align="center">
  <img src="assets/sidebar.png" alt="Sidebar and Goals" width="800" />
</p>

### 2. AI Topic Extraction
The system intelligently extracts real-world, specific subtopics based on user goals. Select what you want to learn, or add custom topics manually.
<p align="center">
  <img src="assets/topics.png" alt="Topic Extraction" width="800" />
</p>

### 3. Generated Action Plans (with Carry-Forward Adaptability)
Phase-by-phase action plans constrained strictly to your selected topics. Features one-click progress tracking and an **Adapt** panel to re-distribute tasks smoothly if you miss days.
<p align="center">
  <img src="assets/plan.png" alt="Generated Action Plan" width="800" />
</p>

### 4. Rich AI Phase Explanations
Need a deeper dive? The **Explain** drawer offers a detailed strategy, rationale for the learning order, and practical execution tips for every single phase.
<p align="center">
  <img src="assets/explain.png" alt="AI Phase Explanation" width="800" />
</p>

---

## 🚀 Features

| Feature | Description |
|---------|-------------|
| 🎯 **Intent Extraction** | Parses natural-language goals into structured fields — goal, duration (days), and domain. |
| 🗂 **Multi-Session Support** | Keep track of multiple distinct goals simultaneously. State automatically persists locally. |
| 🏷️ **Topic Extraction** | Suggests specific, concrete subtopics avoiding generic filler, tailored to your exact domain. |
| 📋 **Workflow Generation** | Creates customized phase-by-phase study/project plans restricted exactly to topics you selected. |
| 🔄 **Adaptive Rebalancing** | Missed a day? The AI redistributes pending/missed tasks across future phases intelligently. |
| 💡 **Phase Explanation** | AI-generated learning strategy, sequence rationale, and practical tips per phase. |
| 🌐 **Domain Awareness** | Dynamically adapts tone/content for software engineering, music, fitness, data science, etc. |
| ⚡ **Premium UI** | Dark-themed, glassmorphic React interface featuring slide-overs, badges, and responsive animations. |

---

## 🛠️ Tech Stack

### Backend
- **[FastAPI](https://fastapi.tiangolo.com/)** — High-performance Python web framework
- **[Uvicorn](https://www.uvicorn.org/)** — ASGI server
- **[Hugging Face Hub](https://huggingface.co/docs/huggingface_hub)** — Inference API client
- **[Pydantic](https://docs.pydantic.dev/)** — Strict data validation

### Frontend
- **[React 18](https://react.dev/)** — UI Library
- **[Vite 5](https://vite.dev/)** — Lightning-fast dev server and bundler
- **Vanilla CSS** — Custom-written responsive tokens and responsive media breakpoints

### AI Capabilities
- **[Qwen/Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)** — Default intelligent core (configurable via `.env`)

---

## 🏁 Getting Started

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** and **npm**
- A **Hugging Face** account with an API token ([get one free](https://huggingface.co/settings/tokens))

### 1. Clone the Repository
```bash
git clone https://github.com/ChittibotulaNiharika/Srijan_IntentFlow_AI.git
cd Srijan_IntentFlow_AI/IntentFlow
```

### 2. Backend Setup
```bash
cd backend

# Create a virtual environment (Optional but Recommended)
python -m venv venv
source venv/bin/activate      # Linux/Mac
# venv\Scripts\activate       # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env

# Edit .env and add your Hugging Face token:
# HUGGING_FACE_HUB_TOKEN=hf_your_token_here
```

### 3. Frontend Setup
```bash
cd ../frontend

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

Navigate to **[http://localhost:5173](http://localhost:5173)** and start planning! 🎉

---

## ⚙️ Environment Variables

Create a `backend/.env` file based on `.env.example`:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `HUGGING_FACE_HUB_TOKEN` | ✅ | — | Your HuggingFace API token |
| `HF_MODEL` | ❌ | `Qwen/Qwen2.5-7B-Instruct` | Model ID to use for inference |
| `HF_INFERENCE_PROVIDER` | ❌ | `auto` | Inference provider routing strategy |

> **Note:** The app includes a deterministic fallback planner, so it will still generate robust workflows even without a valid token — just without AI-powered granular tracking.

---

## 📡 API Reference

### Extract Intent
`POST /extract-intent` -> Parses goal into string, duration integer, and domain string.

### Extract Topics
`POST /extract-topics` -> Returns array of specific conceptual subtopics (e.g. `["Linked Lists", "Graphs"]`)

### Generate Workflow
`POST /generate-workflow` -> Generates structured phases dynamically distributed across the timeframe.

### Adapt Workflow
`POST /adapt-workflow` -> Inputs the `current_plan` + `missed_day` and redistributes tasks contextually using AI logic.

---

## 🏗️ Architecture

```
┌────────────────────────────────────────────────────────┐
│                      Frontend (React)                  │
│  State: sessions[], activeSessionId, localStorage      │
│                                                        │
│  ┌───────────────────┐      ┌─────────────────────────┐│
│  │   InputBox (0)    │      │    TopicsPanel (1)      ││
│  └───────────────────┘      └─────────────────────────┘│
│  ┌───────────────────┐      ┌─────────────────────────┐│
│  │WorkflowDisplay(2+)│      │    ExplainDrawer        ││
│  └───────────────────┘      └─────────────────────────┘│
└─────────────────────┬──────────────────────────────────┘
                      │ REST API calls
                      ▼
┌────────────────────────────────────────────────────────┐
│                    Backend (FastAPI)                   │
│                                                        │
│  ┌─────────────────┐ ┌──────────────┐ ┌──────────────┐ │
│  │ /extract-intent │ │/extract-topic│ │/explain-phase│ │
│  └─────────────────┘ └──────────────┘ └──────────────┘ │
│  ┌─────────────────┐ ┌───────────────────────────────┐ │
│  │/generate-workfl.│ │      /adapt-workflow          │ │
│  └─────────────────┘ └───────────────────────────────┘ │
└──────────────────────┬─────────────────────────────────┘
                       │ Inference API
                       ▼
┌────────────────────────────────────────────────────────┐
│            Hugging Face Inference API                 │
│         Qwen/Qwen2.5-7B-Instruct (default)            │
└────────────────────────────────────────────────────────┘
```

---

## 🧩 How It Works

1. **User enters a goal** in natural language (e.g. *"Master Data Structures in 3 weeks"*)
2. **Intent extraction** — The AI parses the input into structured fields: `goal`, `duration`, and `domain`
3. **Topic Generation** — Extractor identifies specialized subtopics based on the domain.
4. **Workflow generation** — A detailed phase-by-phase plan is generated bound precisely to the chosen subtopics.
5. **Display & Explanation** — The plan renders as a timeline. Users can open an 'Explain' drawer to understand the 'why' behind the AI's phase structure.
6. **Adaptation** — If the user misses a day, the AI automatically and intelligently redistributes tasks across remaining days without overloading.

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

