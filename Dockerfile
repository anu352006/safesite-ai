FROM python:3.11-slim

# Prevent Python from writing .pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000
ENV HOST=0.0.0.0

# Install system dependencies including FFmpeg and libglib for computer vision
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application files and models
COPY backend ./backend
COPY models ./models
COPY Procfile .

# Ensure storage directories exist
RUN mkdir -p backend/storage/uploads backend/storage/processed backend/storage/snapshots

EXPOSE 8000

CMD ["python", "backend/run.py"]
