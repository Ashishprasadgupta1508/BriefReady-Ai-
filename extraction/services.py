"""Step 3 extraction: Groq Qwen call, quote verification and fallback.

Missing is computed here from the checklist, not trusted to the model:
a checklist item is Missing when no Confirmed/Unclear point covers it.
"""

import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from pydantic import BaseModel, ValidationError

from .prompts import build_messages

logger = logging.getLogger(__name__)

# Questions for known checklist items; anything else gets a generic question.
QUESTIONS = {
    "number_of_pages": "How many pages do you need?",
    "pages": "How many pages do you need?",
    "features": "Which features must the project include?",
    "content_owner": "Who will provide the content (text, images, logo)?",
    "deadline": "What is the deadline?",
    "budget": "What is the budget?",
    "revisions": "How many revision rounds are included?",
    "design_style": "What design style or reference do you want?",
    "definition_of_done": "How will we know the project is complete?",
    "platform": "Which platform is this for (Android, iOS, web)?",
    "target_users": "Who will use this?",
    "payment": "How and when will payment be made?",
}


class Point(BaseModel):
    point: str
    quote: str
    checklist_item: str = ""


class ModelOutput(BaseModel):
    confirmed: list[Point] = []
    unclear: list[Point] = []


def extract(request_text, project_type, checklist):
    """Return the API response dict. Never raises."""
    if not request_text.strip():
        return _result([], [], checklist, fallback_used=False)
    if not settings.GROQ_API_KEY:
        return _result([], [], checklist, fallback_used=True)

    try:
        raw = _generate(request_text, project_type, checklist)
        output = ModelOutput.model_validate(_parse_json(raw))
        confirmed, unclear = clean_points(output, request_text, checklist)
        return _result(confirmed, unclear, checklist, fallback_used=False)
    except Exception:
        logger.exception("Groq extraction failed")
        return _result([], [], checklist, fallback_used=True)


def clean_points(output, request_text, checklist):
    """Drop invented points: quote must be verbatim, item must be on the checklist."""

    def clean(points):
        kept, seen = [], set()
        for p in points:
            quote = p.quote.strip()
            if not quote or quote not in request_text:
                continue
            item = p.checklist_item if p.checklist_item in checklist else ""
            key = (p.point.strip().lower(), quote)
            if key in seen:
                continue
            seen.add(key)
            kept.append({"point": p.point.strip(), "quote": quote, "checklist_item": item})
        return kept

    return clean(output.confirmed), clean(output.unclear)


def _result(confirmed, unclear, checklist, fallback_used):
    covered = {p["checklist_item"] for p in confirmed + unclear if p["checklist_item"]}
    missing = [
        {"checklist_item": item, "question": _question(item)}
        for item in checklist
        if item not in covered
    ]
    items = [
        {
            "category": p["checklist_item"] or "Requirement",
            "requirement": p["point"],
            "status": "CONFIRMED",
            "quote": p["quote"],
            "reason": "Explicitly stated by the client.",
        }
        for p in confirmed
    ] + [
        {
            "category": p["checklist_item"] or "Clarity",
            "requirement": p["point"],
            "status": "UNCLEAR",
            "quote": p["quote"],
            "reason": "Needs clarification from the client.",
        }
        for p in unclear
    ] + [
        {
            "category": "Checklist",
            "requirement": m["checklist_item"],
            "status": "MISSING",
            "quote": None,
            "reason": "Not mentioned in the client request.",
        }
        for m in missing
    ]
    return {
        # Bappy's Spring Boot contract reads items; the grouped fields below
        # keep our original API and Postman checks working.
        "items": items,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "meta": {
            "model": settings.GROQ_MODEL,
            "fallback_used": fallback_used,
        },
    }


def _question(item):
    return QUESTIONS.get(item, f"Please clarify: {item.replace('_', ' ')}?")


def _parse_json(raw):
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[4:] if text.lower().startswith("json") else text
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object in model output")
    return json.loads(text[start : end + 1])


def _generate(request_text, project_type, checklist):
    """Call Groq's OpenAI-compatible chat API and return the JSON text."""
    payload = {
        "model": settings.GROQ_MODEL,
        "messages": build_messages(request_text, project_type, checklist),
        "temperature": 0,
        "max_completion_tokens": settings.MAX_NEW_TOKENS,
        "response_format": {"type": "json_object"},
        "reasoning_format": "hidden",
    }
    request = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            # Groq/Cloudflare rejects urllib's default Python user agent.
            "User-Agent": "BriefReady-Step3/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Groq HTTP {error.code}: {body[:500]}") from error
    return data["choices"][0]["message"]["content"]