# Incident Tracker app image (M4). Built by hand now; M5 builds this
# same Dockerfile in GitHub Actions and tags it with the git SHA.
FROM python:3.12-slim

WORKDIR /code
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py .

# APP_VERSION is set at run time (compose passes it through), so
# /version reports the SHA of the release actually running.
ENV PORT=8000
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
