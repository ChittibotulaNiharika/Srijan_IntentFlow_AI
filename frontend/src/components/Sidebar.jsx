/**
 * Sidebar — Slide-in session browser (fixed overlay, same pattern as ExplainDrawer).
 *
 * Shows all sessions listed by goal name.
 * Active session is highlighted.
 * Clicking switches to that session.
 * × button deletes a session (inactive only).
 * "+ New Goal" creates a fresh session.
 */

const STAGE_BADGE = ["Goal", "Topics", "Plan", "Plan", "Plan", "Plan"];

function getSessionLabel(session) {
  return session.intent?.goal || session.goalText || "New Goal";
}

function getStageLabel(session) {
  return STAGE_BADGE[session.stage] ?? "Goal";
}

export default function Sidebar({
  sessions,
  activeSessionId,
  onSwitch,
  onCreate,
  onDelete,
  isOpen,
  onClose,
}) {
  return (
    <>
      {/* Backdrop overlay */}
      <div
        className={`sidebar-overlay ${isOpen ? "open" : ""}`}
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Sidebar panel */}
      <aside className={`sidebar ${isOpen ? "open" : ""}`} aria-label="Sessions">

        {/* Header */}
        <div className="sidebar-head">
          <span className="sidebar-title">📁 Sessions</span>
          <button className="btn-ghost sidebar-close-btn" onClick={onClose} aria-label="Close sidebar">
            ✕
          </button>
        </div>

        {/* New Goal CTA */}
        <div className="sidebar-cta">
          <button id="new-session-btn" className="btn-new-session" onClick={onCreate}>
            + New Goal
          </button>
        </div>

        {/* Session list */}
        <div className="sidebar-sessions">
          {sessions.map((session) => {
            const isActive = session.id === activeSessionId;
            const label = getSessionLabel(session);
            const stageLabel = getStageLabel(session);
            const doneCount = session.completedDays?.length ?? 0;

            return (
              <div
                key={session.id}
                className={`session-item ${isActive ? "active" : ""}`}
                onClick={() => onSwitch(session.id)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => e.key === "Enter" && onSwitch(session.id)}
                aria-current={isActive ? "true" : undefined}
              >
                {/* Goal name */}
                <div className="session-name">{label}</div>

                {/* Meta row */}
                <div className="session-meta">
                  <span className="session-stage-badge">{stageLabel}</span>
                  {doneCount > 0 && (
                    <span className="session-done-badge">✓ {doneCount}d</span>
                  )}
                  {session.intent?.duration && (
                    <span className="session-dur-badge">
                      {session.intent.duration}d
                    </span>
                  )}
                </div>

                {/* Delete button (hidden on active session to prevent accidental delete) */}
                {!isActive && (
                  <button
                    className="session-delete-btn"
                    title="Delete this session"
                    onClick={(e) => {
                      e.stopPropagation();
                      onDelete(session.id);
                    }}
                    aria-label={`Delete session: ${label}`}
                  >
                    ×
                  </button>
                )}
              </div>
            );
          })}
        </div>

        {/* Footer hint */}
        <div className="sidebar-footer">
          <span>{sessions.length} session{sessions.length !== 1 ? "s" : ""}</span>
        </div>
      </aside>
    </>
  );
}
