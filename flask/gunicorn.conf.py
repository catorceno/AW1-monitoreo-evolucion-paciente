import os

bind = "0.0.0.0:5000"
workers = int(os.environ.get("GUNICORN_WORKERS", 2))
timeout = 30
accesslog = "-"
errorlog = "-"
forwarded_allow_ips = "*"
