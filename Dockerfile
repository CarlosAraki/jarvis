FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (Playwright for SEI_Agent)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers (optional - comment out if not using SEI scraping initially)
# RUN playwright install chromium
# RUN playwright install-deps chromium

COPY . .

# Expose port 9992
EXPOSE 9992

# Run FastAPI with Uvicorn
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "9992"]
