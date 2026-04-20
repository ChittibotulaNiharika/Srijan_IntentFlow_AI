/**
 * App.jsx — Multi-session IntentFlow AI
 *
 * Architecture:
 * - sessions[]: full state per goal, persisted in localStorage
 * - activeSessionId: which session is displayed
 * - All pipeline logic unchanged — just reads/writes from active session
 * - Sidebar for switching/creating sessions
 */
import { useCallback, useEffect, useState } from "react";
import InputBox from "./components/InputBox.jsx";
import TopicsPanel from "./components/TopicsPanel.jsx";
import WorkflowDisplay from "./components/WorkflowDisplay.jsx";
import ExplainDrawer from "./components/ExplainDrawer.jsx";
import Sidebar from "./components/Sidebar.jsx";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

// ── Session factory ────────────────────────────────────────────────
function newSession() {
  return {
    id: crypto.randomUUID(),
    goalText:       "",        // raw textarea value (stage 0)
    intent:         null,      // { goal, duration, domain }
    topics:         [],        // AI-extracted + custom additions
    selectedTopics: [],
    tasks:          [],        // generated plan phases
    completedDays:  [],        // stored as number[] for JSON serialisation
    missedDay:      1,
    stage:          0,         // 0=goal  1=topics  2=plan
    adaptDone:      false,
    explainDone:    false,
  };
}

// ── localStorage helpers ───────────────────────────────────────────
const LS_SESSIONS  = "intentflow_sessions";
const LS_ACTIVE_ID = "intentflow_active_id";

function loadFromStorage() {
  try {
    const raw = localStorage.getItem(LS_SESSIONS);
    if (raw) {
      const sessions = JSON.parse(raw);
      if (Array.isArray(sessions) && sessions.length > 0) {
        const savedId = localStorage.getItem(LS_ACTIVE_ID);
        const activeSessionId = sessions.find(s => s.id === savedId)
          ? savedId
          : sessions[0].id;
        return { sessions, activeSessionId };
      }
    }
  } catch (_) {}
  const first = newSession();
  return { sessions: [first], activeSessionId: first.id };
}

// ── Stage Indicator ────────────────────────────────────────────────
const STAGE_LABELS = ["Goal", "Topics", "Plan", "Track", "Adapt", "Explain"];

function StageIndicator({ activeIdx }) {
  return (
    <nav className="stage-indicator" aria-label="Progress">
      {STAGE_LABELS.map((label, i) => {
        const isDone   = i < activeIdx;
        const isActive = i === activeIdx;
        return (
          <div key={label} className="stage-step">
            {i > 0 && <div className={`stage-line ${isDone ? "done" : ""}`} />}
            <div
              className={`stage-dot ${isDone ? "done" : ""} ${isActive ? "active" : ""}`}
              aria-current={isActive ? "step" : undefined}
            >
              {isDone ? "✓" : i + 1}
            </div>
            <span className={`stage-label ${isDone ? "done" : ""} ${isActive ? "active" : ""}`}>
              {label}
            </span>
          </div>
        );
      })}
    </nav>
  );
}

// ── API helper (unchanged) ─────────────────────────────────────────
function formatApiError(err) {
  if (!err || typeof err !== "object") return "Request failed";
  if (typeof err.detail === "string") return err.detail;
  if (Array.isArray(err.detail))
    return err.detail.map(d => d.msg || JSON.stringify(d)).join("; ");
  return err.detail ? JSON.stringify(err.detail) : "Request failed";
}

async function apiFetch(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(formatApiError(err));
  }
  return res.json();
}

// ── Module-level stash for single-init activeSessionId (Fix C3) ────
let _initActiveId = "";

// ── Fix M4: detect if 30d duration was a silent default ───────────
const _TIME_RE = /\d+\s*(day|week|month|year)/i;
function _isDefaultDuration(goalText, duration) {
  if (duration !== 30) return false;          // only flag the default value
  return !_TIME_RE.test(goalText || "");       // true when goal has no timeframe
}

// ── Main App ───────────────────────────────────────────────────────
export default function App() {

  // ── Session state — loadFromStorage called ONCE to prevent race condition ──
  const [sessions, setSessions]               = useState(() => {
    const init = loadFromStorage();
    // stash activeId into a module-scoped variable so the next useState reads
    // from the same parse result instead of calling loadFromStorage() again.
    _initActiveId = init.activeSessionId;
    return init.sessions;
  });
  const [activeSessionId, setActiveSessionId] = useState(() => _initActiveId);

  // ── UI-only state (not persisted per-session) ──────────────────
  const [goalText, setGoalText]               = useState("");
  const [loading, setLoading]                 = useState(false);
  const [loadingMsg, setLoadingMsg]           = useState("");
  const [error, setError]                     = useState(null);
  const [explainTarget, setExplainTarget]     = useState(null);
  const [explanation, setExplanation]         = useState(null);
  const [explanationLoading, setExplanationLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen]         = useState(false);

  // ── Derive active session ──────────────────────────────────────
  const activeSession = sessions.find(s => s.id === activeSessionId) ?? sessions[0];
  const sid = activeSession?.id;

  // ── Persist sessions & activeId on every change ────────────────
  useEffect(() => {
    try { localStorage.setItem(LS_SESSIONS, JSON.stringify(sessions)); } catch (_) {}
  }, [sessions]);

  useEffect(() => {
    if (activeSessionId) {
      try { localStorage.setItem(LS_ACTIVE_ID, activeSessionId); } catch (_) {}
    }
  }, [activeSessionId]);

  // ── Sync local goalText when active session changes ────────────
  useEffect(() => {
    setGoalText(activeSession?.goalText ?? "");
    setError(null);
    setExplainTarget(null);
    setExplanation(null);
  }, [activeSessionId]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Session CRUD helpers ───────────────────────────────────────
  /**
   * updateSession(id, patch) — the ONLY way to mutate session data.
   * Maps over sessions and merges patch into the matching one.
   */
  const updateSession = useCallback((id, patch) => {
    setSessions(prev => prev.map(s => s.id === id ? { ...s, ...patch } : s));
  }, []);

  const createNewSession = useCallback(() => {
    const session = newSession();
    setSessions(prev => [session, ...prev]);
    setActiveSessionId(session.id);
    setGoalText("");
    setError(null);
    setExplainTarget(null);
    setExplanation(null);
    setSidebarOpen(false);
  }, []);

  const switchSession = useCallback((id) => {
    setActiveSessionId(id);
    setSidebarOpen(false);
  }, []);

  const deleteSession = useCallback((id) => {
    setSessions(prev => {
      const remaining = prev.filter(s => s.id !== id);
      if (remaining.length === 0) {
        const fresh = newSession();
        setActiveSessionId(fresh.id);
        return [fresh];
      }
      setActiveSessionId(cur => cur === id ? remaining[0].id : cur);
      return remaining;
    });
  }, []);

  // ── Compute stage indicator index ──────────────────────────────
  const { stage, adaptDone, explainDone, completedDays: completedArr = [] } = activeSession ?? {};
  const completedDays = new Set(completedArr);
  const trackDone = completedDays.size > 0;
  const stageActiveIdx =
    stage < 2  ? stage
    : explainDone ? 5
    : adaptDone   ? 4
    : trackDone   ? 3
    : 2;

  const totalDays = (activeSession?.tasks?.length)
    ? Math.max(...activeSession.tasks.map(t => Number(t.end_day) || 0))
    : 0;

  // ── Stage 0→1: Analyze Goal (unchanged logic, updateSession) ──
  const analyzeGoal = useCallback(async () => {
    const goal = goalText.trim();
    if (!goal) return;
    setError(null);
    setLoading(true);
    setLoadingMsg("Extracting your intent…");
    try {
      const extracted = await apiFetch(`${API_BASE}/extract-intent`, { goal });
      setLoadingMsg("Discovering learning topics…");
      const topicsData = await apiFetch(`${API_BASE}/extract-topics`, {
        goal:     extracted.goal,
        domain:   extracted.domain,
        duration: extracted.duration,
      });
      const extractedTopics = topicsData.topics ?? [];
      updateSession(sid, {
        goalText:       goal,
        intent:         extracted,
        topics:         extractedTopics,
        selectedTopics: extractedTopics,
        stage:          1,
      });
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
      setLoadingMsg("");
    }
  }, [goalText, sid, updateSession]);

  // ── Stage 1→2: Build Plan ──────────────────────────────────────
  const buildPlan = useCallback(async () => {
    const { intent, selectedTopics } = activeSession;
    if (!intent) return;
    setError(null);
    setLoading(true);
    setLoadingMsg("Building your personalized plan…");
    try {
      const nextTasks = await apiFetch(`${API_BASE}/generate-workflow`, {
        goal:     intent.goal,
        duration: intent.duration,
        topics:   selectedTopics,
      });
      updateSession(sid, {
        tasks:         Array.isArray(nextTasks) ? nextTasks : [],
        completedDays: [],
        adaptDone:     false,
        explainDone:   false,
        stage:         2,
      });
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
      setLoadingMsg("");
    }
  }, [activeSession, sid, updateSession]);

  // ── Track: Toggle phase complete ───────────────────────────────
  const togglePhaseComplete = useCallback((phase) => {
    const days = Array.from(
      { length: phase.end_day - phase.start_day + 1 },
      (_, i) => phase.start_day + i
    );
    const current = new Set(activeSession.completedDays);
    const allDone = days.every(d => current.has(d));
    if (allDone) days.forEach(d => current.delete(d));
    else         days.forEach(d => current.add(d));
    updateSession(sid, { completedDays: [...current] });
  }, [activeSession, sid, updateSession]);

  // ── Adapt: Rebalance with carry-forward ───────────────────────
  const adaptPlan = useCallback(async () => {
    const { tasks, missedDay, completedDays: cDays } = activeSession;
    if (!tasks?.length) return;
    setError(null);
    setLoading(true);
    setLoadingMsg("Rebalancing your plan…");
    try {
      const updated = await apiFetch(`${API_BASE}/adapt-workflow`, {
        current_plan:   tasks,
        missed_day:     missedDay,
        completed_days: cDays,
      });
      updateSession(sid, {
        tasks:     Array.isArray(updated) ? updated : [],
        adaptDone: true,
      });
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
      setLoadingMsg("");
    }
  }, [activeSession, sid, updateSession]);

  // ── Explain: Fetch phase explanation ──────────────────────────
  const fetchExplanation = useCallback(async (phase) => {
    const { intent } = activeSession;
    if (!intent) return;
    setExplainTarget(phase);
    setExplanation(null);
    setExplanationLoading(true);
    updateSession(sid, { explainDone: true });
    try {
      const data = await apiFetch(`${API_BASE}/explain-phase`, {
        goal:              intent.goal,
        phase_description: phase.description,
        start_day:         phase.start_day,
        end_day:           phase.end_day,
        domain:            intent.domain,
      });
      setExplanation(data.explanation);
    } catch (e) {
      setExplanation(`Could not load explanation: ${e.message}`);
    } finally {
      setExplanationLoading(false);
    }
  }, [activeSession, sid, updateSession]);

  const closeExplain = useCallback(() => {
    setExplainTarget(null);
    setExplanation(null);
  }, []);

  // ── Render ─────────────────────────────────────────────────────
  return (
    <div className="app-root">
      <div className="bg-glow" />

      {/* Sessions Sidebar */}
      <Sidebar
        sessions={sessions}
        activeSessionId={sid}
        onSwitch={switchSession}
        onCreate={createNewSession}
        onDelete={deleteSession}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      {/* Main content */}
      <div className="app-container">

        {/* Header */}
        <header className="app-header">
          <div className="header-title-row">
            <div className="header-brand">
              <button
                className="sidebar-toggle"
                onClick={() => setSidebarOpen(o => !o)}
                aria-label="Open sessions sidebar"
                title="Switch sessions"
              >
                ☰
              </button>
              <span className="brand-icon">⚡</span>
              <h1 className="brand-name">
                IntentFlow <span className="brand-ai">AI</span>
              </h1>
            </div>
            <button className="btn-ghost" onClick={createNewSession}>
              + New Goal
            </button>
          </div>
          <p className="header-subtitle">
            Turn any natural-language goal into a structured, trackable, AI-powered action plan.
          </p>
        </header>

        {/* Stage Indicator */}
        <StageIndicator activeIdx={stageActiveIdx} />

        {/* Error Banner */}
        {error && (
          <div className="error-banner" role="alert">
            <span className="error-icon">⚠</span> {error}
          </div>
        )}

        {/* Loading Banner */}
        {loading && (
          <div className="loading-banner">
            <span className="spinner" />
            <span>{loadingMsg || "Processing…"}</span>
          </div>
        )}

        {/* Stage 0: Goal Input */}
        {stage === 0 && !loading && (
          <InputBox
            value={goalText}
            onChange={setGoalText}
            onGenerate={analyzeGoal}
            disabled={loading}
          />
        )}

        {/* Stage 1: Topics Review */}
        {stage === 1 && !loading && (
          <>
            <div className="intent-summary-card card">
              <div className="intent-summary-goal">
                <span className="intent-icon">🎯</span>
                <span>{activeSession.intent?.goal}</span>
              </div>
              <div className="intent-meta">
                <span className="meta-chip">
                  {activeSession.intent?.duration} days
                  {_isDefaultDuration(activeSession.goalText, activeSession.intent?.duration) && (
                    <span className="meta-chip-hint" title="No timeframe detected — using default"> (default)</span>
                  )}
                </span>
                <span className="meta-chip">{activeSession.intent?.domain}</span>
              </div>
            </div>

            {/*
              key={sid} forces TopicsPanel to fully remount on session switch,
              so its local allTopics/customSet state reinitialises from props.
            */}
            <TopicsPanel
              key={sid}
              topics={activeSession.topics}
              selected={activeSession.selectedTopics}
              onSelectionChange={(sel) => updateSession(sid, { selectedTopics: sel })}
              onTopicsChange={(all) => updateSession(sid, { topics: all })}
              onBuildPlan={buildPlan}
              loading={loading}
            />
          </>
        )}

        {/* Stage 2+: Plan / Track / Adapt / Explain */}
        {stage >= 2 && !loading && (
          <>
            <div className="intent-summary-card card">
              <div className="intent-summary-goal">
                <span className="intent-icon">🎯</span>
                <span>{activeSession.intent?.goal}</span>
              </div>
              <div className="intent-meta">
                <span className="meta-chip">
                  {activeSession.intent?.duration} days
                  {_isDefaultDuration(activeSession.goalText, activeSession.intent?.duration) && (
                    <span className="meta-chip-hint" title="No timeframe detected — using default"> (default)</span>
                  )}
                </span>
                <span className="meta-chip">{activeSession.intent?.domain}</span>
                <span className="meta-chip cyan">
                  {activeSession.selectedTopics?.length} topics
                </span>
              </div>
            </div>

            <WorkflowDisplay
              tasks={activeSession.tasks}
              completedDays={completedDays}
              onToggleComplete={togglePhaseComplete}
              onExplain={fetchExplanation}
              totalDays={totalDays}
              missedDay={activeSession.missedDay}
              onMissedDayChange={(v) => updateSession(sid, { missedDay: v })}
              onAdapt={adaptPlan}
              loading={loading}
            />
          </>
        )}
      </div>

      {/* Explain Drawer */}
      <ExplainDrawer
        phase={explainTarget}
        explanation={explanation}
        loading={explanationLoading}
        onClose={closeExplain}
      />
    </div>
  );
}
