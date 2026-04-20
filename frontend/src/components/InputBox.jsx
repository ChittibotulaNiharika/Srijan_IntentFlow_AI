/**
 * Goal input with example prompts and keyboard shortcut (Ctrl+Enter).
 * Fix C2: Shake animation + tooltip when user tries to submit empty textarea.
 */
import { useState } from "react";

const EXAMPLES = [
  "Learn Python in 30 days",
  "Prepare for placements in 2 months",
  "Build a React portfolio in 3 weeks",
  "Master data science in 60 days",
];

export default function InputBox({ value, onChange, onGenerate, disabled }) {
  const [shaking, setShaking] = useState(false);

  const handleGenerate = () => {
    if (!value.trim()) {
      // Shake the button to signal "please fill in the goal first"
      setShaking(true);
      setTimeout(() => setShaking(false), 600);
      return;
    }
    onGenerate();
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      handleGenerate();
    }
  };

  return (
    <div className="card input-card">
      <div>
        <label htmlFor="goal-input" className="input-label">
          What do you want to achieve?
        </label>
        <textarea
          id="goal-input"
          className="goal-textarea"
          rows={4}
          placeholder="e.g. Learn Python in 30 days · Prepare for placements in 2 months..."
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
        />
      </div>

      <div>
        <p className="input-hint" style={{ marginBottom: "0.45rem" }}>
          Try an example:
        </p>
        <div className="example-pills">
          {EXAMPLES.map((ex) => (
            <span
              key={ex}
              className="example-pill"
              onClick={() => !disabled && onChange(ex)}
            >
              {ex}
            </span>
          ))}
        </div>
      </div>

      <div className="input-footer">
        <p className="input-hint">
          <strong>Tip:</strong> Include a timeframe for the best plan.{" "}
          <span style={{ color: "var(--text-subtle)" }}>Ctrl+Enter to submit.</span>
        </p>
        <button
          id="analyze-goal-btn"
          className={`btn-primary${shaking ? " btn-shake" : ""}`}
          type="button"
          onClick={handleGenerate}
          disabled={disabled}
          title={!value.trim() ? "Enter a goal to continue" : undefined}
        >
          {disabled ? (
            <>
              <span className="spinner" /> Analyzing…
            </>
          ) : (
            "Analyze Goal →"
          )}
        </button>
      </div>
    </div>
  );
}
