"""
Hugging Face Inference API for intent extraction, topic extraction,
workflow generation, adaptation, and phase explanation.
Uses HUGGING_FACE_HUB_TOKEN or HF_TOKEN (free tier: https://huggingface.co/settings/tokens).
Optional: HF_MODEL (default instruct model), HF_INFERENCE_PROVIDER (default hf-inference).
"""
import json
import os
import re
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from huggingface_hub import InferenceClient

_env_backend = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_backend, override=True)
load_dotenv(override=False)

# Small instruct model; override if your account has access to another model
DEFAULT_HF_MODEL = "Qwen/Qwen2.5-7B-Instruct"

_client: Optional[InferenceClient] = None
MODEL = os.getenv("HF_MODEL", DEFAULT_HF_MODEL).strip()
# "auto" lets the hub pick a working route for the model; override if needed.
PROVIDER = os.getenv("HF_INFERENCE_PROVIDER", "auto").strip() or "auto"

_DOMAIN_KEYWORDS: dict[str, list[str]] = {
    "software engineering": [
        "web", "frontend", "backend", "javascript", "react", "node",
        "full stack", "programming", "python",
    ],
    "data science": ["data", "machine learning", "ml", "pandas", "numpy", "statistics"],
    "cybersecurity": ["security", "cyber", "ctf", "vulnerability", "pentest", "penetration"],
    "placement preparation": ["placements", "placement", "campus", "interview", "on campus"],
}

# Fallback topics per domain when LLM cannot be reached
_DOMAIN_TOPICS: dict[str, list[str]] = {
    "software engineering": [
        "Variables & Data Types", "Control Flow & Loops", "Functions & Scope",
        "Object-Oriented Programming", "File I/O & Modules", "Error Handling",
        "Data Structures (Lists, Dicts, Sets)", "Algorithm Basics",
        "APIs & HTTP Requests", "Unit Testing",
    ],
    "data science": [
        "Python Basics & Jupyter", "NumPy Arrays", "Pandas DataFrames",
        "Data Cleaning & EDA", "Data Visualization (Matplotlib/Seaborn)",
        "Descriptive Statistics", "Machine Learning Fundamentals",
        "Scikit-learn Pipelines", "Feature Engineering", "Model Evaluation Metrics",
    ],
    "cybersecurity": [
        "Networking Fundamentals (TCP/IP)", "Linux CLI Basics", "Cryptography Concepts",
        "Web Security (XSS, SQLi)", "Vulnerability Scanning (Nmap, Nessus)",
        "Exploitation Basics (Metasploit)", "Password Cracking Techniques",
        "CTF Challenges", "Network Forensics", "Ethical Hacking Methodology",
    ],
    "placement preparation": [
        "Arrays & Strings", "Linked Lists", "Stacks & Queues",
        "Trees & Binary Search Trees", "Graphs (BFS/DFS)", "Dynamic Programming",
        "Recursion & Backtracking", "System Design Fundamentals",
        "DBMS & SQL", "OS Concepts & Memory Management",
    ],
    "general": [
        "Core Concepts & Theory", "Practical Exercises", "Case Studies",
        "Project Application", "Review & Consolidation",
    ],
}


def _hf_token() -> str:
    tok = (
        os.getenv("HUGGING_FACE_HUB_TOKEN")
        or os.getenv("HF_TOKEN")
        or ""
    ).strip()
    if not tok:
        raise RuntimeError(
            "Set HUGGING_FACE_HUB_TOKEN or HF_TOKEN in backend/.env "
            "(create a free token at https://huggingface.co/settings/tokens)."
        )
    return tok


def get_client() -> InferenceClient:
    global _client
    if _client is None:
        _client = InferenceClient(
            token=_hf_token(),
            provider=PROVIDER,
        )
    return _client


def _chat_complete(
    system: str,
    user: str,
    *,
    temperature: float,
    max_tokens: int,
) -> str:
    client = get_client()
    out = client.chat_completion(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return _message_content(out)


def _message_content(out: Any) -> str:
    if out is None:
        return ""
    if isinstance(out, dict):
        choices = out.get("choices") or []
        if choices and isinstance(choices[0], dict):
            msg = choices[0].get("message") or {}
            c = msg.get("content")
            if isinstance(c, str):
                return c
            if isinstance(c, list):
                parts: list[str] = []
                for p in c:
                    if isinstance(p, dict) and p.get("type") == "text":
                        parts.append(str(p.get("text", "")))
                return "".join(parts)
    choices = getattr(out, "choices", None)
    if choices:
        first = choices[0]
        msg = getattr(first, "message", None) or (
            first.get("message") if isinstance(first, dict) else None
        )
        if msg is not None:
            c = getattr(msg, "content", None)
            if c is None and isinstance(msg, dict):
                c = msg.get("content")
            if isinstance(c, str):
                return c
    return str(out)


# Multipliers for converting time units to days.
_UNIT_TO_DAYS: dict[str, int] = {
    "day": 1, "days": 1,
    "week": 7, "weeks": 7,
    "month": 30, "months": 30,
    "year": 365, "years": 365,
}

_DURATION_RE = re.compile(
    r"(\d{1,4})\s*(" + "|".join(_UNIT_TO_DAYS.keys()) + r")\b",
    re.IGNORECASE,
)


def _extract_duration_from_text(text: str) -> int:
    """Best-effort duration extraction supporting days, weeks, months, and years."""
    t = text.lower()
    m = _DURATION_RE.search(t)
    if m:
        try:
            value = int(m.group(1))
            unit = m.group(2).lower()
            d = value * _UNIT_TO_DAYS.get(unit, 1)
            if 1 <= d <= 3650:
                return d
        except (TypeError, ValueError):
            pass
    return 30


def _extract_domain_from_text(text: str) -> str:
    t = text.lower()
    for domain, keywords in _DOMAIN_KEYWORDS.items():
        if any(k in t for k in keywords):
            return domain
    return "general"


def _extract_goal_hint(user_input: str) -> str:
    cleaned = " ".join(user_input.strip().split())
    return cleaned[:200] if cleaned else "Complete your goal"


def _generate_fallback_phases(goal: str, duration: int, domain: str) -> list[dict[str, Any]]:
    """Deterministic 4-phase plan. Used when HF inference fails or token is missing."""
    d = max(1, int(duration))

    p1_end = max(1, int(round(d * 0.30)))
    p2_end = max(p1_end + 1, int(round(d * 0.60)))
    p3_end = max(p2_end + 1, int(round(d * 0.85)))
    p4_end = d

    if p2_end > d:
        p2_end = d
    if p3_end > d:
        p3_end = d
    if p4_end < p3_end:
        p4_end = p3_end

    if domain == "software engineering":
        phase_labels = [
            "Set up tooling, review core concepts, and map the target syllabus",
            "Solve targeted practice sets and build feature-level mini exercises",
            "Implement a larger project module and run topic-wise evaluations",
            "Consolidate weak topics, revise mistakes, and run final timed practice",
        ]
    elif domain == "placement preparation":
        phase_labels = [
            "Core preparation and syllabus coverage",
            "Practice questions + interview readiness",
            "Mock interviews/tests + review weak areas",
            "Final revision and last-mile practice",
        ]
    else:
        phase_labels = [
            "Learn the foundations and key concepts",
            "Practice and apply what you learned",
            "Simulate exam/project conditions and revise",
            "Final review and consolidation",
        ]

    phases: list[dict[str, Any]] = []
    phases.append({"start_day": 1, "end_day": p1_end, "description": phase_labels[0] + f" (Goal: {goal})"})
    if p2_end > p1_end:
        phases.append({"start_day": p1_end + 1, "end_day": p2_end, "description": phase_labels[1]})
    if p3_end > p2_end:
        phases.append({"start_day": p2_end + 1, "end_day": p3_end, "description": phase_labels[2]})
    if p4_end > p3_end:
        phases.append({"start_day": p3_end + 1, "end_day": p4_end, "description": phase_labels[3]})

    if not phases:
        phases = [{"start_day": 1, "end_day": d, "description": phase_labels[3]}]
    if phases[-1]["end_day"] != d:
        phases[-1]["end_day"] = d
    return phases


def _parse_json_from_response(text: str) -> Any:
    text = text.strip()
    fence = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    lo, hi = text.find("{"), text.rfind("}")
    if lo != -1 and hi > lo:
        return json.loads(text[lo : hi + 1])
    lo, hi = text.find("["), text.rfind("]")
    if lo != -1 and hi > lo:
        return json.loads(text[lo : hi + 1])
    raise json.JSONDecodeError("Could not parse JSON from model output", text, 0)


def _normalize_bullets(block_text: str) -> list[str]:
    """Extract and normalize bullet lines. Returns only real content — no filler padding."""
    bullets: list[str] = []
    for line in block_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("-"):
            item = stripped.lstrip("-").strip()
            if item:
                bullets.append(item)
    if not bullets:
        parts = [p.strip() for p in re.split(r"[.;\n]", block_text) if p.strip()]
        bullets = parts[:5]
    # Cap at 5 bullets — do NOT pad with generic filler (Fix M3)
    if len(bullets) > 5:
        bullets = bullets[:5]
    return bullets


def _parse_structured_workflow(text: str, duration: int) -> list[dict[str, Any]]:
    """
    Parse strict multiline blocks:
      Day 1:
      - ...
    Also supports Day X-Y headings when the model groups long plans into phases.
    """
    pattern = re.compile(
        r"Day\s*(\d+)(?:\s*[-–—]\s*(\d+))?\s*:\s*(.*?)(?=^\s*Day\s*\d+(?:\s*[-–—]\s*\d+)?\s*:|\Z)",
        re.IGNORECASE | re.DOTALL | re.MULTILINE,
    )
    tasks: list[dict[str, Any]] = []
    for m in pattern.finditer(text):
        start = int(m.group(1))
        end = int(m.group(2)) if m.group(2) else start
        bullets = _normalize_bullets(m.group(3))
        description = "\n".join(f"- {b}" for b in bullets)
        tasks.append({
            "start_day": max(1, start),
            "end_day": max(max(1, start), end),
            "description": description,
        })
    if not tasks:
        return _fallback_phases_from_text(text, duration)
    return tasks


def _fallback_message_plan(duration: int, reason: str) -> list[dict[str, Any]]:
    """Minimal safe fallback when parsing/inference fails."""
    d = max(1, int(duration))
    return [{
        "start_day": 1,
        "end_day": d,
        "description": "\n".join([
            f"- {reason}",
            "- Re-run generation to fetch a richer topic-wise day plan",
            "- Continue with targeted subtopics from your syllabus",
        ]),
    }]


def _infer_goal_from_plan(current_plan: list[dict[str, Any]]) -> str:
    """Best-effort goal hint used by adaptation prompt."""
    for p in current_plan:
        desc = str(p.get("description", "")).strip()
        m = re.search(r"\(Goal:\s*(.*?)\)", desc, re.IGNORECASE)
        if m and m.group(1).strip():
            return m.group(1).strip()
        if desc:
            return desc[:120]
    return "Study goal"


def _fallback_phases_from_text(text: str, duration: int) -> list[dict[str, Any]]:
    pattern = re.compile(
        r"Day\s*(\d+)\s*[-–—]\s*(\d+)\s*:\s*(.+?)(?=Day\s*\d+|\Z)",
        re.IGNORECASE | re.DOTALL,
    )
    out: list[dict[str, Any]] = []
    for m in pattern.finditer(text):
        out.append({
            "start_day": int(m.group(1)),
            "end_day": int(m.group(2)),
            "description": m.group(3).strip().replace("\n", " "),
        })
    if not out and duration > 0:
        out.append({
            "start_day": 1,
            "end_day": duration,
            "description": text[:500] if text else "Complete your goal",
        })
    return out


# ──────────────────────────────────────────────────────────────────
# PUBLIC API FUNCTIONS
# ──────────────────────────────────────────────────────────────────

def extract_intent(user_input: str) -> dict[str, Any]:
    user = (
        "Extract structured information from this goal.\n"
        "Return JSON with keys: goal, duration (in days), domain.\n\n"
        "IMPORTANT: Convert all time units to DAYS before responding.\n"
        "  - 1 week = 7 days\n"
        "  - 1 month = 30 days\n"
        "  - 1 year = 365 days\n"
        "Examples:\n"
        '  "5 months" → duration: 150\n'
        '  "2 weeks" → duration: 14\n'
        '  "1 year" → duration: 365\n\n'
        f"Input: {user_input}\n\n"
        "Respond with only valid JSON, no markdown."
    )
    try:
        raw = _chat_complete(
            "You extract structured fields from user goals. Always reply with valid JSON only.",
            user,
            temperature=0.2,
            max_tokens=512,
        )
        try:
            data = json.loads(raw.strip())
        except json.JSONDecodeError:
            data = _parse_json_from_response(raw)
    except Exception:
        duration = _extract_duration_from_text(user_input)
        domain = _extract_domain_from_text(user_input)
        return {
            "goal": _extract_goal_hint(user_input),
            "duration": duration,
            "domain": domain,
        }
    if not isinstance(data, dict):
        data = {}
    duration = data.get("duration")
    if duration is not None:
        try:
            data["duration"] = int(duration)
        except (TypeError, ValueError):
            data["duration"] = 30

    llm_duration = int(data.get("duration") or 30)
    regex_duration = _extract_duration_from_text(user_input)
    if regex_duration != 30:
        if llm_duration < regex_duration and regex_duration > 7:
            llm_duration = regex_duration

    return {
        "goal": str(data.get("goal", "")).strip() or user_input[:200],
        "duration": llm_duration,
        "domain": str(data.get("domain", "general")).strip(),
    }


def extract_topics(goal: str, domain: str, duration: int) -> list[str]:
    """
    Ask LLM to decompose the goal into 6-10 specific, concrete learning topics.
    Falls back to curated domain-specific defaults.
    """
    user = (
        "You are an expert curriculum designer.\n\n"
        f"Goal: {goal}\n"
        f"Domain: {domain}\n"
        f"Duration: {duration} days\n\n"
        "Extract 6-10 specific, concrete learning topics required to achieve this goal.\n"
        "Topics must be SPECIFIC subtopics — not broad categories.\n\n"
        "Good examples: 'List Comprehensions', 'SQL JOIN Queries', 'Backpropagation Math', "
        "'Open C# Chord', 'Fingerpicking Patterns', 'Compound Movements: Squat & Deadlift'\n"
        "Bad examples: 'Python Basics', 'Learn Databases', 'AI Concepts', 'Practice More'\n\n"
        "IMPORTANT: Even if the domain is unfamiliar or non-technical, you MUST produce "
        "concrete, real-world subtopics specific to this exact goal. "
        "Do NOT fall back to generic terms like 'study', 'practice', 'review', or 'concepts'.\n\n"
        "Return ONLY a valid JSON array of topic strings. No explanation, no markdown.\n"
        'Format: ["Topic 1", "Topic 2", "Topic 3", ...]'
    )
    try:
        raw = _chat_complete(
            "You extract specific learning topics from goals. Always reply with a JSON array of strings only.",
            user,
            temperature=0.3,
            max_tokens=512,
        ).strip()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = _parse_json_from_response(raw)

        if isinstance(data, list):
            topics = [str(t).strip() for t in data if str(t).strip()]
            if 3 <= len(topics) <= 15:
                return topics
    except Exception:
        pass

    # Fallback: return domain-specific curated defaults
    fallback = _DOMAIN_TOPICS.get(domain.lower(), _DOMAIN_TOPICS["general"])
    # Trim to a reasonable count based on duration
    max_topics = min(10, max(4, duration // 3))
    return fallback[:max_topics]


def explain_phase(
    goal: str,
    phase_description: str,
    start_day: int,
    end_day: int,
    domain: str,
) -> str:
    """
    Generate a rich, specific explanation of why a phase is structured the way it is,
    including sequencing rationale, learning strategy, and practical tips.
    """
    user = (
        "You are an expert learning coach.\n\n"
        f"Overall Goal: {goal}\n"
        f"Domain: {domain}\n"
        f"Phase: Day {start_day} to Day {end_day}\n"
        f"Phase Content:\n{phase_description}\n\n"
        "Write a detailed explanation covering THREE areas:\n\n"
        "**Why This Order**\n"
        "Explain specifically why these topics are scheduled at this point in the journey — "
        "what prerequisite knowledge does this phase rely on, and what does it unlock next?\n\n"
        "**Learning Strategy**\n"
        "Give concrete advice on HOW to study this phase effectively — "
        "e.g., spaced repetition, active recall, build-along projects, etc. "
        "Reference the actual topics in the phase.\n\n"
        "**Practical Tips**\n"
        "Provide 3-4 specific, actionable tips: "
        "resources to use (books, sites, tools), exercises to try, common pitfalls to avoid.\n\n"
        "Be specific to the actual topics listed — avoid generic advice.\n"
        "Keep under 280 words total."
    )
    try:
        raw = _chat_complete(
            "You are an expert learning coach who gives specific, deeply actionable advice tailored to the student's exact plan.",
            user,
            temperature=0.5,
            max_tokens=700,
        ).strip()
        if raw and len(raw) > 80:
            return raw
    except Exception:
        pass

    # Structured fallback
    return (
        f"**Why This Order**\n"
        f"These topics are placed here because they form the essential foundation for your {goal} journey. "
        f"Mastering them now ensures you're ready for the more complex phases ahead.\n\n"
        f"**Learning Strategy**\n"
        f"Spend 60% of your time on active practice rather than just reading. "
        f"After each topic block, write a short summary in your own words to cement understanding.\n\n"
        f"**Practical Tips**\n"
        f"- Set a fixed 90-minute focused block each day for this phase\n"
        f"- Use official documentation and annotated examples\n"
        f"- Build a mini-project applying each concept as you learn it\n"
        f"- Review your previous day's notes before starting new material"
    )


def generate_workflow(
    goal: str,
    duration: int,
    topics: list[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Generate a detailed phased workflow.
    If `topics` is provided, the plan strictly covers only those topics.
    """
    # Build topics constraint clause
    topics_instruction = ""
    if topics and len(topics) > 0:
        topics_str = ", ".join(f'"{t}"' for t in topics)
        topics_instruction = (
            f"- The plan MUST ONLY cover these specific topics: {topics_str}\n"
            "- Do NOT introduce any topic not in the list above\n"
            "- Distribute these topics logically across the time period\n"
        )

    # Build grouping instruction based on duration
    if duration <= 10:
        grouping_instruction = "Create a day-by-day plan. Each day gets its own block.\n"
        format_example = (
            "STRICT OUTPUT FORMAT:\n\n"
            "Day 1:\n"
            "- Specific topic or task\n"
            "- Specific topic or task\n"
            "- Specific topic or task\n\n"
            "Day 2:\n"
            "- Specific topic or task\n"
            "- Specific topic or task\n"
            "- Specific topic or task\n"
        )
    elif duration <= 30:
        num_weeks = max(1, (duration + 6) // 7)
        grouping_instruction = (
            f"Group the {duration} days into approximately {num_weeks} weekly phases.\n"
            "Use day ranges like 'Day 1-7:', 'Day 8-14:', etc.\n"
            "Do NOT list every single day — group into week-long blocks.\n"
        )
        format_example = (
            "STRICT OUTPUT FORMAT:\n\n"
            "Day 1-7:\n"
            "- Specific topic or task for this week\n"
            "- Specific topic or task for this week\n"
            "- Specific topic or task for this week\n\n"
            "Day 8-14:\n"
            "- Specific topic or task for this week\n"
            "- Specific topic or task for this week\n"
            "- Specific topic or task for this week\n"
        )
    else:
        num_phases = min(8, max(4, duration // 20))
        phase_len = duration // num_phases
        grouping_instruction = (
            f"Group the {duration} days into {num_phases} phases of ~{phase_len} days each.\n"
            "Use day ranges like 'Day 1-20:', 'Day 21-40:', etc.\n"
            "Do NOT list individual days — you MUST use multi-day ranges.\n"
            "Each phase should cover a thematic block of the goal.\n"
        )
        format_example = (
            "STRICT OUTPUT FORMAT:\n\n"
            f"Day 1-{phase_len}:\n"
            "- Specific topic or focus area for this phase\n"
            "- Specific topic or focus area for this phase\n"
            "- Specific topic or focus area for this phase\n\n"
            f"Day {phase_len + 1}-{phase_len * 2}:\n"
            "- Specific topic or focus area for this phase\n"
            "- Specific topic or focus area for this phase\n"
            "- Specific topic or focus area for this phase\n"
        )

    user = (
        "You are an expert planner.\n\n"
        "Create a highly detailed, topic-wise plan.\n\n"
        f"User Goal: {goal}\n"
        f"Duration: {duration} days\n\n"
        "Instructions:\n"
        "- The plan MUST be detailed and specific\n"
        "- Each section should include 3-5 bullet points\n"
        "- Avoid generic phrases like \"learn basics\" or \"study\" or \"practice\"\n"
        "- Break into clear subtopics\n"
        f"{topics_instruction}"
        f"- {grouping_instruction}"
        "- TOPIC DISTRIBUTION: Each topic must be the PRIMARY focus of at most ONE phase\n"
        "- The first bullet of each phase MUST introduce a NEW topic not used as the "
        "first bullet in any previous phase\n"
        "- If phases > topics, combine related topics in later phases instead of repeating\n"
        "- Do NOT repeat a topic name as a heading or first bullet across multiple phases\n"
        "- Make it realistic and practical\n"
        f"- The plan MUST cover ALL {duration} days from Day 1 to Day {duration}\n\n"
        f"{format_example}"
    )

    max_tok = 2048 if duration <= 14 else (3000 if duration <= 60 else 4096)
    raw = _chat_complete(
        "You create study and project plans. Output structured day plans using exact topic names provided.",
        user,
        temperature=0.5,
        max_tokens=max_tok,
    ).strip()
    phases = _parse_structured_workflow(raw, duration)

    normalized: list[dict[str, Any]] = []
    for p in phases:
        if not isinstance(p, dict):
            continue
        try:
            sd = int(p.get("start_day", 1))
            ed = int(p.get("end_day", sd))
            desc = str(p.get("description", "")).strip()
        except (TypeError, ValueError):
            continue
        if desc:
            normalized.append({"start_day": sd, "end_day": max(ed, sd), "description": desc})

    if not normalized:
        return _fallback_message_plan(
            duration=duration,
            reason="AI response could not be parsed. Showing fallback structured plan.",
        )
    return normalized


def adapt_workflow(
    current_plan: list[dict[str, Any]],
    missed_day: int,
    completed_days: list[int] | None = None,
) -> list[dict[str, Any]]:
    """
    Rebalance a plan after a missed day.

    If `completed_days` is provided, the function applies carry-forward logic:
    tasks from incomplete/missed phases are redistributed into future phases
    without overloading any single phase.
    """
    if not current_plan:
        return current_plan

    max_day = max((int(p.get("end_day", 0)) for p in current_plan), default=30)
    duration = max_day if max_day > 0 else 30
    goal_hint = _infer_goal_from_plan(current_plan)

    # ── Carry-forward mode ──────────────────────────────────────────
    if completed_days:
        completed_set = set(completed_days)
        last_completed = max(completed_set) if completed_set else 0

        pending_content: list[str] = []
        future_phases: list[dict[str, Any]] = []
        done_phases: list[dict[str, Any]] = []

        for p in current_plan:
            try:
                sd = int(p.get("start_day", 1))
                ed = int(p.get("end_day", sd))
            except (TypeError, ValueError):
                continue
            desc = str(p.get("description", "")).strip()
            phase_days = set(range(sd, ed + 1))

            if phase_days.issubset(completed_set):
                # Fully completed — keep as-is
                done_phases.append(p)
            elif sd > last_completed:
                # Future phase — redistribute into
                future_phases.append(p)
            else:
                # Incomplete / missed phase — carry forward its content
                if desc:
                    pending_content.append(desc)

        if not future_phases:
            # Nothing to redistribute into — return completed phases
            return done_phases or current_plan

        if not pending_content:
            # Nothing pending — just return original plan
            return current_plan

        pending_str = "\n\n".join(pending_content)
        future_str = json.dumps(future_phases, indent=2)

        user = (
            "You are an intelligent planner.\n\n"
            f"User Goal: {goal_hint}\n"
            f"Total Plan Duration: {duration} days\n"
            f"Days completed by user: {sorted(completed_set)}\n"
            f"Last completed day: {last_completed}\n\n"
            "The following tasks were NOT completed and must be redistributed:\n"
            f"{pending_str}\n\n"
            "The remaining future phases are:\n"
            f"{future_str}\n\n"
            "Instructions:\n"
            "- Redistribute the pending tasks across the future phases\n"
            "- Do NOT overload any single phase (max 5 bullet points per phase)\n"
            "- Merge pending tasks naturally into the existing phase content\n"
            "- Keep original day ranges (start_day and end_day) for future phases\n"
            "- Output ONLY the updated future phases in the same format\n\n"
            "Output format:\n"
            "Day X-Y:\n"
            "- Task\n"
            "- Task\n"
        )
        try:
            raw = _chat_complete(
                "You rebalance study schedules after missed work. Output structured day plans.",
                user,
                temperature=0.3,
                max_tokens=2048,
            ).strip()
            redistributed = _parse_structured_workflow(raw, duration)

            if redistributed:
                normalized: list[dict[str, Any]] = []
                for p in redistributed:
                    if not isinstance(p, dict):
                        continue
                    try:
                        sd = int(p.get("start_day", 1))
                        ed = int(p.get("end_day", sd))
                        desc = str(p.get("description", "")).strip()
                    except (TypeError, ValueError):
                        continue
                    if desc:
                        normalized.append({"start_day": sd, "end_day": max(ed, sd), "description": desc})

                if normalized:
                    return done_phases + normalized
        except Exception:
            pass

        # Deterministic carry-forward fallback
        return _deterministic_carry_forward(done_phases, future_phases, pending_content, duration)

    # ── Original missed-day mode (Fix M1: inject plan into prompt) ─
    plan_str = json.dumps(current_plan, indent=2)
    user = (
        "You are an intelligent planner.\n\n"
        "A user missed one or more days in their study plan.\n\n"
        f"User Goal: {goal_hint}\n"
        f"Missed Day: {missed_day}\n"
        f"Total Duration: {duration} days\n\n"
        "Current plan (you MUST modify this — do NOT generate a fresh plan from scratch):\n"
        f"{plan_str}\n\n"
        "Instructions:\n"
        "- Keep all completed phases before the missed day unchanged\n"
        "- Redistribute the missed day's tasks across remaining phases\n"
        "- Keep 3-5 bullet points per day/phase\n"
        "- Do NOT overload any day\n"
        "- Maintain the same structured output format\n\n"
        "Output format:\n\n"
        "Day X:\n"
        "- Topic\n"
        "- Topic\n"
    )
    raw = _chat_complete(
        "You rebalance schedules after missed work. Output only structured day plan.",
        user,
        temperature=0.3,
        max_tokens=2048,
    ).strip()
    phases = _parse_structured_workflow(raw, duration)

    normalized = []
    for p in phases:
        if not isinstance(p, dict):
            continue
        try:
            sd = int(p.get("start_day", 1))
            ed = int(p.get("end_day", sd))
            desc = str(p.get("description", "")).strip()
        except (TypeError, ValueError):
            continue
        if desc:
            normalized.append({"start_day": sd, "end_day": max(ed, sd), "description": desc})

    if not normalized:
        return _adapt_fallback_phases(current_plan, missed_day)
    return normalized


def _deterministic_carry_forward(
    done_phases: list[dict[str, Any]],
    future_phases: list[dict[str, Any]],
    pending_content: list[str],
    duration: int,
) -> list[dict[str, Any]]:
    """
    Fallback: distribute pending bullets across future phases,
    capping each at 5 bullets total to avoid overloading.
    """
    # Extract all pending bullets
    pending_bullets: list[str] = []
    for block in pending_content:
        for line in block.splitlines():
            stripped = line.strip().lstrip("-").strip()
            if stripped:
                pending_bullets.append(stripped)

    # Spread pending bullets across future phases
    updated_futures: list[dict[str, Any]] = []
    bullet_idx = 0
    for phase in future_phases:
        desc = str(phase.get("description", "")).strip()
        existing_bullets = [
            ln.strip().lstrip("-").strip()
            for ln in desc.splitlines()
            if ln.strip()
        ]
        # Add pending bullets until phase hits 5 bullets
        while bullet_idx < len(pending_bullets) and len(existing_bullets) < 5:
            existing_bullets.append(f"[Carried forward] {pending_bullets[bullet_idx]}")
            bullet_idx += 1
        new_desc = "\n".join(f"- {b}" for b in existing_bullets)
        updated_futures.append({
            "start_day": phase.get("start_day"),
            "end_day": phase.get("end_day"),
            "description": new_desc,
        })

    return done_phases + updated_futures


def _adapt_fallback_phases(
    current_plan: list[dict[str, Any]], missed_day: int
) -> list[dict[str, Any]]:
    """
    Deterministic adaptation: shift phases after the missed day forward by 1,
    then clamp the final end day back to the original duration.
    """
    if not current_plan:
        return current_plan

    duration = max((int(p.get("end_day", 0)) for p in current_plan), default=30)
    mday = max(1, min(int(missed_day), int(duration)))
    adapted: list[dict[str, Any]] = []
    for p in current_plan:
        try:
            sd = int(p.get("start_day", 1))
            ed = int(p.get("end_day", sd))
        except (TypeError, ValueError):
            continue
        desc = str(p.get("description", "")).strip()

        if sd > mday:
            sd += 1
            ed += 1
            if desc:
                desc = desc + f" (Catch up after missed day {mday})"
        elif ed >= mday:
            sd = mday + 1
            ed = ed + 1
            if desc:
                desc = desc + f" (Resuming after missed day {mday})"

        if sd > duration:
            continue
        ed = min(ed, duration)
        if ed < sd:
            continue
        adapted.append({"start_day": sd, "end_day": ed, "description": desc or p.get("description", "")})

    if not adapted:
        goal_hint = str(current_plan[0].get("description", "")).strip()
        return _generate_fallback_phases(goal=goal_hint, duration=duration, domain="general")
    if adapted[-1]["end_day"] != duration:
        adapted[-1]["end_day"] = duration
    return adapted
