FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MODEL_ID=Andreansyah12/indobert-easycash-sentimen \
    HF_HOME=/home/user/.cache/huggingface \
    MPLCONFIGDIR=/tmp/matplotlib

WORKDIR /app

# Pasang PyTorch versi CPU lebih dulu agar tidak mengunduh dependensi CUDA (>2 GB).
# Gunicorn dipasang di sini (bukan di requirements.txt) agar pengguna Windows tetap aman.
COPY requirements.txt .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --no-cache-dir -r requirements.txt gunicorn

# Hugging Face Spaces menjalankan container sebagai user UID 1000.
RUN useradd -m -u 1000 user
USER user
WORKDIR /home/user/app

COPY --chown=user:user app/ ./app/
COPY --chown=user:user contoh/ ./contoh/

# Pre-download model saat build supaya startup container cepat.
RUN python -c "import os; from transformers import AutoTokenizer, AutoModelForSequenceClassification; \
    m = os.environ['MODEL_ID']; \
    AutoTokenizer.from_pretrained(m); \
    AutoModelForSequenceClassification.from_pretrained(m)"

EXPOSE 7860

CMD ["gunicorn", "--chdir", "app", "app:app", \
     "--bind", "0.0.0.0:7860", "--workers", "1", "--threads", "2", "--timeout", "180"]
