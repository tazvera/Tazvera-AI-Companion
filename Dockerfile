# Tazvera AI Companion — one machine, one container.
#
# The model does not run in here: Ollama stays on the host and the container
# reaches it over the host network. That keeps the weights out of the image and
# the loopback rule intact.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AI_PROVIDER=none

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Data lives in a volume, never in the image: memories, facts and events are
# the user's, and they should survive a rebuild.
VOLUME ["/data"]
ENV MEMORY_DB_PATH=/data/tazvera_memory.db \
    KNOWLEDGE_PATH=/data/knowledge.json

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
