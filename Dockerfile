
FROM python:3.11-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-eng \
        tesseract-ocr-chi-sim \
        tesseract-ocr-chi-tra \
        libglib2.0-0 \
        libsm6 \
        libxrender1 \
        libxext6 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY lambda_handler.py /app/
COPY requirements_fc.txt /app/

RUN pip install --no-cache-dir -r requirements_fc.txt

ENV TESSDATA_PREFIX=/usr/share/tesseract-ocr/4.00/tessdata/
ENV PORT=9000

CMD ["gunicorn", "-b", "0.0.0.0:9000", "lambda_handler:wsgi_app"]
