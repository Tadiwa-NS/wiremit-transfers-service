# =============================================================================
# Dockerfile  (Task 4)
# The recipe for building the API into an image that runs the same way on
# any machine that has Docker.
# =============================================================================

# Start from an official Python image. "slim" is a smaller version without
# extras we do not need, which makes the image quicker to download.
FROM python:3.14-slim

# Two Python settings that suit containers:
#   PYTHONDONTWRITEBYTECODE: do not write .pyc cache files into the image.
#   PYTHONUNBUFFERED: print log lines immediately, so `docker compose logs`
#   shows them as they happen.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# All following commands run inside /app in the image.
WORKDIR /app

# Install the libraries BEFORE copying the code. Docker caches each step, so
# when only the code changes, this slow step is reused instead of re-run.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code. (.dockerignore keeps everything else out,
# including the .env file with real passwords.)
COPY app ./app

# Security: do not run the service as the all-powerful "root" user.
# Create an ordinary user with no special rights and switch to it.
RUN useradd --create-home appuser
USER appuser

# The API listens on port 8000. (This line is documentation; the port is
# actually published in docker-compose.yml.)
EXPOSE 8000

# The command that starts the API when the container starts.
# --host 0.0.0.0 makes it reachable from outside the container.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
