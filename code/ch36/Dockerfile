FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY redact.py names.py gateway.py formats.json ./
# Not root: a hole in our code should not own the whole container
RUN useradd --system --uid 10001 gateway && install -d -o gateway /audit
USER gateway
CMD ["uvicorn", "gateway:app", "--host", "0.0.0.0", "--port", "8000"]
