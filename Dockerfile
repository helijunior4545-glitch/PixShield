FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DJANGO_DEBUG=0
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN DJANGO_DEBUG=1 python manage.py collectstatic --noinput
RUN groupadd --gid 10001 appuser && useradd --uid 10001 --gid 10001 --create-home appuser && chown -R appuser:appuser /app
USER 10001:10001
EXPOSE 8000
CMD ["gunicorn","pixshield.wsgi:application","--bind","0.0.0.0:8000","--workers","2","--timeout","40"]
