FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch>=2.3" \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

ENV MODEL_ENABLED=true
ENV MAX_NEW_TOKENS=300
EXPOSE 7860

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:7860", "--workers", "1", "--timeout", "300"]