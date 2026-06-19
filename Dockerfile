FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml requirements.txt ./
COPY app.py ./
COPY src ./src
COPY templates ./templates
COPY static ./static
COPY data ./data
RUN pip install --no-cache-dir .

EXPOSE 5000
CMD gunicorn "app:create_app()" --bind 0.0.0.0:${PORT:-5000}

