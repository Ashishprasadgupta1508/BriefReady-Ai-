"""Step 3 extraction: SLM call, quote verification and deterministic fallback.

Missing is computed here from the checklist, not trusted to the model:
a checklist item is Missing when no Confirmed/Unclear point covers it.
"""

import json
import logging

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


_model = None
_tokenizer = None


def extract(request_text, project_type, checklist):
    """Return the API response dict. Never raises."""
    if not request_text.strip():
        return _result([], [], checklist, fallback_used=False)
    if not settings.MODEL_ENABLED:
        return _result([], [], checklist, fallback_used=True)

    for attempt in range(2):  # one retry, then fallback
        try:
            raw = _generate(request_text, project_type, checklist)
            output = ModelOutput.model_validate(_parse_json(raw))
            confirmed, unclear = clean_points(output, request_text, checklist)
            return _result(confirmed, unclear, checklist, fallback_used=False)
        except Exception:
            logger.exception("Extraction attempt %s failed", attempt + 1)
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
    return {
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "meta": {
            "model": settings.MODEL_ID.rsplit("/", 1)[-1],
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


def _load_model():
    global _model, _tokenizer
    if _model is None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        if torch.backends.mps.is_available():
            device, dtype = "mps", torch.float16
        elif torch.cuda.is_available():
            device, dtype = "cuda", torch.float16
        else:
            device, dtype = "cpu", "auto"

        _tokenizer = AutoTokenizer.from_pretrained(settings.MODEL_ID)
        _model = AutoModelForCausalLM.from_pretrained(
            settings.MODEL_ID,
            dtype=dtype,
        ).to(device)
        _model.eval()
    return _model, _tokenizer


def _generate(request_text, project_type, checklist):
    import torch

    model, tokenizer = _load_model()
    messages = build_messages(request_text, project_type, checklist)
    prompt = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    with torch.no_grad():
        generated = model.generate(
            **inputs,
            max_new_tokens=settings.MAX_NEW_TOKENS,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    return tokenizer.decode(
        generated[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True
    )