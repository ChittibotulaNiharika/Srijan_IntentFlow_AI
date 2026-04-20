/**
 * WorkflowDisplay — Timeline of phases with:
 *  - Progress bar showing X / total days completed
 *  - Per-phase "Mark Complete" toggle (all days in range)
 *  - Per-phase "Explain This" button → triggers ExplainDrawer
 *  - Adapt section (missed-day input + rebalance button)
 */

/** Parse raw description string into clean bullet list items, stripping markdown. */
function parseBullets(description) {
  return description
    .split("\n")
    .filter((l) => l.trim())
    .map((l) =>
      l
        .replace(/^[-•▸✓]\s*/, "")   // strip leading bullet chars
        .replace(/\*\*/g, "")         // strip ** bold markers
        .trim()
    )
    .filter(Boolean);
}

export default function WorkflowDisplay({
  tasks,
  completedDays,
  onToggleComplete,
  onExplain,
  totalDays,
  missedDay,
  onMissedDayChange,
  onAdapt,
  loading,
}) {
  if (!tasks.length) {
    return (
      <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>
        Generate a plan to see your schedule here.
      </p>
    );
  }

  const completedCount = [...completedDays].filter(
    (d) => d >= 1 && d <= totalDays
  ).length;
  const progressPct =
    totalDays > 0 ? Math.round((completedCount / totalDays) * 100) : 0;

  return (
    <div className="workflow-section">
      {/* Progress Bar */}
      <div className="progress-bar-wrap">
        <div className="progress-meta">
          <span>Overall Progress</span>
          <span>
            <strong>{completedCount}</strong> / {totalDays} days complete (
            {progressPct}%)
          </span>
        </div>
        <div className="progress-track">
          <div
            className="progress-fill"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </div>

      {/* Section header */}
      <div className="workflow-header">
        <h2 className="workflow-title">📋 Your Plan</h2>
        {completedCount > 0 && (
          <span
            style={{
              fontSize: "0.75rem",
              color: "var(--accent-green)",
              fontWeight: 600,
            }}
          >
            {progressPct}% done 🎉
          </span>
        )}
      </div>

      {/* Phase Cards */}
      <ol className="phase-list">
        {tasks.map((t, i) => {
          const phaseDays = Array.from(
            { length: t.end_day - t.start_day + 1 },
            (_, k) => t.start_day + k
          );
          const isComplete = phaseDays.every((d) => completedDays.has(d));
          const bullets = parseBullets(t.description);

          return (
            <li
              key={`${t.start_day}-${t.end_day}-${i}`}
              className={`phase-card ${isComplete ? "completed" : ""}`}
            >
              {/* Card Header */}
              <div className="phase-header">
                <div
                  className={`phase-day-range ${isComplete ? "done-range" : ""}`}
                >
                  {isComplete ? "✓" : "◈"} Day {t.start_day}
                  {t.start_day !== t.end_day ? `–${t.end_day}` : ""}
                </div>

                <div className="phase-actions">
                  <button
                    className="btn-explain"
                    onClick={() => onExplain(t)}
                    disabled={loading}
                    title="Get AI explanation for this phase"
                  >
                    💡 Explain
                  </button>
                  <button
                    className={`btn-complete ${isComplete ? "done" : ""}`}
                    onClick={() => onToggleComplete(t)}
                    disabled={loading}
                    title={
                      isComplete
                        ? "Click to mark as incomplete"
                        : "Click to mark as complete"
                    }
                  >
                    {isComplete ? "✓ Done" : "○ Mark Complete"}
                  </button>
                </div>
              </div>

              {/* Bullet List */}
              <ul className="phase-bullets">
                {bullets.map((b, bi) => (
                  <li key={bi}>
                    <span className="bullet-arrow">▸</span>
                    {b}
                  </li>
                ))}
              </ul>
            </li>
          );
        })}
      </ol>

      {/* Adapt / Rebalance Panel */}
      <div className="card adapt-panel">
        <span className="adapt-label">⚡ Missed a day or falling behind?</span>
        <div className="adapt-controls">
          <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
            Missed Day
          </span>
          <input
            id="missed-day-input"
            type="number"
            className="adapt-day-input"
            min={1}
            max={totalDays}
            value={missedDay}
            onChange={(e) =>
              onMissedDayChange(Math.max(1, parseInt(e.target.value, 10) || 1))
            }
            disabled={loading}
          />
          <button
            id="rebalance-btn"
            className="btn-warn"
            onClick={onAdapt}
            disabled={loading}
          >
            🔄 Rebalance Plan
          </button>
          {completedDays.size > 0 && (
            <span className="adapt-note">
              {completedDays.size} days marked done — carry-forward active
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
