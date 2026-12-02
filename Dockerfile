FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/data/hf-cache EASYOCR_MODULE_PATH=/app/data/easyocr

RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
# CPU-only PyTorch keeps the image ~2 GB smaller. For NVIDIA GPUs, build with --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu121
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install torch torchvision --index-url ${TORCH_INDEX} && pip install -r requirements.txt

COPY ragdesk ragdesk
COPY web web
COPY run.py .env.example ./
RUN touch .env

EXPOSE 8000
VOLUME ["/app/data"]
CMD ["python", "run.py"]
