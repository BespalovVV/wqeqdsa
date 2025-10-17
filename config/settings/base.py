import os
from pathlib import Path
from django.core.validators import RegexValidator
from django.contrib import messages


BASE_DIR = Path(__file__).resolve().parent.parent.parent # Корень проекта

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Ваши приложения
    'apps.UserSystem.apps.UsersystemConfig',
    'apps.NewsFeed.apps.NewsfeedConfig',
    'apps.EventCalendar.apps.EventcalendarConfig',
    'apps.core.apps.CoreConfig',
    'apps.MyProfile',
    'formtools',
    # Сторонние приложения
    'crispy_forms',
    'markdownx',
    'crispy_bootstrap5',
    'widget_tweaks',
    'django_cleanup.apps.CleanupConfig',
    'tinymce',
    'taggit',
]

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

TINYMCE_DEFAULT_CONFIG = {
    'height': 1200,  # Уменьшите высоту
    'width': '100%',
    'plugins': [
        'advlist', 'autolink', 'lists', 'link', 'image', 'charmap', 'preview',
        'anchor', 'searchreplace', 'visualblocks', 'code', 'fullscreen',
        'insertdatetime', 'media', 'table', 'help', 'wordcount'
    ],
    'toolbar': 'undo redo | blocks | bold italic forecolor | alignleft aligncenter alignright alignjustify | bullist numlist outdent indent | removeformat | image | help',
    'content_style': 'body { font-family:Helvetica,Arial,sans-serif; font-size:14px }',
    'branding': False,
    'statusbar': False,
    'menubar': False,
    'images_upload_url': '/news/tinymce-upload/',
    'automatic_uploads': True,
    'file_picker_types': 'image',
    'paste_data_images': True,
    'cleanup_on_startup': True,
    'custom_undo_redo_levels': 20,
    'paste_as_text': False,     # Не вставлять как текст
    'paste_auto_cleanup_on_paste': True,  # Автоочистка при вставке
    'object_resizing': False,  # Отключает ручки изменения размера
    'resize_img_proportional': False,  # Отключает пропорциональное изменение размера
    'paste_block_drop': True,  # Блокирует перетаскивание в редактор
    'images_reuse_filename': False,  # Отключает drag & drop изображений
    'convert_urls': False,      # Не конвертировать URL
    'relative_urls': False,     # Использовать абсолютные URL
    'remove_script_host': False, # Не удалять хост из URL
    'document_base_url': 'http://localhost:8000/',  # Базовый URL
    # ... остальные настройки
}

# Настройки django-taggit
TAGGIT_CASE_INSENSITIVE = True



MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'config.middleware.GuestMiddleware',
]

AUTH_USER_MODEL = 'UserSystem.CustomUser'

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'config/templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]


LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Настройки crispy-forms
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = 'bootstrap5'

# Настройки аутентификации
LOGIN_REDIRECT_URL = '/news'
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Форматы дат
DATE_INPUT_FORMATS = [
    # ... ваши форматы дат
]

USE_L10N = False
DATETIME_FORMAT = 'd.m.Y H:i'
DATE_INPUT_FORMATS = ['%d.%m.%Y %H:%M']

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8}
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
    {
        "NAME": "apps.core.validators.CustomPasswordValidator",
    },
]

MESSAGE_TAGS = {
    messages.DEBUG: 'secondary',
    messages.INFO: 'info',
    messages.SUCCESS: 'success',
    messages.WARNING: 'warning',
    messages.ERROR: 'danger',
}