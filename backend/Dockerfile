# RetinaSense AI backend
#   docker build -t retinasense-backend .                        # stub predictor only
#   docker build --build-arg INSTALL_AI=true -t retinasense-backend .   # + PyTorch (CPU) and OpenCV
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt requirements-ai.txt ./
RUN pip install -r requirements.txt

ARG INSTALL_AI=false
RUN if [ "$INSTALL_AI" = "true" ]; then \
      pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu && \
      pip install "opencv-python-headless>=4.10"; \
    fi

COPY . .
RUN useradd --create-home --uid 1000 app && mkdir -p /app/storage && chown -R app /app/storage
USER app

EXPOSE 8000
# Apply migrations, then start the API.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
