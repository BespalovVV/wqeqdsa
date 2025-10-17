from .base import *

DEBUG = True
SECRET_KEY = 'django-insecure-5hda8i)c_+-7vm^_odntxm@73q)c9=_r(t$j8o1w=a)(qdiwhv'
ALLOWED_HOSTS = ['127.0.0.1', '0.0.0.0', 'localhost']

CSRF_TRUSTED_ORIGINS = [
    "https://127.0.0.1:8000",
]


SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB', 'django1'),
        'USER': os.environ.get('POSTGRES_USER', 'postgres'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'admin'),
        'HOST': os.environ.get('DB_HOST', 'db'),
        'PORT': '5432',
    }
}

# Для разработки можно добавить отладочные инструменты
