FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY assistant.py checks.py orders_api.py policies.json service.py tools.py ./
RUN useradd --system --uid 10001 support
USER support
CMD ["uvicorn", "service:app", "--host", "0.0.0.0", "--port", "8000"]
