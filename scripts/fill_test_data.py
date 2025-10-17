import os
import sys
import django

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.core.models import Direction, Skill, EventType


if not EventType.objects.all():
    EventType.objects.create(event_type_name='ВКР')
    EventType.objects.create(event_type_name='Хакатон')
    EventType.objects.create(event_type_name='Конференция')
    EventType.objects.create(event_type_name='Курс')

if not Direction.objects.all():
    Direction.objects.create(direction_name='ИТ')
    Direction.objects.create(direction_name='Физика')
    Direction.objects.create(direction_name='Химия')

