#Backend image: the FastAPI app with the demonstration data. Build context is the repository root
#Same Python version as the CI workflow
FROM python:3.14-slim

WORKDIR /app

COPY docs/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY docs/milestone3/data ./data

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
