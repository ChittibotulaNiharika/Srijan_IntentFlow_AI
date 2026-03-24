/**
 * Timeline-style list of phases + missed-day controls.
 */
export default function WorkflowDisplay({
  tasks,
  missedDay,
  onMissedDayChange,
  onMissedTask,
  loading,
}) {
  if (!tasks.length) {
    return (
      <p style={{ margin: 0, color: "#9aa5b1", fontSize: "0.9rem" }}>
        Generate a plan to see your schedule here.
      </p>
    );
  }

  const maxDay = Math.max(
    ...tasks.map((t) => Number(t.end_day) || 0),
    1
  );

  return (
    <section style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      <h2 style={{ margin: 0, fontSize: "1.15rem" }}>Your workflow</h2>
      <ol
        style={{
          margin: 0,
          padding: 0,
          listStyle: "none",
          display: "flex",
          flexDirection: "column",
          gap: "0.65rem",
        }}
      >
        {tasks.map((t, i) => (
          <li
            key={`${t.start_day}-${t.end_day}-${i}`}
            style={{
              padding: "0.85rem 1rem",
              background: "#1a2332",
              borderLeft: "4px solid #38bdf8",
              borderRadius: "6px",
            }}
          >
            <div
              style={{
                fontWeight: 700,
                color: "#7dd3fc",
                marginBottom: "0.35rem",
                fontSize: "0.85rem",
              }}
            >
              Day {t.start_day}–{t.end_day}
            </div>
            <div style={{ fontSize: "0.95rem", lineHeight: 1.45 }}>
              {t.description}
            </div>
          </li>
        ))}
      </ol>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: "0.75rem",
          paddingTop: "0.5rem",
        }}
      >
        <label
          htmlFor="missed-day"
          style={{ fontSize: "0.9rem", color: "#9aa5b1" }}
        >
          Missed day
        </label>
        <input
          id="missed-day"
          type="number"
          min={1}
          max={maxDay}
          value={missedDay}
          onChange={(e) =>
            onMissedDayChange(Math.max(1, parseInt(e.target.value, 10) || 1))
          }
          disabled={loading}
          style={{
            width: "4.5rem",
            padding: "0.4rem",
            borderRadius: "6px",
            border: "1px solid #2d3a4d",
            background: "#0f1419",
            color: "#e7ecf3",
          }}
        />
        <button
          type="button"
          onClick={onMissedTask}
          disabled={loading}
          style={{
            padding: "0.5rem 1rem",
            fontWeight: 600,
            border: "1px solid #f59e0b",
            borderRadius: "8px",
            background: "transparent",
            color: "#fbbf24",
            cursor: loading ? "not-allowed" : "pointer",
          }}
        >
          Missed task — rebalance
        </button>
      </div>
    </section>
  );
}
