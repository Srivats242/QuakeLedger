FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends postgresql libpq-dev && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 runner
WORKDIR /home/runner/app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=runner:runner . .
ENV PYTHONUNBUFFERED=1 HOME=/home/runner
USER runner
EXPOSE 7860
CMD ["sh","start.sh"]
