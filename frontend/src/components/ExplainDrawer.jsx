/**
 * Slide-in right drawer that displays a rich AI explanation for a selected phase.
 * Parses **bold headers** and - bullet lines from the LLM response.
 */

function renderExplanation(text) {
  if (!text) return null;
  const lines = text.split("\n");
  const elements = [];
  let currentBullets = [];

  const flushBullets = () => {
    if (currentBullets.length === 0) return;
    elements.push(
      <ul key={`b-${elements.length}`} className="explain-bullets-list">
        {currentBullets.map((b, i) => (
          <li key={i}>
            <span className="explain-bullet-marker">▸</span>
            {b}
          </li>
        ))}
      </ul>
    );
    currentBullets = [];
  };

  lines.forEach((line, i) => {
    const t = line.trim();
    if (!t) {
      // blank line — flush bullets
      flushBullets();
      return;
    }

    // Full-line bold header: **Title** or **Title**
    const headerMatch = t.match(/^\*\*(.+?)\*\*\s*$/);
    if (headerMatch) {
      flushBullets();
      elements.push(
        <div key={i} className="explain-section-header">
          {headerMatch[1]}
        </div>
      );
      return;
    }

    // Bullet point starting with - or •
    if (t.startsWith("- ") || t.startsWith("• ")) {
      const content = t.replace(/^[-•]\s*/, "");
      currentBullets.push(content);
      return;
    }

    // Regular paragraph — may contain inline **bold** spans
    flushBullets();
    const parts = t.split(/\*\*(.+?)\*\*/);
    elements.push(
      <p key={i} className="explain-paragraph">
        {parts.map((part, pi) =>
          pi % 2 === 1 ? <strong key={pi} style={{ color: "var(--text)", fontWeight: 600 }}>{part}</strong> : part
        )}
      </p>
    );
  });

  flushBullets();
  return elements;
}

export default function ExplainDrawer({ phase, explanation, loading, onClose }) {
  const isOpen = !!phase;

  // Close on Escape
  const handleKeyDown = (e) => {
    if (e.key === "Escape") onClose();
  };

  return (
    <>
      {/* Backdrop */}
      <div
        className={`explain-overlay ${isOpen ? "open" : ""}`}
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Drawer */}
      <div
        className={`explain-drawer ${isOpen ? "open" : ""}`}
        role="dialog"
        aria-modal="true"
        aria-label="Phase Explanation"
        onKeyDown={handleKeyDown}
      >
        {/* Header */}
        <div className="drawer-top">
          <div className="drawer-title-group">
            <div className="drawer-title">💡 Phase Explanation</div>
            {phase && (
              <div className="drawer-badge">
                Day {phase.start_day}
                {phase.start_day !== phase.end_day ? `–${phase.end_day}` : ""}
              </div>
            )}
          </div>
          <button
            className="drawer-close"
            onClick={onClose}
            aria-label="Close explanation drawer"
          >
            ✕
          </button>
        </div>

        {/* Body */}
        <div className="drawer-body">
          {loading ? (
            <div className="explain-loading">
              <div className="spinner" />
              <span>Generating explanation…</span>
            </div>
          ) : explanation ? (
            <div className="explain-content">{renderExplanation(explanation)}</div>
          ) : (
            <div className="explain-loading">
              <span style={{ color: "var(--text-subtle)" }}>No explanation available.</span>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
