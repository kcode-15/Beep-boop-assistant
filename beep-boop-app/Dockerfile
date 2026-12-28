FROM python:3.13-alpine

WORKDIR /app

COPY server.py ./
COPY web/ ./web/
COPY personality.md ./

RUN pip install --no-cache-dir aiohttp yt-dlp

EXPOSE 8099

CMD ["python", "-u", "server.py"]
