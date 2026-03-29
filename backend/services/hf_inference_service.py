"""
Hugging Face Inference API for intent extraction, workflow generation, and adaptation.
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
    # Keep this small + hackathon-friendly; fallback can always use "general".
    "software engineering": [
        "web",
        "frontend",
        "backend",
        "javascript",
        "react",
        "node",
        "full stack",
        "programming",
        "python",
    ],
    "data science": ["data", "machine learning", "ml", "pandas", "numpy", "statistics"],
    "cybersecurity": ["security", "cyber", "ctf", "vulnerability", "pentest", "penetration"],
    "placement preparation": [
        "placements",
        "placement",
        "campus",
        "interview",
        "on campus",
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
    """
    Best-effort duration extraction supporting days, weeks, months, and years.
    """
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
    """
    Deterministic 4-phase plan. Used when HF inference fails or token is missing.
    """
    d = max(1, int(duration))

    # Phase endpoints cover day 1..d inclusive, no gaps.
    p1_end = max(1, int(round(d * 0.30)))
    p2_end = max(p1_end + 1, int(round(d * 0.60)))
    p3_end = max(p2_end + 1, int(round(d * 0.85)))
    p4_end = d

    # Clamp while keeping monotonic.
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
    phases.append(
        {
            "start_day": 1,
            "end_day": p1_end,
            "description": phase_labels[0] + f" (Goal: {goal})",
        }
    )
    if p2_end > p1_end:
        phases.append(
            {
                "start_day": p1_end + 1,
                "end_day": p2_end,
                "description": phase_labels[1],
            }
        )
    if p3_end > p2_end:
        phases.append(
            {
                "start_day": p2_end + 1,
                "end_day": p3_end,
                "description": phase_labels[2],
            }
        )
    if p4_end > p3_end:
        phases.append(
            {
                "start_day": p3_end + 1,
                "end_day": p4_end,
                "description": phase_labels[3],
            }
        )

    if not phases:
        phases = [{"start_day": 1, "end_day": d, "description": phase_labels[3]}]
    if phases[-1]["end_day"] != d:
        phases[-1]["end_day"] = d
    return phases


def _adapt_fallback_phases(
    current_plan: list[dict[str, Any]], missed_day: int
) -> list[dict[str, Any]]:
    """
    Deterministic adaptation: shift phases after the missed day forward by 1,
    then clamp the final end day back to the original duration.
    """
    if not current_plan:
        return current_plan

    duration = 0
    for p in current_plan:
        try:
            duration = max(duration, int(p.get("end_day", 0)))
        except (TypeError, ValueError):
            pass
    duration = duration if duration > 0 else 30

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
    """
    Extract and normalize bullet lines. Guarantees 3-5 items for stable UI output.
    """
    bullets: list[str] = []
    for line in block_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("-"):
            item = stripped.lstrip("-").strip()
            if item:
                bullets.append(item)
    if not bullets:
        # Fallback split when model forgot '-' bullets.
        parts = [p.strip() for p in re.split(r"[.;\n]", block_text) if p.strip()]
        bullets = parts[:5]
    # Enforce 3-5 bullets
    if len(bullets) < 3:
        while len(bullets) < 3:
            bullets.append("Focused revision and practice on this day")
    if len(bullets) > 5:
        bullets = bullets[:5]
    return bullets


def _parse_structured_workflow(text: str, duration: int) -> list[dict[str, Any]]:
    """
    Parse strict multiline blocks:
      Day 1:
      - ...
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
        tasks.append(
            {
                "start_day": max(1, start),
                "end_day": max(max(1, start), end),
                "description": description,
            }
        )
    if not tasks:
        return _fallback_phases_from_text(text, duration)
    return tasks


def _fallback_message_plan(duration: int, reason: str) -> list[dict[str, Any]]:
    """
    Minimal safe fallback when parsing/inference fails.
    """
    d = max(1, int(duration))
    return [
        {
            "start_day": 1,
            "end_day": d,
            "description": "\n".join(
                [
                    f"- {reason}",
                    "- Re-run generation to fetch a richer topic-wise day plan",
                    "- Continue with targeted subtopics from your syllabus",
                ]
            ),
        }
    ]


def _infer_goal_from_plan(current_plan: list[dict[str, Any]]) -> str:
    """
    Best-effort goal hint used by adaptation prompt.
    """
    for p in current_plan:
        desc = str(p.get("description", "")).strip()
        m = re.search(r"\(Goal:\s*(.*?)\)", desc, re.IGNORECASE)
        if m and m.group(1).strip():
            return m.group(1).strip()
        if desc:
            return desc[:120]
    return "Study goal"


def extract_intent(user_input: str) -> dict[str, Any]:
    user = (
        "Extract structured information from this goal.\n"
        "Return JSON with keys: goal, duration (in days), domain.\n\n"
        "IMPORTANT: Convert all time units to DAYS before responding.\n"
        "  - 1 week = 7 days\n"
        "  - 1 month = 30 days\n"
        "  - 1 year = 365 days\n"
        "Examples:\n"
        '  \"5 months\" → duration: 150\n'
        '  \"2 weeks\" → duration: 14\n'
        '  \"1 year\" → duration: 365\n\n'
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
        # Deterministic fallback if HF inference fails (missing token, rate limits, etc.).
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

    # Cross-validate: if the user clearly said months/weeks/years, make sure
    # the LLM actually converted properly. Prefer our regex parser when the
    # LLM appears to have returned the raw number without multiplying.
    regex_duration = _extract_duration_from_text(user_input)
    if regex_duration != 30:  # regex found a real match (not the default)
        # If the LLM returned the raw number (e.g. 5 for "5 months") or a
        # value that's suspiciously small compared to the regex result,
        # trust the regex.
        if llm_duration < regex_duration and regex_duration > 7:
            llm_duration = regex_duration

    return {
        "goal": str(data.get("goal", "")).strip() or user_input[:200],
        "duration": llm_duration,
        "domain": str(data.get("domain", "general")).strip(),
    }


def generate_workflow(goal: str, duration: int) -> list[dict[str, Any]]:
    # Build a prompt that adapts to the duration length.
    if duration <= 10:
        # Short plans: day-by-day
        grouping_instruction = (
            "Create a day-by-day plan. Each day gets its own block.\n"
        )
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
        # Medium plans: group by weeks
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
        # Long plans: group by multi-week phases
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
        "- Avoid generic phrases like \"learn basics\"\n"
        "- Break into clear subtopics\n"
        f"- {grouping_instruction}"
        "- Make it realistic and practical\n"
        f"- The plan MUST cover ALL {duration} days from Day 1 to Day {duration}\n\n"
        f"{format_example}"
    )
    # Scale token budget based on duration to avoid truncation.
    max_tok = 2048 if duration <= 14 else (3000 if duration <= 60 else 4096)
    raw = _chat_complete(
        "You create study and project plans. Output structured day plans.",
        user,
        temperature=0.4,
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
            normalized.append(
                {"start_day": sd, "end_day": max(ed, sd), "description": desc}
            )

    if not normalized:
        return _fallback_message_plan(
            duration=duration,
            reason="AI response could not be parsed. Showing fallback structured plan.",
        )
    return normalized


def _fallback_phases_from_text(text: str, duration: int) -> list[dict[str, Any]]:
    pattern = re.compile(
        r"Day\s*(\d+)\s*[-–—]\s*(\d+)\s*:\s*(.+?)(?=Day\s*\d+|\Z)",
        re.IGNORECASE | re.DOTALL,
    )
    out: list[dict[str, Any]] = []
    for m in pattern.finditer(text):
        out.append(
            {
                "start_day": int(m.group(1)),
                "end_day": int(m.group(2)),
                "description": m.group(3).strip().replace("\n", " "),
            }
        )
    if not out and duration > 0:
        out.append(
            {
                "start_day": 1,
                "end_day": duration,
                "description": text[:500] if text else "Complete your goal",
            }
        )
    return out


def adapt_workflow(
    current_plan: list[dict[str, Any]], missed_day: int
) -> list[dict[str, Any]]:
    plan_str = json.dumps(current_plan, indent=2)
    max_day = 0
    for p in current_plan:
        try:
            max_day = max(max_day, int(p.get("end_day", 0)))
        except (TypeError, ValueError):
            pass
    duration = max_day if max_day > 0 else 30

    goal_hint = _infer_goal_from_plan(current_plan)
    # Prompt emphasizes redistribution while preserving structured day blocks.
    user = (
        "You are an intelligent planner.\n\n"
        "A user missed one or more days in their study plan.\n\n"
        f"User Goal: {goal_hint}\n"
        f"Missed Day: {missed_day}\n"
        f"Total Duration: {duration} days\n\n"
        "Instructions:\n"
        "- Redistribute missed topics across remaining days\n"
        "- Keep 3-5 bullet points per day\n"
        "- Do NOT overload any day\n"
        "- Maintain structured output\n\n"
        "Output format:\n\n"
        "Day X:\n"
        "- Topic\n"
        "- Topic\n"
    )
    raw = _chat_complete(
        "You rebalance schedules after missed work. Output only valid JSON array.",
        user,
        temperature=0.3,
        max_tokens=2048,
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
            normalized.append(
                {"start_day": sd, "end_day": max(ed, sd), "description": desc}
            )

    if not normalized:
        return _fallback_message_plan(
            duration=duration,
            reason="Adaptation AI response could not be parsed. Showing fallback structured plan.",
        )
    return normalized
