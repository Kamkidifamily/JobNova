import multiprocessing
bind = "0.0.0.0:8000"
workers = min((multiprocessing.cpu_count() * 2) + 1, 9)
threads = 4
worker_class = "gthread"
timeout = 60
max_requests = 1000
max_requests_jitter = 100
accesslog = "-"
errorlog = "-"
