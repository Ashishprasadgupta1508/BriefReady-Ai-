# BriefReady — Step 3: AI Extraction

Ashish's part only: a Django + Django REST Framework service that reads a
client's raw project request against the checklist supplied by Step 2 (RAG)
and returns **Confirmed**, **Unclear** and **Missing** points. Every
Confirmed/Unclear point carries a verbatim quote from the request; anything
not stated is reported Missing, never invented.

Model: `qwen/qwen3.8-27b` through Groq's free API (no fine-tuning,
few-shot prompting, Pydantic-validated JSON, then a deterministic fallback
so the API never crashes). Django itself is deployed on Render free; no
model weights are loaded into Render's memory.

## Structure (only what is used — no database, admin, templates or static)

```
briefready-step3/
├── manage.py
├── requirements.txt
├── config/                 # Django project: settings, urls, wsgi
└── extraction/             # the Step 3 app
    ├── serializers.py      # request validation
    ├── prompts.py          # system prompt + few-shot examples
    ├── services.py         # Groq call, extraction, quote check, fallback
    ├── views.py            # /health/ and /api/extract/
    ├── urls.py
    └── tests.py
```

## API contract (for Bappy's Spring Boot backend)

`POST /api/extract/`

Request:

```json
{
  "request_text": "Build a modern website quickly for my cafe. Need online menu and table booking.",
  "project_type": "website",
  "checklist": [
    "number_of_pages",
    "features",
    "content_owner",
    "deadline",
    "budget",
    "revisions",
    "design_style",
    "definition_of_done"
  ]
}
```

Response (always this shape, including on model failure):

```json
{
  "confirmed": [
    {
      "point": "Online menu required",
      "quote": "online menu",
      "checklist_item": "features"
    }
  ],
  "unclear": [
    {
      "point": "Design style not defined",
      "quote": "modern",
      "checklist_item": "design_style"
    }
  ],
  "missing": [
    {
      "checklist_item": "number_of_pages",
      "question": "How many pages do you need?"
    }
  ],
  "meta": { "model": "qwen/qwen3.8-27b", "fallback_used": false }
}
```

Rules enforced server-side: a quote that is not verbatim in `request_text`
is dropped; Missing is computed from the checklist (items not covered by a
Confirmed/Unclear point), so the model cannot invent checklist items; if the
Groq key is missing or the Groq call fails, `fallback_used` is `true` and
every checklist item is returned as Missing.

`GET /health/` returns `{"status": "ok", "model": ..., "model_enabled": ...}`.
Call it before a demo to warm up the sleeping Render service.

## Run locally

Fallback mode (no Groq key — for integration testing):

```bash
pip install -r requirements.txt
python manage.py runserver
```

Real model mode (Groq free API):

```bash
pip install -r requirements.txt
GROQ_API_KEY=your_key_here python manage.py runserver
```

## Environment variables

| Variable            | Default            | Meaning                                  |
| ------------------- | ------------------ | ---------------------------------------- |
| `GROQ_API_KEY`      | empty              | Groq API key; empty returns the fallback |
| `GROQ_MODEL`        | `qwen/qwen3.8-27b` | Groq model id                            |
| `MAX_NEW_TOKENS`    | `700`              | generation cap                           |
| `DJANGO_SECRET_KEY` | dev placeholder    | set a real one in deployment             |
| `DJANGO_DEBUG`      | `false`            | `true` only for local debugging          |
| `ALLOWED_HOSTS`     | `*`                | comma-separated hosts                    |

## Test

```bash
python manage.py test
```

## Deploy (Render free)

Create a Render Web Service from this GitHub repository:

- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --timeout 120`
- Environment variables: `GROQ_API_KEY`, `DJANGO_SECRET_KEY`

Render free services sleep after inactivity, so call `/health/` before a demo.
