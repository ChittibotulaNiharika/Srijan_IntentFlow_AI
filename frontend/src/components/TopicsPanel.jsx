/**
 * TopicsPanel — displays AI-extracted learning topics as interactive chips.
 * Users can:
 *  - Click chips to toggle selection (included/excluded from plan)
 *  - Add custom topics via text input
 *  - Remove custom topics with the × button
 *  - Click "Build My Plan" when ready
 */
import { useState } from "react";

export default function TopicsPanel({
  topics,
  selected,
  onSelectionChange,
  onTopicsChange,   // optional: called with full list whenever topics change
  onBuildPlan,
  loading,
}) {
  const [allTopics, setAllTopics] = useState(topics);
  const [customSet, setCustomSet] = useState(new Set());
  const [customInput, setCustomInput] = useState("");

  const toggleTopic = (topic) => {
    if (selected.includes(topic)) {
      onSelectionChange(selected.filter((t) => t !== topic));
    } else {
      onSelectionChange([...selected, topic]);
    }
  };

  const addCustomTopic = () => {
    const trimmed = customInput.trim();
    if (!trimmed) return;
    // Avoid duplicates (case-insensitive check)
    const exists = allTopics.some((t) => t.toLowerCase() === trimmed.toLowerCase());
    if (exists) {
      setCustomInput("");
      return;
    }
    const next = [...allTopics, trimmed];
    setAllTopics(next);
    setCustomSet((prev) => new Set([...prev, trimmed]));
    onSelectionChange([...selected, trimmed]);
    onTopicsChange?.(next);   // persist to session
    setCustomInput("");
  };

  const removeCustomTopic = (topic) => {
    const next = allTopics.filter((t) => t !== topic);
    setAllTopics(next);
    setCustomSet((prev) => {
      const s = new Set(prev);
      s.delete(topic);
      return s;
    });
    onSelectionChange(selected.filter((t) => t !== topic));
    onTopicsChange?.(next);   // persist to session
  };

  const handleInputKeyDown = (e) => {
    if (e.key === "Enter") addCustomTopic();
  };

  const selectAll = () => onSelectionChange([...allTopics]);
  const clearAll  = () => onSelectionChange([]);

  return (
    <div className="card topics-panel">
      {/* Header */}
      <div className="topics-header">
        <div>
          <div className="topics-title">📚 Learning Topics</div>
          <div className="topics-subtitle">
            Deselect what you already know · Add custom topics · Plan adapts to your selection
          </div>
        </div>
        <span className="topics-count">
          {selected.length} / {allTopics.length} selected
        </span>
      </div>

      {/* Quick select/clear */}
      <div style={{ display: "flex", gap: "0.5rem" }}>
        <button
          className="btn-ghost"
          onClick={selectAll}
          disabled={selected.length === allTopics.length}
          style={{ fontSize: "0.72rem" }}
        >
          Select all
        </button>
        <button
          className="btn-ghost"
          onClick={clearAll}
          disabled={selected.length === 0}
          style={{ fontSize: "0.72rem" }}
        >
          Clear all
        </button>
      </div>

      {/* Chip grid */}
      <div className="topics-chips">
        {allTopics.map((topic) => {
          const isSelected = selected.includes(topic);
          const isCustom = customSet.has(topic);
          return (
            <span
              key={topic}
              className={`topic-chip ${isSelected ? "selected" : ""}`}
              onClick={() => toggleTopic(topic)}
              title={isSelected ? "Click to deselect" : "Click to select"}
            >
              {isSelected && <span className="chip-check">✓</span>}
              {topic}
              {isCustom && (
                <span
                  className="chip-remove"
                  title="Remove this topic"
                  onClick={(e) => {
                    e.stopPropagation();
                    removeCustomTopic(topic);
                  }}
                >
                  ×
                </span>
              )}
            </span>
          );
        })}
      </div>

      {/* Add custom topic */}
      <div className="add-topic-row">
        <input
          id="custom-topic-input"
          type="text"
          className="add-topic-input"
          placeholder='Add a custom topic, e.g. "Async/Await" or "SQL Window Functions"'
          value={customInput}
          onChange={(e) => setCustomInput(e.target.value)}
          onKeyDown={handleInputKeyDown}
          maxLength={60}
        />
        <button
          className="btn-add-topic"
          onClick={addCustomTopic}
          disabled={!customInput.trim()}
        >
          + Add Topic
        </button>
      </div>

      {/* Footer with CTA */}
      <div className="topics-footer">
        <span className="topics-selected-count">
          <strong>{selected.length}</strong> of {allTopics.length} topics will be used in your plan
        </span>
        <button
          id="build-plan-btn"
          className="btn-primary"
          onClick={onBuildPlan}
          disabled={loading || selected.length === 0}
        >
          {loading ? (
            <>
              <span className="spinner" /> Building…
            </>
          ) : (
            "Build My Plan →"
          )}
        </button>
      </div>
    </div>
  );
}
