"""After the call: summary, checked outcome, next action, or a score for your own pitch."""

import json
import re

from loguru import logger
from pipecat.processors.aggregators.llm_context import LLMContext

from . import db, prompts
from .voice.services import build_llm
from .voice.tools import OUTCOMES


def parse_json(text: str | None) -> dict:
    """The first JSON object in a reply, even inside a code fence. {} if there is none."""
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        return {}
    try:
        found = json.loads(match.group())
    except json.JSONDecodeError:
        return {}
    return found if isinstance(found, dict) else {}


def _short(value, limit: int = 600) -> str:
    return str(value or "").strip()[:limit]


def _strings(value) -> list[str]:
    return [_short(v, 300) for v in value if v][:10] if isinstance(value, list) else []


def tidy_sales(raw: dict, from_tools: str | None) -> tuple[str, dict]:
    """The final outcome and review. An opt-out seen by either side always wins."""
    seen = raw.get("outcome") if raw.get("outcome") in OUTCOMES else None
    if "do_not_call" in (seen, from_tools):
        outcome = "do_not_call"
    else:
        outcome = from_tools or seen or "failed"
    return outcome, {
        "open_questions": _strings(raw.get("open_questions")),
        "missed": _strings(raw.get("missed")),
    }


def tidy_score(raw: dict) -> dict:
    try:
        score = min(10, max(0, round(float(raw.get("score")))))
    except (TypeError, ValueError):
        score = None
    tips = raw.get("improvements") if isinstance(raw.get("improvements"), list) else []
    return {
        "score": score,
        "good": _short(raw.get("good")),
        "improvements": [
            {"problem": _short(t.get("problem")), "try_this": _short(t.get("try_this"))}
            for t in tips
            if isinstance(t, dict)
        ][:3],
    }


async def review_call(session):
    turns = db.rows(
        "SELECT speaker, text FROM transcript_turns WHERE call_id=? ORDER BY id", session.id
    )
    if not any(t["speaker"] == "user" for t in turns):
        db.update_call(
            session.id,
            summary="Aapki taraf se koi baat record nahi hui, isliye summary nahi bani.",
            next_action="Mic check karke dobara call karo.",
            review=json.dumps({}),
        )
        return

    names = {"ai": "AGENT", "user": "CLIENT"} if session.selling else {"ai": "CLIENT", "user": "SELLER"}
    # Angle brackets are removed so nobody can close the transcript block by speaking.
    body = "\n".join(f"{names[t['speaker']]}: {prompts.clean(t['text'], 2000)}" for t in turns)
    ask = f"<transcript>\n{body}\n</transcript>"
    if session.selling:
        ask += f"\n<saved_by_tools>{json.dumps(session.tools.saved, ensure_ascii=False)}</saved_by_tools>"

    raw = {}
    try:
        llm = build_llm(session.secrets, thinking=True)
        raw = parse_json(
            await llm.run_inference(
                LLMContext(messages=[{"role": "user", "content": ask}]),
                system_instruction=prompts.review_prompt(session.role),
            )
        )
    except Exception as e:  # any provider error: the call itself is already saved
        logger.error("Review of call {} failed: {}: {}", session.id, type(e).__name__, e)

    values = {
        "summary": _short(raw.get("summary"))
        or "Summary nahi ban paayi, lekin poora transcript neeche hai.",
        "next_action": _short(raw.get("next_action"), 300),
    }
    if session.selling:
        values["outcome"], extra = tidy_sales(raw, session.outcome)
        if values["outcome"] == "do_not_call" and session.lead.get("phone"):
            db.block_number(session.lead["phone"], session.id)
    else:
        extra = tidy_score(raw)
    db.update_call(session.id, review=json.dumps(extra, ensure_ascii=False), **values)
