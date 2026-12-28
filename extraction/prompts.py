import json

SYSTEM_PROMPT = """You are an extraction engine for project briefs. Output only JSON, nothing else.

Rules:
1. Confirmed: only what is clearly stated in the request. Attach the exact quote.
2. Unclear: vague wording such as modern, simple, ASAP, quickly, jaldi. Attach the exact quote.
3. Never invent pages, features, dates, budget or responsibilities.
4. If in doubt, put the point in Unclear, never in Confirmed.
5. Quotes must be copied word-for-word from the original request.
6. checklist_item must be one of the checklist items given, or "" if none fits.

Output exactly this JSON shape:
{"confirmed": [{"point": "...", "quote": "...", "checklist_item": "..."}],
 "unclear": [{"point": "...", "quote": "...", "checklist_item": "..."}]}"""

FEW_SHOT = [
    {
        "request_text": "Build a modern website quickly for my cafe. Need online menu and table booking.",
        "project_type": "website",
        "checklist": ["number_of_pages", "features", "deadline", "budget", "design_style"],
        "output": {
            "confirmed": [
                {"point": "Online menu required", "quote": "online menu", "checklist_item": "features"},
                {"point": "Table booking required", "quote": "table booking", "checklist_item": "features"},
            ],
            "unclear": [
                {"point": "Design style not defined", "quote": "modern", "checklist_item": "design_style"},
                {"point": "Deadline not defined", "quote": "quickly", "checklist_item": "deadline"},
            ],
        },
    },
    {
        "request_text": "mujhe ek 5 page ki website chahiye, content main dunga, budget 30000 hai, 15 January tak chahiye",
        "project_type": "website",
        "checklist": ["number_of_pages", "features", "content_owner", "deadline", "budget"],
        "output": {
            "confirmed": [
                {"point": "5 pages required", "quote": "5 page ki website", "checklist_item": "number_of_pages"},
                {"point": "Client will provide content", "quote": "content main dunga", "checklist_item": "content_owner"},
                {"point": "Budget is 30000", "quote": "budget 30000 hai", "checklist_item": "budget"},
                {"point": "Deadline is 15 January", "quote": "15 January tak chahiye", "checklist_item": "deadline"},
            ],
            "unclear": [],
        },
    },
    {
        "request_text": "simple sa app bana do dukaan ke liye, jaldi chahiye",
        "project_type": "mobile_app",
        "checklist": ["platform", "features", "deadline", "budget"],
        "output": {
            "confirmed": [],
            "unclear": [
                {"point": "App scope not defined", "quote": "simple sa app", "checklist_item": "features"},
                {"point": "Deadline not defined", "quote": "jaldi chahiye", "checklist_item": "deadline"},
            ],
        },
    },
]


def build_messages(request_text, project_type, checklist):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for example in FEW_SHOT:
        messages.append({"role": "user", "content": _user_content(example)})
        messages.append(
            {"role": "assistant", "content": json.dumps(example["output"], ensure_ascii=False)}
        )
    messages.append(
        {
            "role": "user",
            "content": _user_content(
                {
                    "request_text": request_text,
                    "project_type": project_type,
                    "checklist": checklist,
                }
            ),
        }
    )
    return messages


def _user_content(payload):
    return (
        f"Project type: {payload['project_type'] or 'unknown'}\n"
        f"Checklist: {json.dumps(payload['checklist'])}\n"
        f"Client request:\n{payload['request_text']}"
    )