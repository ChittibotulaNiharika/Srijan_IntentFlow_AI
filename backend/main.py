"""
IntentFlow AI — FastAPI entrypoint.
Mounts intent, topics, workflow, and explain routes; enables CORS for local React dev server.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes import intent, workflow, topics, explain

app = FastAPI(title="IntentFlow AI", version="0.2.0")

# Allow Vite (5173) and CRA (3000) during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(intent.router)
app.include_router(topics.router)
app.include_router(workflow.router)
app.include_router(explain.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": "0.2.0"}
