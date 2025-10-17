import os
import sys
import django

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from apps.core.models import Project, ProjectChatMessage, ProjectEntry
from apps.NewsFeed.models import NewsArticle

def add_guest_group():
    guest_account, _ = Group.objects.get_or_create(name="Гостевой аккаунт")
    view_news_perm = Permission.objects.get(codename="view_newsarticle")
    view_projects_perm = Permission.objects.get(codename="view_project")
    view_project_detail_perm = Permission.objects.get(codename="can_view_project_details")
    guest_account.permissions.set([view_news_perm, view_projects_perm, view_project_detail_perm])

def add_authorized_user_group():
    authorized_user, _ = Group.objects.get_or_create(name="Авторизованный пользователь")
    profile_perm = Permission.objects.filter(name__contains="profile")
    view_news_perm = Permission.objects.get(codename="view_newsarticle")
    view_projects_perm = Permission.objects.get(codename="view_project")
    create_project_perm = Permission.objects.get(codename="can_create_projects")
    enter_project_perm = Permission.objects.get(codename="can_enter_projects")
    view_project_detail_perm = Permission.objects.get(codename="can_view_project_details")
    can_add_chat_mes_perm = Permission.objects.get(codename="add_projectchatmessage")
    can_view_chat_mes_perm = Permission.objects.get(codename="view_projectchatmessage")
    can_view_project_entry_perm = Permission.objects.get(codename="view_projectentry")
    can_change_project_entry_perm = Permission.objects.get(codename="change_projectentry")
    authorized_user.permissions.set(profile_perm)
    authorized_user.permissions.add(
        view_news_perm, view_projects_perm, create_project_perm, enter_project_perm,
        view_project_detail_perm, can_add_chat_mes_perm, can_view_chat_mes_perm,
        can_view_project_entry_perm, can_change_project_entry_perm
    )

def add_moderator_group():
    moderator, _ = Group.objects.get_or_create(name="Модератор")
    # Получаем content_type для нужных моделей
    project_ct = ContentType.objects.get_for_model(Project)
    news_ct = ContentType.objects.get_for_model(NewsArticle)
    # Создаём или получаем кастомные разрешения
    can_create_new_news_perm, _ = Permission.objects.get_or_create(
        codename="create_new_news",
        name="Может создавать новости",
        content_type=news_ct
    )
    can_moderate_projects_perm = Permission.objects.get(codename="can_moderate_projects")
    can_get_moderation_functions_perm, _ = Permission.objects.get_or_create(
        codename="can_get_moderation_functions",
        name="Может использовать функции модерации",
        content_type=project_ct
    )
    can_moderate_registration_requests_perm, _ = Permission.objects.get_or_create(
        codename="can_moderate_registration_requests",
        name="Может управлять запросами на регистрацию",
        content_type=project_ct
    )
    view_news_perm = Permission.objects.get(codename="view_newsarticle")
    add_news_perm = Permission.objects.get(codename="add_newsarticle")

    moderator.permissions.set([
        view_news_perm, add_news_perm, can_create_new_news_perm,
        can_moderate_projects_perm, can_get_moderation_functions_perm,
        can_moderate_registration_requests_perm
    ])

if __name__ == "__main__":
    if not Group.objects.filter(name="Гостевой аккаунт").exists():
        add_guest_group()
    if not Group.objects.filter(name="Авторизованный пользователь").exists():
        add_authorized_user_group()
    if not Group.objects.filter(name="Модератор").exists():
        add_moderator_group()
    if Group.objects.all():
        print("Groups created!")
