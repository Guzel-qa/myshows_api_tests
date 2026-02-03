# config/api_config.py
import os

# Для Docker используем msr-backend:8000, для локального запуска - localhost:8000
IN_DOCKER = os.getenv('IN_DOCKER', '').lower() in ('true', '1', 'yes')

if IN_DOCKER:
    BASE_URL = os.getenv('BASE_URL', 'http://msr-backend:8000')
else:
    BASE_URL = os.getenv('BASE_URL', 'http://localhost:8000')
