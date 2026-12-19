"""Optional, isolated database for a short, private two-device HTTPS demo."""
import os
import re

from django.core.exceptions import ImproperlyConfigured
from .settings import *

host = os.environ.get('DEMO_HOST', '').strip().lower()
if not re.fullmatch(r'[a-z0-9-]+(?:\.[a-z0-9-]+)+', host):
    raise ImproperlyConfigured('Set DEMO_HOST to the exact HTTPS hostname, without https:// or a path.')
DEBUG = False
ALLOWED_HOSTS = [host, '127.0.0.1', 'localhost']
CSRF_TRUSTED_ORIGINS = ['https://' + host]
SECRET_KEY = os.environ['DEMO_SECRET']
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3',
                         'NAME': BASE_DIR / 'gps_demo.sqlite3'}}
