import { useCallback, useState } from "react";
import InputBox from "./components/InputBox.js";
import WorkflowDisplay from "./components/WorkflowDisplay.js";

const API_BASE =
  import.meta.env.VITE_API_URL || "http://localhost:8000";

/**
 * Orchestrates goal → extract intent → generate workflow → optional adaptation.
 */
export default function App() {
  const [goalText, setGoalText] = useState("");
  const [intent, setIntent] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [missedDay, setMissedDay] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const generatePlan = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const extractRes = await fetch(`${API_BASE}/extract-intent`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ goal: goalText }),
      });
      if (!extractRes.ok) {
        const err = await extractRes.json().catch(() => ({}));
        throw new Error(formatApiError(err));
      }
      const extracted = await extractRes.json();
      setIntent(extracted);

      const genRes = await fetch(`${API_BASE}/generate-workflow`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          goal: extracted.goal,
          duration: extracted.duration,
        }),
      });
      if (!genRes.ok) {
        const err = await genRes.json().catch(() => ({}));
        throw new Error(formatApiError(err));
      }
      const nextTasks = await genRes.json();
      setTasks(Array.isArray(nextTasks) ? nextTasks : []);
    } catch (e) {
      setError(e.message || String(e));
    } finally {
      setLoading(false);
    }
  }, [goalText]);

  const adaptPlan = useCallback(async () => {
    if (!tasks.length) return;
    setError(null);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/adapt-workflow`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          current_plan: tasks,
          missed_day: missedDay,
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(formatApiError(err));
      }
      const updated = await res.json();
      setTasks(Array.isArray(updated) ? updated : []);
    } catch (e) {
      setError(e.message || String(e));
    } finally {
      setLoading(false);
    }
  }, [tasks, missedDay]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <header>
        <h1 style={{ margin: "0 0 0.25rem", fontSize: "1.75rem" }}>
          IntentFlow AI
        </h1>
        <p style={{ margin: 0, color: "#9aa5b1", fontSize: "0.95rem" }}>
          Turn a natural-language goal into a phased plan; rebalance when you
          miss a day.
        </p>
      </header>

      <InputBox
        value={goalText}
        onChange={setGoalText}
        onGenerate={generatePlan}
        disabled={loading}
      />

      {intent && (
        <section
          style={{
            padding: "0.75rem 1rem",
            background: "#1a2332",
            borderRadius: "8px",
            fontSize: "0.9rem",
          }}
        >
          <strong style={{ color: "#7dd3fc" }}>Extracted intent</strong>
          <ul style={{ margin: "0.5rem 0 0", paddingLeft: "1.25rem" }}>
            <li>
              <strong>Goal:</strong> {intent.goal}
            </li>
            <li>
              <strong>Duration:</strong> {intent.duration} days
            </li>
            <li>
              <strong>Domain:</strong> {intent.domain}
            </li>
          </ul>
        </section>
      )}

      {error && (
        <div
          role="alert"
          style={{
            padding: "0.75rem 1rem",
            background: "#3f1d1d",
            color: "#fecaca",
            borderRadius: "8px",
            fontSize: "0.9rem",
          }}
        >
          {error}
        </div>
      )}

      <WorkflowDisplay
        tasks={tasks}
        missedDay={missedDay}
        onMissedDayChange={setMissedDay}
        onMissedTask={adaptPlan}
        loading={loading}
      />

      {loading && (
        <p style={{ margin: 0, color: "#9aa5b1", fontSize: "0.85rem" }}>
          Working…
        </p>
      )}
    </div>
  );
}

function formatApiError(err) {
  if (typeof err.detail === "string") return err.detail;
  if (Array.isArray(err.detail)) {
    return err.detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
  }
  return err.detail ? JSON.stringify(err.detail) : "Request failed";
}
