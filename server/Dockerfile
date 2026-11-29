FROM python:3.13-alpine

WORKDIR /srv/fg
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py dashboard.html dashboard.css dashboard.js ./

RUN mkdir -p /data && chown -R 65532:65532 /data
ENV FG_DB_PATH=/data/analytics.sqlite3
VOLUME /data
EXPOSE 8000
USER 65532:65532

# No access log: backend routes must not write IPs, query strings or bodies.
CMD ["gunicorn", "--bind", "127.0.0.1:8000", "--workers", "2", "--threads", "4", \
     "--timeout", "30", "--access-logfile", "/dev/null", "app:application"]
