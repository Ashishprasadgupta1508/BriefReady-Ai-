from django.conf import settings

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


def extract(request_text, project_type, checklist):
    """Return the API response dict. Never raises."""
    return {
        "confirmed": [],
        "unclear": [],
        "missing": [
            {"checklist_item": item, "question": _question(item)}
            for item in checklist
        ],
        "meta": {
            "model": settings.MODEL_ID.rsplit("/", 1)[-1],
            "fallback_used": True,
        },
    }


def _question(item):
    return QUESTIONS.get(item, f"Please clarify: {item.replace('_', ' ')}?")