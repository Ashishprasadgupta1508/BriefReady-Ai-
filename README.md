---
title: BriefReady Step 3
sdk: docker
app_port: 7860
---

# BriefReady — Step 3: AI Extraction

Django + Django REST Framework service that reads a client's raw project
request against the checklist supplied by Step 2 (RAG) and returns
Confirmed, Unclear and Missing points.

Every Confirmed/Unclear point carries a verbatim quote from the request.
Anything not stated is reported Missing, never invented.

Deployment model: Qwen/Qwen2.5-3B-Instruct.
Local testing model on an 8 GB Mac: Qwen/Qwen2.5-1.5B-Instruct.

## API

GET /health/

POST /api/extract/

Request:

{
"request_text": "Build a modern website quickly for my cafe. Need online menu and table booking.",
"project_type": "website",
"checklist": ["number_of_pages", "features", "deadline", "budget", "design_style"]
}

The response always contains confirmed, unclear, missing and meta.
If the model fails after one retry, fallback_used is true and every
checklist item is returned as Missing.

## Run locally

pip install -r requirements.txt

MODEL_ENABLED=true MODEL_ID=Qwen/Qwen2.5-1.5B-Instruct MAX_NEW_TOKENS=220 python manage.py runserver

## Test

python manage.py test extraction -v 2
