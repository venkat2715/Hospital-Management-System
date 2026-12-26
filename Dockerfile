FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY manage.py ./
COPY hms ./hms
COPY core ./core
RUN python manage.py collectstatic --noinput
RUN useradd --create-home app
USER app
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn hms.wsgi --bind 0.0.0.0:8000 --access-logfile -"]
