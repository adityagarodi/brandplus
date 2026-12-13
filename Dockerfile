# BRANDPULSE - Dockerfile for Containerized Deployment
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install python packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download NLTK VADER lexicon during build to speed up cold starts
RUN python -c "import nltk; nltk.download('vader_lexicon', quiet=True)"

# Copy application codebase
COPY . .

# Expose port
EXPOSE 5000

# Run Flask using built-in or production server
CMD ["python", "app.py"]

