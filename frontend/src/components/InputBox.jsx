/**
 * Goal text field + trigger to extract intent and build the workflow.
 */
export default function InputBox({
  value,
  onChange,
  onGenerate,
  disabled,
}) {
  return (
    <section
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "0.75rem",
      }}
    >
      <label htmlFor="goal-input" style={{ fontWeight: 600, fontSize: "0.9rem" }}>
        Your goal
      </label>
      <textarea
        id="goal-input"
        rows={4}
        placeholder='e.g. Prepare for placements in 30 days'
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        style={{
          width: "100%",
          padding: "0.75rem",
          borderRadius: "8px",
          border: "1px solid #2d3a4d",
          background: "#1a2332",
          color: "#e7ecf3",
          fontSize: "1rem",
          resize: "vertical",
        }}
      />
      <button
        type="button"
        onClick={onGenerate}
        disabled={disabled || !value.trim()}
        style={{
          alignSelf: "flex-start",
          padding: "0.6rem 1.25rem",
          fontWeight: 600,
          border: "none",
          borderRadius: "8px",
          background: disabled || !value.trim() ? "#3d4f66" : "#38bdf8",
          color: "#0f1419",
          cursor: disabled || !value.trim() ? "not-allowed" : "pointer",
        }}
      >
        Generate plan
      </button>
    </section>
  );
}
