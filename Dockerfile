FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN pip install uv

# Copy project files
COPY pyproject.toml .
COPY README.md .
COPY src/ ./src/
COPY config/ ./config/

# Install dependencies
RUN uv pip install --system -e .

# Expose port
EXPOSE 8000

# Run FastAPI app
CMD ["uvicorn", "receiptflow.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
