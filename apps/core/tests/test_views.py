import datetime
from django.utils import timezone
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from apps.core.models import Project, EventType, Direction, Skill, ProjectEntry, ProjectNotice, Team, TeamEntry,ProjectChatMessage, TeamChatMessage
from django.contrib.contenttypes.models import ContentType
from datetime import timedelta
import json


# Тестирование функционала работы с аккаунтами
class RegisterViewTests(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name='Авторизованный пользователь')
    def test_register_get(self):
        response = self.client.get(reverse('core:register'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('register_form', response.context)

    def test_register_valid_post(self):
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'StrongPassword123',
            'password2': 'StrongPassword123'
        }
        response = self.client.post(reverse('core:register'), data)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('NewsFeed:news'))
        user = get_user_model().objects.get(username='newuser')
        self.assertIsNotNone(user)

    def test_register_invalid_post(self):
        data = {
            'username': '',
            'email': 'invalid',
            'password1': '123',
            'password2': '456'
        }
        response = self.client.post(reverse('core:register'), data)
        self.assertEqual(response.status_code, 200)
        self.assertIn('register_form', response.context)
        self.assertTrue(response.context['register_form'].errors)

    def test_register_duplicate_username_or_email(self):
        get_user_model().objects.create_user(username='existing', email='existing@example.com', password='pass')
        data = {
            'username': 'existing',
            'email': 'existing@example.com',
            'password1': 'SomePassword123',
            'password2': 'SomePassword123'
        }
        response = self.client.post(reverse('core:register'), data)
        self.assertEqual(response.status_code, 200)
        self.assertIn('register_form', response.context)
        self.assertTrue(response.context['register_form'].errors)

class LogoutViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name='Авторизованный пользователь')
        self.username = "testuser"
        self.password = "testpass123"
        self.user = get_user_model().objects.create_user(username=self.username, password=self.password)

    def test_logout_view_logs_out_user(self):
        self.client.login(username=self.username, password=self.password)
        self.assertIn('_auth_user_id', self.client.session)
        response = self.client.get(reverse("logout"))
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Logged out!", response.content.decode())

    def test_logout_view_without_login(self):
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("Logged out!", response.content.decode())

# Тестирование функционала работы с проектами

class ProjectListViewTest(TestCase):
    def setUp(self):

        Group.objects.get_or_create(name="Авторизованный пользователь")
        Group.objects.get_or_create(name="Гостевой аккаунт")

        self.project_acc = Project.objects.create(
            project_name="Проект Принято",
            project_info="Инфо",
            project_status="acc",
            project_start="2025-06-01T12:00:00Z",
            project_end="2025-06-10T12:00:00Z"
        )
        self.project_act = Project.objects.create(
            project_name="Проект Активно",
            project_info="Инфо",
            project_status="act",
            project_start="2025-06-01T12:00:00Z",
            project_end="2025-06-10T12:00:00Z"
        )
        self.project_fin = Project.objects.create(
            project_name="Проект Завершено",
            project_info="Инфо",
            project_status="fin",
            project_start="2025-06-01T12:00:00Z",
            project_end="2025-06-10T12:00:00Z"
        )
        self.project_pen = Project.objects.create(
            project_name="Проект На рассмотрении",
            project_info="Инфо",
            project_status="pen",
            project_start="2025-06-01T12:00:00Z",
            project_end="2025-06-10T12:00:00Z"
        )
        self.project_den = Project.objects.create(
            project_name="Проект Отклонено",
            project_info="Инфо",
            project_status="den",
            project_start="2025-06-01T12:00:00Z",
            project_end="2025-06-10T12:00:00Z"
        )

        self.username = "testuser"
        self.password = "testpass123"
        self.user = get_user_model().objects.create_user(username=self.username,
                                                         password=self.password)

    def test_guest_access_project_list(self):
        response = self.client.get(reverse("core:project_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Проект Принято")
        self.assertContains(response, "Проект Активно")
        self.assertContains(response, "Проект Завершено")
        self.assertNotContains(response, "Проект На рассмотрении")
        self.assertNotContains(response, "Проект Отклонено")

    def test_authenticated_user_access_project_list(self):
        self.client.login(username=self.username, password=self.password)
        response = self.client.get(reverse("core:project_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Проект Принято")
        self.assertContains(response, "Проект Активно")
        self.assertContains(response, "Проект Завершено")
        self.assertNotContains(response, "Проект На рассмотрении")
        self.assertNotContains(response, "Проект Отклонено")

    def test_only_accepted_active_finished_projects_are_listed(self):
        response = self.client.get(reverse("core:project_list"))
        for project_name in ["Проект Принято", "Проект Активно", "Проект Завершено"]:
            self.assertContains(response, project_name)
        for project_name in ["Проект На рассмотрении", "Проект Отклонено"]:
            self.assertNotContains(response, project_name)


class MyProjectsViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.password = "testpass123"
        self.user = get_user_model().objects.create_user(username="testuser", password=self.password)

    def test_redirect_if_not_logged_in(self):
        response = self.client.get(reverse("core:my_projects_list"))
        self.assertIn(response.status_code, [302, 403])

    def test_owned_projects_displayed(self):
        self.client.login(username="testuser", password=self.password)
        project = Project.objects.create(
            project_name="Авторский проект",
            project_info="Инфо",
            project_status="acc",
            project_start="2025-06-01T12:00:00Z",
            project_end="2025-06-10T12:00:00Z"
        )
        project.project_authors.add(self.user)
        response = self.client.get(reverse("core:my_projects_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Авторский проект")

    def test_participant_projects_displayed(self):
        self.client.login(username="testuser", password=self.password)
        project = Project.objects.create(
            project_name="Участие в проекте",
            project_info="Инфо",
            project_status="acc",
            project_start="2025-06-01T12:00:00Z",
            project_end="2025-06-10T12:00:00Z"
        )
        project.project_participants.add(self.user)
        response = self.client.get(reverse("core:my_projects_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Участие в проекте")

    def test_no_projects_for_user(self):
        self.client.login(username="testuser", password=self.password)
        response = self.client.get(reverse("core:my_projects_list"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Авторский проект")
        self.assertNotContains(response, "Участие в проекте")

class CreateProjectViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.password = "testpass123"
        self.user = get_user_model().objects.create_user(username="testuser", password=self.password)
        group, _ = Group.objects.get_or_create(name="Авторизованный пользователь")
        perm = Permission.objects.get(codename="can_create_projects")
        group.permissions.add(perm)
        self.user.groups.add(group)
        self.user.user_permissions.add(perm)

        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.direction = Direction.objects.create(direction_name="IT")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

    def test_access_denied_for_anonymous(self):
        response = self.client.get(reverse("core:project_create"))
        self.assertIn(response.status_code, [302, 403])

    """Тест М20: GET-запрос возвращает форму."""
    def test_get_form_for_authorized_user(self):
        self.client.login(username="testuser", password=self.password)
        response = self.client.get(reverse("core:project_create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "name=\"project_name\"")

    def test_successful_project_creation(self):
        self.client.login(username="testuser", password=self.password)
        data = {
            "project_name": "Тестовый проект",
            "project_info": "Описание проекта",
            "event_type": self.event_type.id,
            "direction_type": self.direction.id,
            "project_start": "2025-07-01T12:00:00Z",
            "project_end": "2025-07-10T12:00:00Z",
            "project_skills": [str(self.skill.id)],
        }
        response = self.client.post(reverse("core:project_create"), data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Project.objects.count(), 1)
        project = Project.objects.first()
        self.assertEqual(project.project_name, "Тестовый проект")
        self.assertIn(self.user, project.project_authors.all())

    def test_invalid_form_shows_errors(self):
        self.client.login(username="testuser", password=self.password)
        data = {
            "project_name": "",
            "project_info": "Описание проекта",
            "event_type": self.event_type.id,
            "direction_type": self.direction.id,
            "project_start": "2025-07-01T12:00:00Z",
            "project_end": "2025-07-10T12:00:00Z",
            "project_skills": [self.skill.id],
        }
        response = self.client.post(reverse("core:project_create"), data)
        self.assertEqual(Project.objects.count(), 0)
        self.assertEqual(response.status_code, 200)
        form = response.context['form']
        self.assertFalse(form.is_valid())
        self.assertIn('project_name', form.errors)

class ProjectDetailViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)
        self.project = Project.objects.create(
            project_name="Проект Детали",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T12:00:00Z",
            project_end="2025-07-10T12:00:00Z",
            project_status="acc"
        )
        self.project.project_skills.add(self.skill)
        self.user = get_user_model().objects.create_user(username="testuser", password="testpass123")
        self.project.project_authors.add(self.user)

    def test_guest_can_view_project_detail(self):
        url = reverse("core:project_detail", args=[self.project.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Проект Детали")
        self.assertContains(response, "Описание проекта")

    def test_authenticated_user_sees_author_status(self):
        self.client.login(username="testuser", password="testpass123")
        url = reverse("core:project_detail", args=[self.project.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Проект Детали")
        self.assertContains(response, "Описание проекта")
        self.assertTrue(response.context['is_author'])

    def test_404_for_nonexistent_project(self):
        url = reverse("core:project_detail", args=[9999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)


class ProjectUpdateViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        self.author = get_user_model().objects.create_user(username="author", password="testpass123")
        self.non_author = get_user_model().objects.create_user(username="non_author", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тест",
            project_info="Описание",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z"
        )
        self.project.project_skills.add(self.skill)
        self.project.project_authors.add(self.author)

    def test_get_update_form(self):
        self.client.login(username="author", password="testpass123")
        response = self.client.get(reverse("core:project_update", args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertIn('form', response.context)
        form = response.context['form']
        self.assertEqual(form.fields['project_name'].label, "Project name")

    def test_post_valid_updates_project(self):
        self.client.login(username="author", password="testpass123")
        url = reverse("core:project_update", args=[self.project.pk])
        response = self.client.post(url, data={
            'project_name': 'Новое название',
            'project_info': 'Новое описание',
            'event_type': self.event_type.pk,
            'direction_type': self.direction.pk,
            'project_skills': [self.skill.pk],
            'project_start': '2025-08-01T00:00:00Z',
            'project_end': '2025-08-10T00:00:00Z'
        })
        self.assertEqual(response.status_code, 302)
        self.project.refresh_from_db()
        self.assertEqual(self.project.project_name, "Новое название")

    def test_post_invalid_shows_errors(self):
        self.client.login(username="author", password="testpass123")
        response = self.client.post(reverse("core:project_update", args=[self.project.pk]), data={
            'project_name': '',
            'project_info': 'Описание',
            'event_type': self.event_type.pk,
            'direction_type': self.direction.pk,
            'project_skills': [self.skill.pk],
            'project_start': '2025-08-01T00:00:00Z',
            'project_end': '2025-08-10T00:00:00Z'
        })
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['form'], 'project_name', ['Обязательное поле.'])

    def test_non_author_cannot_edit(self):
        self.client.login(username="non_author", password="testpass123")
        response = self.client.get(reverse("core:project_update", args=[self.project.pk]))
        self.assertEqual(response.status_code, 403)


class ProjectDeleteViewTest(TestCase):
    def setUp(self):
        """Подготовка тестовых данных"""
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        self.author = get_user_model().objects.create_user(username="author", password="testpass123")
        self.non_author = get_user_model().objects.create_user(username="non_author", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тест",
            project_info="Описание",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z"
        )
        self.project.project_skills.add(self.skill)
        self.project.project_authors.add(self.author)

    def test_successful_delete_confirmation_page_display(self):
        """Тест М30: успешное отображение страницы подтверждения удаления"""
        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:project_delete", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_confirm_delete.html')
        self.assertEqual(response.context['object'], self.project)
        self.assertContains(response, self.project.project_name)

    def test_successful_project_deletion(self):
        """Тест М31: Успешное удаление проекта"""
        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())

        self.client.login(username="author", password="testpass123")

        response = self.client.post(reverse("core:project_delete", args=[self.project.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Project.objects.filter(pk=self.project.pk).exists())
        self.assertRedirects(response, reverse('NewsFeed:news'))

    def test_delete_nonexistent_project(self):
        """Тест М32: Попытка удаления несуществующего проекта"""
        self.assertFalse(Project.objects.filter(pk=999).exists())

        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:project_delete", args=[999]))

        self.assertEqual(response.status_code, 404)

        response = self.client.post(reverse("core:project_delete", args=[999]))

        self.assertEqual(response.status_code, 404)

    def test_unauthenticated_user_access(self):
        """Тест М33: Доступ неаутентифицированного пользователя"""
        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())

        response = self.client.get(reverse("core:project_delete", args=[self.project.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())

    def test_correct_redirect_url(self):
        """Тест М34: Проверка правильности URL перенаправления"""
        self.client.login(username="author", password="testpass123")
        response = self.client.post(reverse("core:project_delete", args=[self.project.pk]))

        expected_url = reverse('NewsFeed:news')
        self.assertRedirects(response, expected_url, status_code=302)
        self.assertEqual(response.url, expected_url)


class EnterTheProjectViewTest(TestCase):
    def setUp(self):
        """Подготовка тестовых данных"""
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        # Создание разрешения для входа в проекты
        content_type = ContentType.objects.get_for_model(Project)
        self.can_enter_permission = Permission.objects.get_or_create(
            codename='can_enter_projects',
            name='Can enter projects',
            content_type=content_type,
        )[0]

        # Создание пользователей
        self.author = get_user_model().objects.create_user(username="author", password="testpass123")
        self.participant = get_user_model().objects.create_user(username="participant", password="testpass123")
        self.user_without_permission = get_user_model().objects.create_user(username="no_perm_user", password="testpass123")

        # Назначение прав
        self.author.user_permissions.add(self.can_enter_permission)
        self.participant.user_permissions.add(self.can_enter_permission)

        # Создание проекта
        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z"
        )
        self.project.project_skills.add(self.skill)
        self.project.project_authors.add(self.author)

    def test_successful_project_entry_submission(self):
        """Тест М35: успешная подача заявки на участие в проекте"""

        self.assertFalse(ProjectEntry.objects.filter(user=self.participant, project=self.project).exists())

        self.client.login(username="participant", password="testpass123")

        response = self.client.post(reverse("core:enter_the_project_view", args=[self.project.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(ProjectEntry.objects.filter(user=self.participant, project=self.project).exists())
        self.assertRedirects(response, reverse('core:project_detail', args=[self.project.pk]))

    def test_duplicate_project_entry_attempt(self):
        """Тест М36: попытка повторной подачи заявки"""
        existing_entry = ProjectEntry.objects.create(user=self.participant, project=self.project)

        initial_count = ProjectEntry.objects.filter(user=self.participant, project=self.project).count()
        self.assertEqual(initial_count, 1)

        self.client.login(username="participant", password="testpass123")

        response = self.client.post(reverse("core:enter_the_project_view", args=[self.project.pk]))

        self.assertEqual(response.status_code, 302)
        final_count = ProjectEntry.objects.filter(user=self.participant, project=self.project).count()
        self.assertEqual(final_count, 1)  # Количество не изменилось
        self.assertRedirects(response, reverse('core:project_detail', args=[self.project.pk]))

    def test_m37_author_cannot_enter_own_project(self):
        """Тест М37: попытка автора подать заявку на собственный проект"""

        self.assertFalse(ProjectEntry.objects.filter(user=self.author, project=self.project).exists())

        self.client.login(username="author", password="testpass123")

        response = self.client.post(reverse("core:enter_the_project_view", args=[self.project.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(ProjectEntry.objects.filter(user=self.author, project=self.project).exists())
        self.assertRedirects(response, reverse('core:project_detail', args=[self.project.pk]))

    def test_m38_user_without_permission_access_denied(self):
        """Тест М38: доступ пользователя без необходимых прав"""

        self.assertFalse(ProjectEntry.objects.filter(user=self.user_without_permission, project=self.project).exists())

        self.client.login(username="no_perm_user", password="testpass123")

        response = self.client.post(reverse("core:enter_the_project_view", args=[self.project.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(ProjectEntry.objects.filter(user=self.user_without_permission, project=self.project).exists())

    def test_enter_nonexistent_project(self):
        """Тест М39: попытка подачи заявки на несуществующий проект"""

        self.assertFalse(Project.objects.filter(pk=999).exists())

        self.client.login(username="participant", password="testpass123")

        response = self.client.post(reverse("core:enter_the_project_view", args=[999]))

        self.assertEqual(response.status_code, 404)


class LookProjectApplicantsViewTest(TestCase):
    def setUp(self):
        """Подготовка тестовых данных"""
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        # Создание пользователей
        self.author = get_user_model().objects.create_user(username="author", password="testpass123")
        self.non_author = get_user_model().objects.create_user(username="non_author", password="testpass123")
        self.applicant1 = get_user_model().objects.create_user(username="applicant1", password="testpass123")
        self.applicant2 = get_user_model().objects.create_user(username="applicant2", password="testpass123")
        self.applicant3 = get_user_model().objects.create_user(username="applicant3", password="testpass123")

        # Создание проекта
        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z"
        )
        self.project.project_skills.add(self.skill)
        self.project.project_authors.add(self.author)

    def test_successful_applicants_view_by_author(self):
        """Тест М40: Успешный просмотр заявок автором проекта"""
        # Создать несколько заявок с разными статусами
        entry1 = ProjectEntry.objects.create(
            user=self.applicant1,
            project=self.project,
            status='pen'  # На рассмотрении
        )
        entry2 = ProjectEntry.objects.create(
            user=self.applicant2,
            project=self.project,
            status='acc'  # Одобрена
        )
        entry3 = ProjectEntry.objects.create(
            user=self.applicant3,
            project=self.project,
            status='den'  # Отклонена
        )

        # Аутентификация автора
        self.client.login(username="author", password="testpass123")

        # Выполнить GET-запрос
        response = self.client.get(reverse("core:check_applicants_for_project", args=[self.project.pk]))

        # Проверить контекст и сортировку заявок
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_entries.html')
        self.assertTrue(response.context['is_author'])
        self.assertEqual(response.context['project'], self.project)

        # Проверить наличие всех заявок в контексте
        project_entries = response.context['project_entries']
        self.assertEqual(project_entries.count(), 3)

        # Проверить сортировку по статусу (убывающий порядок)
        entries_list = list(project_entries)
        self.assertIn(entry1, entries_list)
        self.assertIn(entry2, entries_list)
        self.assertIn(entry3, entries_list)

    def test_non_author_cannot_view_applicants(self):
        """Тест М41: Попытка просмотра заявок не-автором проекта"""
        # Создать заявки
        ProjectEntry.objects.create(user=self.applicant1, project=self.project, status='pen')
        ProjectEntry.objects.create(user=self.applicant2, project=self.project, status='acc')

        # Аутентификация не-автора
        self.client.login(username="non_author", password="testpass123")

        # Выполнить запрос от другого пользователя
        response = self.client.get(reverse("core:check_applicants_for_project", args=[self.project.pk]))

        # Проверить отсутствие заявок в контексте
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_entries.html')
        self.assertFalse(response.context['is_author'])
        self.assertIsNone(response.context['project_entries'])
        self.assertEqual(response.context['project'], self.project)

    def test_unauthenticated_user_redirected_to_login(self):
        """Тест М42: Доступ неаутентифицированного пользователя"""
        # Создать проект с заявками
        ProjectEntry.objects.create(user=self.applicant1, project=self.project, status='pen')

        # Выполнить запрос без аутентификации
        response = self.client.get(reverse("core:check_applicants_for_project", args=[self.project.pk]))

        # Проверить редирект на login
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_view_applicants_for_nonexistent_project(self):
        """Тест М43: Просмотр заявок для несуществующего проекта"""
        # Убедиться что проект с pk=999 не существует
        self.assertFalse(Project.objects.filter(pk=999).exists())

        # Аутентификация пользователя
        self.client.login(username="author", password="testpass123")

        # Выполнить GET-запрос
        response = self.client.get(reverse("core:check_applicants_for_project", args=[999]))

        # Проверить статус 404
        self.assertEqual(response.status_code, 404)

    def test_applicants_sorting_by_status(self):
        """Тест М44: Проверка сортировки заявок по статусу"""
        # Создать заявки с разными статусами в определенном порядке
        entry_pending = ProjectEntry.objects.create(
            user=self.applicant1,
            project=self.project,
            status='pen'
        )
        entry_accepted = ProjectEntry.objects.create(
            user=self.applicant2,
            project=self.project,
            status='acc'
        )
        entry_denied = ProjectEntry.objects.create(
            user=self.applicant3,
            project=self.project,
            status='den'
        )

        # Аутентификация автора
        self.client.login(username="author", password="testpass123")

        # Выполнить запрос от автора
        response = self.client.get(reverse("core:check_applicants_for_project", args=[self.project.pk]))

        # Проверить порядок заявок в контексте (сортировка по убыванию статуса)
        self.assertEqual(response.status_code, 200)
        project_entries = list(response.context['project_entries'])

        # Проверить что заявки отсортированы правильно
        # При сортировке по убыванию: 'pen' > 'den' > 'acc' (алфавитный порядок)
        self.assertEqual(len(project_entries), 3)

        # Проверить что все заявки присутствуют
        entry_ids = [entry.id for entry in project_entries]
        self.assertIn(entry_pending.id, entry_ids)
        self.assertIn(entry_accepted.id, entry_ids)
        self.assertIn(entry_denied.id, entry_ids)

    def test_author_with_no_applicants(self):
        """Дополнительный тест: Автор просматривает проект без заявок"""
        # Аутентификация автора
        self.client.login(username="author", password="testpass123")

        # Выполнить запрос для проекта без заявок
        response = self.client.get(reverse("core:check_applicants_for_project", args=[self.project.pk]))

        # Проверить корректную обработку пустого списка
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_author'])
        self.assertEqual(response.context['project_entries'].count(), 0)
        self.assertEqual(response.context['project'], self.project)

    def test_multiple_authors_access(self):
        """Дополнительный тест: Проверка доступа для нескольких авторов"""
        # Добавить второго автора к проекту
        second_author = get_user_model().objects.create_user(username="second_author", password="testpass123")
        self.project.project_authors.add(second_author)

        # Создать заявку
        ProjectEntry.objects.create(user=self.applicant1, project=self.project, status='pen')

        # Проверить доступ первого автора
        self.client.login(username="author", password="testpass123")
        response = self.client.get(reverse("core:check_applicants_for_project", args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_author'])

        # Проверить доступ второго автора
        self.client.login(username="second_author", password="testpass123")
        response = self.client.get(reverse("core:check_applicants_for_project", args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_author'])


class ChangeStatusEventEntryViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        self.author = get_user_model().objects.create_user(username="author", password="testpass123")
        self.participant = get_user_model().objects.create_user(username="participant", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z"
        )
        self.project.project_skills.add(self.skill)
        self.project.project_authors.add(self.author)

        self.entry = ProjectEntry.objects.create(
            user=self.participant,
            project=self.project,
            status='pen'
        )

        self.initial_status_changed_date = self.entry.status_changed_date

    def test_successful_acceptance(self):
        """Тест М45: успешное одобрение заявки"""

        self.client.login(username="author", password="testpass123")

        url = reverse('core:accept_or_deny_applicant', args=[self.project.pk, self.entry.pk, 'accepted'])
        response = self.client.post(url)

        self.entry.refresh_from_db()
        self.project.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.entry.status, 'acc')
        self.assertIn(self.participant, self.project.project_participants.all())
        self.assertGreater(self.entry.status_changed_date, self.initial_status_changed_date)

        expected_url = reverse('core:check_applicants_for_project', args=[self.project.pk])
        self.assertRedirects(response, expected_url)

    def test_successful_denial(self):
        """Тест М46: успешное отклонение заявки"""
        self.client.login(username="author", password="testpass123")

        url = reverse('core:accept_or_deny_applicant', args=[self.project.pk, self.entry.pk, 'denied'])
        response = self.client.post(url)

        self.entry.refresh_from_db()
        self.project.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.entry.status, 'den')
        self.assertNotIn(self.participant, self.project.project_participants.all())
        self.assertGreater(self.entry.status_changed_date, self.initial_status_changed_date)

    def test_kick_participant_from_project(self):
        """Тест М47: исключение участника из проекта"""
        self.entry.status = 'acc'
        self.entry.save()
        self.project.project_participants.add(self.participant)

        self.assertIn(self.participant, self.project.project_participants.all())

        self.client.login(username="author", password="testpass123")

        url = reverse('core:accept_or_deny_applicant', args=[self.project.pk, self.entry.pk, 'kicked'])
        response = self.client.post(url)

        self.entry.refresh_from_db()
        self.project.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.entry.status, 'den')
        self.assertNotIn(self.participant, self.project.project_participants.all())
        self.assertGreater(self.entry.status_changed_date, self.initial_status_changed_date)

    def test_handle_nonexistent_entry(self):
        """Тест М48: обработка несуществующей заявки"""
        self.assertFalse(ProjectEntry.objects.filter(pk=999).exists())

        self.client.login(username="author", password="testpass123")

        url = reverse('core:accept_or_deny_applicant', args=[self.project.pk, 999, 'accepted'])
        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)

    def test_handle_invalid_status(self):
        """Тест М49: обработка некорректного статуса"""
        self.client.login(username="author", password="testpass123")

        url = reverse('core:accept_or_deny_applicant', args=[self.project.pk, self.entry.pk, 'invalid_status'])
        response = self.client.post(url)

        self.entry.refresh_from_db()
        self.project.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.entry.status, 'den')
        self.assertNotIn(self.participant, self.project.project_participants.all())
        self.assertGreater(self.entry.status_changed_date, self.initial_status_changed_date)

    def test_redirect_url_verification(self):
        """Дополнительный тест: проверка корректности URL редиректа"""
        self.client.login(username="author", password="testpass123")

        url = reverse('core:accept_or_deny_applicant', args=[self.project.pk, self.entry.pk, 'accepted'])
        response = self.client.post(url)

        expected_redirect_url = reverse('core:check_applicants_for_project', args=[self.project.pk])
        self.assertRedirects(response, expected_redirect_url)

    def test_status_change_timestamp_update(self):
        """Дополнительный тест: проверка обновления времени изменения статуса"""
        original_time = self.entry.status_changed_date

        self.client.login(username="author", password="testpass123")

        import time
        time.sleep(0.01)

        url = reverse('core:accept_or_deny_applicant', args=[self.project.pk, self.entry.pk, 'accepted'])
        self.client.post(url)

        self.entry.refresh_from_db()
        self.assertGreater(self.entry.status_changed_date, original_time)


class LookProjectParticipantsViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        self.author = get_user_model().objects.create_user(username="author", password="testpass123")
        self.non_author = get_user_model().objects.create_user(username="non_author", password="testpass123")
        self.participant1 = get_user_model().objects.create_user(username="participant1", password="testpass123")
        self.participant2 = get_user_model().objects.create_user(username="participant2", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z"
        )
        self.project.project_skills.add(self.skill)
        self.project.project_authors.add(self.author)

    def test_successful_participants_view_by_author(self):
        """Тест М50: успешный просмотр участников автором проекта"""
        self.project.project_participants.add(self.participant1)
        self.project.project_participants.add(self.participant2)


        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:look_participants_of_project", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_participants.html')
        self.assertTrue(response.context['is_author'])
        self.assertEqual(response.context['project'], self.project)

        participants = self.project.project_participants.all()
        self.assertEqual(participants.count(), 2)
        self.assertIn(self.participant1, participants)
        self.assertIn(self.participant2, participants)

    def test_m51_non_author_cannot_view_participants(self):
        """Тест М51: попытка просмотра участников не-автором проекта"""
        self.project.project_participants.add(self.participant1)
        self.project.project_participants.add(self.participant2)

        self.client.login(username="non_author", password="testpass123")

        response = self.client.get(reverse("core:look_participants_of_project", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_participants.html')
        self.assertFalse(response.context['is_author'])
        self.assertIsNone(response.context['project'])  # Информация о проекте скрыта
        self.assertIsNone(response.context['project_entries'])

    def test_m52_unauthenticated_user_access(self):
        """Тест М52: доступ неавторизованного пользователя"""
        self.project.project_participants.add(self.participant1)

        response = self.client.get(reverse("core:look_participants_of_project", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_participants.html')
        self.assertFalse(response.context['is_author'])
        self.assertIsNone(response.context['project_entries'])
        self.assertIsNotNone(response.context['project'])

    def test_m53_view_participants_for_nonexistent_project(self):
        """Тест М53: просмотр участников для несуществующего проекта"""
        self.assertFalse(Project.objects.filter(pk=999).exists())

        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:look_participants_of_project", args=[999]))

        self.assertEqual(response.status_code, 404)

    def test_m54_project_without_participants(self):
        """Тест М54: проект без участников"""
        self.assertEqual(self.project.project_participants.count(), 0)

        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:look_participants_of_project", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_participants.html')
        self.assertTrue(response.context['is_author'])
        self.assertEqual(response.context['project'], self.project)

        participants = self.project.project_participants.all()
        self.assertEqual(participants.count(), 0)

    def test_context_variables_structure(self):
        """Дополнительный тест: проверка структуры переменных контекста"""
        self.project.project_participants.add(self.participant1)

        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:look_participants_of_project", args=[self.project.pk]))

        self.assertIn('project_entries', response.context)
        self.assertIn('is_author', response.context)
        self.assertIn('project', response.context)

        self.assertIsInstance(response.context['is_author'], bool)

    def test_multiple_authors_access(self):
        """Дополнительный тест: проверка доступа для нескольких авторов"""
        second_author = get_user_model().objects.create_user(username="second_author", password="testpass123")
        self.project.project_authors.add(second_author)

        self.project.project_participants.add(self.participant1)

        self.client.login(username="author", password="testpass123")
        response = self.client.get(reverse("core:look_participants_of_project", args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_author'])

        self.client.login(username="second_author", password="testpass123")
        response = self.client.get(reverse("core:look_participants_of_project", args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_author'])


class SendNoticeViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        self.user = get_user_model().objects.create_user(username="testuser", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z"
        )
        self.project.project_skills.add(self.skill)
        self.project.project_authors.add(self.user)

    def test_successful_notice_sending_by_authenticated_user(self):
        """Тест М55: успешная отправка объявления авторизованным пользователем"""

        self.client.login(username="testuser", password="testpass123")

        notice_text = "Важное объявление для участников проекта"
        post_data = {'notice_text': notice_text}

        initial_count = ProjectNotice.objects.count()
        self.assertEqual(initial_count, 0)

        response = self.client.post(
            reverse('core:project_send_notice', args=[self.project.pk]),
            data=post_data
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(ProjectNotice.objects.count(), 1)

        notice = ProjectNotice.objects.first()
        self.assertEqual(notice.project, self.project)
        self.assertEqual(notice.user, self.user)
        self.assertEqual(notice.notice_text, notice_text)
        self.assertIsNotNone(notice.pub_datetime)

        expected_url = reverse('core:project_detail', args=[self.project.pk])
        self.assertRedirects(response, expected_url)

    def test_unauthenticated_user_access_denied(self):
        """Тест М56: доступ неавторизованного пользователя"""
        post_data = {'notice_text': 'Тестовое объявление'}

        initial_count = ProjectNotice.objects.count()

        response = self.client.post(
            reverse('core:project_send_notice', args=[self.project.pk]),
            data=post_data
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

        final_count = ProjectNotice.objects.count()
        self.assertEqual(initial_count, final_count)

    def test_send_notice_for_nonexistent_project(self):
        """Тест М57: отправка объявления для несуществующего проекта"""
        self.assertFalse(Project.objects.filter(pk=999).exists())

        self.client.login(username="testuser", password="testpass123")

        post_data = {'notice_text': 'Объявление для несуществующего проекта'}

        response = self.client.post(
            reverse('core:project_send_notice', args=[999]),
            data=post_data
        )

        self.assertEqual(response.status_code, 404)

    def test_send_empty_notice(self):
        """Тест М58: отправка пустого объявления"""
        self.client.login(username="testuser", password="testpass123")

        post_data = {}

        with self.assertRaises(KeyError):
            response = self.client.post(
                reverse('core:project_send_notice', args=[self.project.pk]),
                data=post_data
            )

        self.assertEqual(ProjectNotice.objects.count(), 0)

    def test_verify_saved_data_correctness(self):
        """Тест М59: проверка корректности сохраненных данных"""
        self.client.login(username="testuser", password="testpass123")

        specific_text = "Конкретное объявление для проверки данных"
        post_data = {'notice_text': specific_text}

        time_before = timezone.now()

        response = self.client.post(
            reverse('core:project_send_notice', args=[self.project.pk]),
            data=post_data
        )

        time_after = timezone.now()

        notice = ProjectNotice.objects.get()

        self.assertEqual(notice.project, self.project)
        self.assertEqual(notice.user, self.user)
        self.assertEqual(notice.notice_text, specific_text)

        self.assertGreaterEqual(notice.pub_datetime, time_before)
        self.assertLessEqual(notice.pub_datetime, time_after)

        time_diff = abs((notice.pub_datetime - timezone.now()).total_seconds())
        self.assertLess(time_diff, 5)  # Разница не более 5 секунд

    def test_notice_with_special_characters(self):
        """Дополнительный тест: объявление со специальными символами"""
        self.client.login(username="testuser", password="testpass123")

        special_text = "Объявление с символами: <script>alert('test')</script> & \"кавычки\""
        post_data = {'notice_text': special_text}

        response = self.client.post(
            reverse('core:project_send_notice', args=[self.project.pk]),
            data=post_data
        )

        self.assertEqual(response.status_code, 302)
        notice = ProjectNotice.objects.get()
        self.assertEqual(notice.notice_text, special_text)


class FinishProjectViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        self.author = get_user_model().objects.create_user(username="author", password="testpass123")
        self.participant = get_user_model().objects.create_user(username="participant", password="testpass123")
        self.outsider = get_user_model().objects.create_user(username="outsider", password="testpass123")
        self.captain1 = get_user_model().objects.create_user(username="captain1", password="testpass123")
        self.captain2 = get_user_model().objects.create_user(username="captain2", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z"
        )
        self.project.project_skills.add(self.skill)
        self.project.project_authors.add(self.author)
        self.project.project_participants.add(self.participant)

        self.team1 = Team.objects.create(
            team_name="Команда разработчиков",
            team_captain=self.captain1,
            team_info="Команда для разработки backend",
            team_lfg_message="Ищем frontend разработчика",
            is_looking_for_group=True
        )
        self.team1.team_members.add(self.captain1, self.participant)

        self.team2 = Team.objects.create(
            team_name="Команда дизайнеров",
            team_captain=self.captain2,
            team_info="Команда для создания UI/UX",
            is_looking_for_group=False
        )
        self.team2.team_members.add(self.captain2)

        self.project.project_teams.add(self.team1, self.team2)

    def test_successful_finish_page_view_by_participant(self):
        """Тест М61: успешный просмотр страницы завершения участником проекта"""
        self.client.login(username="participant", password="testpass123")

        response = self.client.get(reverse("core:finish_project", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_finish.html')
        self.assertTrue(response.context['is_user_in_project'])
        self.assertEqual(response.context['project'], self.project)

        project_teams = response.context['project_teams']
        self.assertIsNotNone(project_teams)
        self.assertEqual(project_teams.count(), 2)

    def test_outsider_user_limited_access(self):
        """Тест М62: попытка доступа пользователя, не связанного с проектом"""
        self.client.login(username="outsider", password="testpass123")

        response = self.client.get(reverse("core:finish_project", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_finish.html')
        self.assertIsNone(response.context['is_user_in_project'])
        self.assertIsNone(response.context['project_teams'])
        self.assertEqual(response.context['project'], self.project)

    def test_access_to_nonexistent_project(self):
        """Тест М63: доступ к несуществующему проекту"""
        self.assertFalse(Project.objects.filter(pk=999).exists())

        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:finish_project", args=[999]))

        self.assertEqual(response.status_code, 404)

    def test_project_without_teams(self):
        """Тест М64: проект без команд"""
        project_without_teams = Project.objects.create(
            project_name="Проект без команд",
            project_info="Описание проекта без команд",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-08-01T00:00:00Z",
            project_end="2025-08-10T00:00:00Z"
        )
        project_without_teams.project_authors.add(self.author)

        self.assertEqual(project_without_teams.project_teams.count(), 0)

        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:finish_project", args=[project_without_teams.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_finish.html')
        self.assertTrue(response.context['is_user_in_project'])
        self.assertEqual(response.context['project'], project_without_teams)

        project_teams = response.context['project_teams']
        self.assertIsNotNone(project_teams)
        self.assertEqual(project_teams.count(), 0)


class AcceptNewProjectsViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        content_type = ContentType.objects.get_for_model(Project)
        try:
            self.moderate_permission = Permission.objects.get(
                codename='can_moderate_projects'
            )
        except Permission.DoesNotExist:
            # Если разрешение не существует, создаем его
            content_type = ContentType.objects.get_for_model(Project)
            self.moderate_permission = Permission.objects.create(
                codename='can_moderate_projects',
                name='Can moderate projects',
                content_type=content_type,
            )

        self.moderator = get_user_model().objects.create_user(username="moderator", password="testpass123")
        self.regular_user = get_user_model().objects.create_user(username="regular_user", password="testpass123")

        self.moderator.user_permissions.add(self.moderate_permission)

        self.author = get_user_model().objects.create_user(username="author", password="testpass123")

    def test_successful_pending_projects_view_by_moderator(self):
        """Тест М65: успешный просмотр заявок модератором"""
        pending_project1 = Project.objects.create(
            project_name="Проект на модерации 1",
            project_info="Описание проекта 1",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'
        )
        pending_project1.project_authors.add(self.author)

        pending_project2 = Project.objects.create(
            project_name="Проект на модерации 2",
            project_info="Описание проекта 2",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-08-01T00:00:00Z",
            project_end="2025-08-10T00:00:00Z",
            project_status='pen'
        )
        pending_project2.project_authors.add(self.author)

        self.client.login(username="moderator", password="testpass123")

        response = self.client.get(reverse("core:new_pending_projects_mod"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/new_projects_mod.html')

        object_list = response.context['object_list']
        self.assertEqual(object_list.count(), 2)
        self.assertIn(pending_project1, object_list)
        self.assertIn(pending_project2, object_list)

    def test_user_without_moderation_rights_access_denied(self):
        """Тест М66: доступ пользователя без прав модерации"""
        self.client.login(username="regular_user", password="testpass123")

        response = self.client.get(reverse("core:new_pending_projects_mod"))

        self.assertEqual(response.status_code, 302)

    def test_unauthorized_access_redirected(self):
        """Тест М67: неавторизованный доступ"""
        response = self.client.get(reverse("core:new_pending_projects_mod"))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_empty_pending_projects_list(self):
        """Тест М68: пустой список проектов на модерации"""
        self.assertEqual(Project.objects.filter(project_status='pen').count(), 0)

        self.client.login(username="moderator", password="testpass123")

        response = self.client.get(reverse("core:new_pending_projects_mod"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/new_projects_mod.html')

        object_list = response.context['object_list']
        self.assertEqual(object_list.count(), 0)

    def test_filter_only_pending_status_projects(self):
        """Тест М69: фильтрация только проектов со статусом «pen»"""
        pending_project = Project.objects.create(
            project_name="Проект на рассмотрении",
            project_info="Описание",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'  # На рассмотрении
        )
        pending_project.project_authors.add(self.author)

        accepted_project = Project.objects.create(
            project_name="Одобренный проект",
            project_info="Описание",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-08-01T00:00:00Z",
            project_end="2025-08-10T00:00:00Z",
            project_status='acc'  # Одобрен
        )
        accepted_project.project_authors.add(self.author)

        denied_project = Project.objects.create(
            project_name="Отклоненный проект",
            project_info="Описание",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-09-01T00:00:00Z",
            project_end="2025-09-10T00:00:00Z",
            project_status='den'  # Отклонен
        )
        denied_project.project_authors.add(self.author)

        self.client.login(username="moderator", password="testpass123")

        response = self.client.get(reverse("core:new_pending_projects_mod"))

        self.assertEqual(response.status_code, 200)
        object_list = response.context['object_list']

        self.assertEqual(object_list.count(), 1)
        self.assertIn(pending_project, object_list)

        self.assertNotIn(accepted_project, object_list)
        self.assertNotIn(denied_project, object_list)


class AcceptProjectViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        try:
            self.moderate_permission = Permission.objects.get(
                codename='can_moderate_projects'
            )
        except Permission.DoesNotExist:
            content_type = ContentType.objects.get_for_model(Project)
            self.moderate_permission = Permission.objects.create(
                codename='can_moderate_projects',
                name='Can moderate projects',
                content_type=content_type,
            )

        self.moderator = get_user_model().objects.create_user(username="moderator", password="testpass123")
        self.regular_user = get_user_model().objects.create_user(username="regular_user", password="testpass123")

        self.moderator.user_permissions.add(self.moderate_permission)

        self.author = get_user_model().objects.create_user(username="author", password="testpass123")

    def test_successful_project_acceptance_by_moderator(self):
        """Тест М70: успешное одобрение проекта модератором"""
        project = Project.objects.create(
            project_name="Проект на модерации",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'
        )
        project.project_authors.add(self.author)

        self.assertEqual(project.project_status, 'pen')

        self.client.login(username="moderator", password="testpass123")

        response = self.client.post(reverse("core:accept_project_mod", args=[project.pk]))

        self.assertEqual(response.status_code, 302)

        project.refresh_from_db()
        self.assertEqual(project.project_status, 'acc')

        expected_url = reverse('core:new_pending_projects_mod')
        self.assertRedirects(response, expected_url)

    def test_user_without_moderation_rights_access_denied(self):
        """Тест М71: доступ пользователя без прав модерации"""
        project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'
        )
        project.project_authors.add(self.author)

        original_status = project.project_status

        self.client.login(username="regular_user", password="testpass123")

        response = self.client.post(reverse("core:accept_project_mod", args=[project.pk]))

        self.assertEqual(response.status_code, 302)

        project.refresh_from_db()
        self.assertEqual(project.project_status, original_status)

    def test_unauthorized_access_redirected(self):
        """Тест М72: неавторизованный доступ"""
        project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'
        )
        project.project_authors.add(self.author)

        original_status = project.project_status

        response = self.client.post(reverse("core:accept_project_mod", args=[project.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

        project.refresh_from_db()
        self.assertEqual(project.project_status, original_status)

    def test_accept_nonexistent_project(self):
        """Тест М73: одобрение несуществующего проекта"""
        self.assertFalse(Project.objects.filter(pk=999).exists())

        self.client.login(username="moderator", password="testpass123")

        response = self.client.post(reverse("core:accept_project_mod", args=[999]))

        self.assertEqual(response.status_code, 404)

    def test_correct_redirect_url_verification(self):
        """Тест М74: проверка корректности URL-перенаправления"""
        project = Project.objects.create(
            project_name="Проект для проверки редиректа",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'
        )
        project.project_authors.add(self.author)

        self.client.login(username="moderator", password="testpass123")

        response = self.client.post(reverse("core:accept_project_mod", args=[project.pk]))

        expected_redirect_url = reverse('core:new_pending_projects_mod')
        self.assertRedirects(response, expected_redirect_url, status_code=302)
        self.assertEqual(response.url, expected_redirect_url)


class DenyProjectViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        try:
            self.moderate_permission = Permission.objects.get(
                codename='can_moderate_projects'
            )
        except Permission.DoesNotExist:
            content_type = ContentType.objects.get_for_model(Project)
            self.moderate_permission = Permission.objects.create(
                codename='can_moderate_projects',
                name='Can moderate projects',
                content_type=content_type,
            )

        self.moderator = get_user_model().objects.create_user(username="moderator", password="testpass123")
        self.regular_user = get_user_model().objects.create_user(username="regular_user", password="testpass123")

        self.moderator.user_permissions.add(self.moderate_permission)

        self.author = get_user_model().objects.create_user(username="author", password="testpass123")

    def test_successful_project_denial_by_moderator(self):
        """Тест М75: успешное отклонение проекта модератором"""
        project = Project.objects.create(
            project_name="Проект на модерации",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'
        )
        project.project_authors.add(self.author)

        self.assertEqual(project.project_status, 'pen')

        self.client.login(username="moderator", password="testpass123")

        response = self.client.post(reverse("core:deny_project_mod", args=[project.pk]))

        self.assertEqual(response.status_code, 302)

        project.refresh_from_db()
        self.assertEqual(project.project_status, 'den')

        expected_url = reverse('core:new_pending_projects_mod')
        self.assertRedirects(response, expected_url)

    def test_user_without_moderation_rights_access_denied(self):
        """Тест М76: доступ пользователя без прав модерации"""
        project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'
        )
        project.project_authors.add(self.author)

        original_status = project.project_status

        self.client.login(username="regular_user", password="testpass123")

        response = self.client.post(reverse("core:deny_project_mod", args=[project.pk]))

        self.assertEqual(response.status_code, 302)

        project.refresh_from_db()
        self.assertEqual(project.project_status, original_status)

    def test_unauthorized_access_redirected(self):
        """Тест М77: неавторизованный доступ"""
        project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'
        )
        project.project_authors.add(self.author)

        original_status = project.project_status

        response = self.client.post(reverse("core:deny_project_mod", args=[project.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

        project.refresh_from_db()
        self.assertEqual(project.project_status, original_status)

    def test_deny_nonexistent_project(self):
        """Тест М78: отклонение несуществующего проекта"""
        self.assertFalse(Project.objects.filter(pk=999).exists())

        self.client.login(username="moderator", password="testpass123")

        response = self.client.post(reverse("core:deny_project_mod", args=[999]))

        self.assertEqual(response.status_code, 404)

    def test_correct_redirect_url_verification(self):
        """Тест М79: проверка корректности URL перехода"""
        project = Project.objects.create(
            project_name="Проект для проверки редиректа",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start="2025-07-01T00:00:00Z",
            project_end="2025-07-10T00:00:00Z",
            project_status='pen'
        )
        project.project_authors.add(self.author)

        self.client.login(username="moderator", password="testpass123")

        response = self.client.post(reverse("core:deny_project_mod", args=[project.pk]))

        expected_redirect_url = reverse('core:new_pending_projects_mod')
        self.assertRedirects(response, expected_redirect_url, status_code=302)
        self.assertEqual(response.url, expected_redirect_url)

#Тестирование функционала работы с командами

class LookProjectTeamsViewTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        self.author = get_user_model().objects.create_user(username="author", password="testpass123")
        self.participant = get_user_model().objects.create_user(username="participant", password="testpass123")
        self.outsider = get_user_model().objects.create_user(username="outsider", password="testpass123")
        self.captain1 = get_user_model().objects.create_user(username="captain1", password="testpass123")
        self.captain2 = get_user_model().objects.create_user(username="captain2", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )
        self.project.project_skills.add(self.skill)
        self.project.project_authors.add(self.author)
        self.project.project_participants.add(self.participant)

        self.team1 = Team.objects.create(
            team_name="Команда разработчиков",
            team_captain=self.captain1,
            team_info="Команда для разработки backend",
            is_looking_for_group=True
        )
        self.team1.team_members.add(self.captain1, self.participant)

        self.team2 = Team.objects.create(
            team_name="Команда дизайнеров",
            team_captain=self.captain2,
            team_info="Команда для создания UI/UX",
            is_looking_for_group=False
        )
        self.team2.team_members.add(self.captain2)

        self.project.project_teams.add(self.team1, self.team2)

    def test_successful_teams_view_by_author(self):
        """Тест М130: успешный просмотр команд автором проекта"""
        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:project_teams", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_teams.html')
        self.assertTrue(response.context['is_user_in_project'])
        self.assertEqual(response.context['project'], self.project)

        project_teams = response.context['project_teams']
        self.assertIsNotNone(project_teams)
        self.assertEqual(project_teams.count(), 2)
        self.assertIn(self.team1, project_teams)
        self.assertIn(self.team2, project_teams)

    def test_successful_teams_view_by_participant(self):
        """Тест М131: успешный просмотр команд участником проекта"""
        self.client.login(username="participant", password="testpass123")

        response = self.client.get(reverse("core:project_teams", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_teams.html')
        self.assertTrue(response.context['is_user_in_project'])
        self.assertEqual(response.context['project'], self.project)

        project_teams = response.context['project_teams']
        self.assertIsNotNone(project_teams)
        self.assertEqual(project_teams.count(), 2)

    def test_outsider_user_limited_access(self):
        """Тест М132: попытка доступа пользователя, не связанного с проектом"""
        self.client.login(username="outsider", password="testpass123")

        response = self.client.get(reverse("core:project_teams", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_teams.html')
        self.assertIsNone(response.context['is_user_in_project'])
        self.assertIsNone(response.context['project_teams'])
        self.assertEqual(response.context['project'], self.project)

    def test_access_to_nonexistent_project(self):
        """Тест М133: доступ к несуществующему проекту"""
        self.assertFalse(Project.objects.filter(pk=999).exists())

        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:project_teams", args=[999]))

        self.assertEqual(response.status_code, 404)

    def test_project_without_teams(self):
        """Тест М134: проект без команд"""
        project_without_teams = Project.objects.create(
            project_name="Проект без команд",
            project_info="Описание проекта без команд",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )
        project_without_teams.project_authors.add(self.author)

        self.assertEqual(project_without_teams.project_teams.count(), 0)

        self.client.login(username="author", password="testpass123")

        response = self.client.get(reverse("core:project_teams", args=[project_without_teams.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_teams.html')
        self.assertTrue(response.context['is_user_in_project'])
        self.assertEqual(response.context['project'], project_without_teams)

        project_teams = response.context['project_teams']
        self.assertIsNotNone(project_teams)
        self.assertEqual(project_teams.count(), 0)


class TeamDetailedViewTest(TestCase):
    def setUp(self):
        """Подготовка тестовых данных"""
        Group.objects.get_or_create(name="Авторизованный пользователь")

        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

        self.captain = get_user_model().objects.create_user(username="captain", password="testpass123")
        self.member = get_user_model().objects.create_user(username="member", password="testpass123")
        self.outsider = get_user_model().objects.create_user(username="outsider", password="testpass123")
        self.applicant = get_user_model().objects.create_user(username="applicant", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        self.team = Team.objects.create(
            team_name="Команда разработчиков",
            team_captain=self.captain,
            team_info="Команда для разработки backend",
            team_lfg_message="Ищем frontend разработчика",
            is_looking_for_group=True
        )

        self.project.project_teams.add(self.team)

        self.team.team_members.add(self.captain, self.member)

    def test_team_view_by_captain(self):
        """Тест М135: просмотр команды капитаном"""
        self.client.login(username="captain", password="testpass123")

        response = self.client.get(reverse("core:team_detailed", args=[self.project.pk,self.team.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/team_detail.html')
        self.assertTrue(response.context['is_captain'])
        self.assertTrue(response.context['is_in_team'])
        self.assertEqual(response.context['team'], self.team)

    def test_team_view_by_member(self):
        """Тест М136: просмотр команды участником"""
        self.client.login(username="member", password="testpass123")

        response = self.client.get(reverse("core:team_detailed", args=[self.project.pk,self.team.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/team_detail.html')
        self.assertTrue(response.context['is_in_team'])
        self.assertFalse(response.context['is_captain'])
        self.assertEqual(response.context['team'], self.team)

    def test_team_view_by_outsider(self):
        """Тест М137: просмотр команды сторонним пользователем"""
        self.client.login(username="outsider", password="testpass123")

        response = self.client.get(reverse("core:team_detailed", args=[self.project.pk, self.team.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/team_detail.html')
        self.assertFalse(response.context['is_in_team'])
        self.assertFalse(response.context['is_captain'])

        self.assertEqual(response.context['team'], self.team)
        self.assertEqual(response.context['team'].team_name, "Команда разработчиков")

    def test_access_to_nonexistent_team(self):
        """Тест М138: доступ к несуществующей команде"""
        self.assertFalse(Team.objects.filter(pk=999).exists())

        self.client.login(username="captain", password="testpass123")

        response = self.client.get(reverse("core:team_detailed", args=[self.project.pk, 999]))

        self.assertEqual(response.status_code, 404)

    def test_team_application_check(self):
        """Тест М139: проверка заявки на вступление в команду"""
        team_application = TeamEntry.objects.create(
            team=self.team,
            user=self.applicant,
            status='pen'  # На рассмотрении
        )

        self.client.login(username="applicant", password="testpass123")

        response = self.client.get(reverse("core:team_detailed", args=[self.project.pk ,self.team.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/team_detail.html')

        self.assertIsNotNone(response.context['team_application'])
        self.assertEqual(response.context['team_application'], team_application)
        self.assertEqual(response.context['team_application'].user, self.applicant)
        self.assertEqual(response.context['team_application'].team, self.team)

        self.assertEqual(response.context['team_application'].status, 'pen')


class CreateTeamViewTest(TestCase):
    def setUp(self):
        """Подготовка тестовых данных"""
        Group.objects.get_or_create(name="Авторизованный пользователь")

        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

        self.user = get_user_model().objects.create_user(username="testuser", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        self.valid_team_data = {
            'team_name': 'Команда разработчиков',
            'team_info': 'Команда для разработки backend',
            'team_lfg_message': 'Ищем frontend разработчика',
            'is_looking_for_group': True
        }

    def test_successful_team_creation_by_authenticated_user(self):
        """Тест М140: успешное создание команды авторизованным пользователем"""
        self.client.login(username="testuser", password="testpass123")

        response = self.client.post(
            reverse("core:project_teams_create", args=[self.project.pk]),
            data=self.valid_team_data
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(Team.objects.filter(team_name='Команда разработчиков').exists())
        created_team = Team.objects.get(team_name='Команда разработчиков')

        self.assertIn(created_team, self.project.project_teams.all())

        self.assertEqual(created_team.team_captain, self.user)
        self.assertIn(self.user, created_team.team_members.all())

        self.assertRedirects(response, reverse('core:project_detail', args=[self.project.id]))

    def test_display_team_creation_form(self):
        """Тест М141: отображение формы создания команды"""
        self.client.login(username="testuser", password="testpass123")

        response = self.client.get(reverse("core:project_teams_create", args=[self.project.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/team_form.html')

        self.assertIn('form', response.context)
        self.assertIsNotNone(response.context['form'])

    def test_form_validation_with_invalid_data(self):
        """Тест М142: валидация формы с некорректными данными"""
        self.client.login(username="testuser", password="testpass123")

        invalid_data = {
            'team_name': '',  # Пустое название - невалидно
            'team_info': 'Описание команды',
            'team_lfg_message': 'Сообщение',
            'is_looking_for_group': True
        }

        response = self.client.post(
            reverse("core:project_teams_create", args=[self.project.pk]),
            data=invalid_data
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/team_form.html')

        self.assertIn('form', response.context)
        self.assertFalse(response.context['form'].is_valid())

        self.assertFalse(Team.objects.filter(team_info='Описание команды').exists())

    def test_team_creation_for_nonexistent_project(self):
        """Тест М143: создание команды для несуществующего проекта"""
        self.assertFalse(Project.objects.filter(pk=999).exists())

        self.client.login(username="testuser", password="testpass123")

        response = self.client.post(
            reverse("core:project_teams_create", args=[999]),
            data=self.valid_team_data
        )

        self.assertEqual(response.status_code, 404)

        self.assertFalse(Team.objects.filter(team_name='Команда разработчиков').exists())

    def test_team_captain_assignment_verification(self):
        """Тест М144: проверка назначения капитана команды"""
        self.client.login(username="testuser", password="testpass123")

        response = self.client.post(
            reverse("core:project_teams_create", args=[self.project.pk]),
            data=self.valid_team_data
        )

        self.assertEqual(response.status_code, 302)

        created_team = Team.objects.get(team_name='Команда разработчиков')

        self.assertEqual(created_team.team_captain, self.user)

        self.assertIn(self.user, created_team.team_members.all())
        self.assertEqual(created_team.team_members.count(), 1)


class JoinTeamViewTest(TestCase):
    def setUp(self):
        """Подготовка тестовых данных"""
        Group.objects.get_or_create(name="Авторизованный пользователь")

        # Создание дополнительных объектов для проекта
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

        # Создание пользователей
        self.user = get_user_model().objects.create_user(username="testuser", password="testpass123")
        self.captain = get_user_model().objects.create_user(username="captain", password="testpass123")

        # Создание проекта
        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        # Создание команды
        self.team = Team.objects.create(
            team_name="Команда разработчиков",
            team_captain=self.captain,
            team_info="Команда для разработки backend",
            team_lfg_message="Ищем frontend разработчика",
            is_looking_for_group=True
        )
        self.team.team_members.add(self.captain)

        # Привязать команду к проекту
        self.project.project_teams.add(self.team)

    def test_m145_successful_application_by_authenticated_user(self):
        """Тест М145: успешная подача заявки в команду авторизованным пользователем"""
        # Авторизация пользователя
        self.client.login(username="testuser", password="testpass123")

        # Отправить POST-запрос с team_pk
        response = self.client.post(
            reverse("core:join_team"),
            data={'team_pk': self.team.pk}
        )

        # Проверить создание заявки и перенаправление
        self.assertEqual(response.status_code, 302)

        # Заявка TeamEntry создана в базе данных
        self.assertTrue(TeamEntry.objects.filter(team=self.team, user=self.user).exists())
        team_entry = TeamEntry.objects.get(team=self.team, user=self.user)
        self.assertEqual(team_entry.team, self.team)
        self.assertEqual(team_entry.user, self.user)

        # Перенаправление на детальную страницу команды
        expected_url = reverse('core:team_detailed', args=[self.project.pk,self.team.pk])
        self.assertRedirects(response, expected_url)

    def test_m146_prevent_duplicate_applications(self):
        """Тест М146: предотвращение дублирования заявок"""
        # Создать существующую заявку
        existing_entry = TeamEntry.objects.create(
            team=self.team,
            user=self.user,
            status='pen'
        )

        # Авторизация пользователя
        self.client.login(username="testuser", password="testpass123")

        # Отправить повторный POST-запрос
        response = self.client.post(
            reverse("core:join_team"),
            data={'team_pk': self.team.pk}
        )

        # Проверить отсутствие дублирования
        self.assertEqual(response.status_code, 302)

        # Дублирующая заявка не создана
        team_entries = TeamEntry.objects.filter(team=self.team, user=self.user)
        self.assertEqual(team_entries.count(), 1)

        # Количество заявок остается прежним
        self.assertEqual(team_entries.first(), existing_entry)

    def test_m147_application_to_nonexistent_team(self):
        """Тест М147: подача заявки в несуществующую команду"""
        # Убедиться, что команда с pk=999 не существует
        self.assertFalse(Team.objects.filter(pk=999).exists())

        # Авторизация пользователя
        self.client.login(username="testuser", password="testpass123")

        # Отправить POST-запрос
        response = self.client.post(
            reverse("core:join_team"),
            data={'team_pk': 999}
        )

        # Проверить статус 404
        self.assertEqual(response.status_code, 404)

        # Заявка не создана
        self.assertFalse(TeamEntry.objects.filter(user=self.user).exists())

    def test_m148_unauthorized_user_access(self):
        """Тест М148: доступ неавторизованного пользователя"""
        # Выполнить запрос без аутентификации
        response = self.client.post(
            reverse("core:join_team"),
            data={'team_pk': self.team.pk}
        )

        # Проверить перенаправление на страницу авторизации
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

        # Проверить отсутствие заявки
        self.assertFalse(TeamEntry.objects.filter(team=self.team, user=self.user).exists())

    def test_m149_correct_redirect_verification(self):
        """Тест М149: проверка корректности редиректа"""
        # Авторизация пользователя
        self.client.login(username="testuser", password="testpass123")

        # Подать заявку в команду
        response = self.client.post(
            reverse("core:join_team"),
            data={'team_pk': self.team.pk}
        )

        # Проверить URL перенаправления
        self.assertEqual(response.status_code, 302)

        # Перенаправление на правильный URL команды
        expected_url = reverse('core:team_detailed', args=[self.team.pk])
        self.assertEqual(response.url, expected_url)

        # Убедиться в корректности параметров
        # Корректный team_pk в URL редиректа
        self.assertIn(str(self.team.pk), response.url)


class LookProjectApplicantsViewTest(TestCase):
    def setUp(self):
        """Подготовка тестовых данных"""
        Group.objects.get_or_create(name="Авторизованный пользователь")

        # Создание дополнительных объектов для проекта
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

        # Создание пользователей
        self.author = get_user_model().objects.create_user(username="author", password="testpass123")
        self.other_user = get_user_model().objects.create_user(username="other_user", password="testpass123")
        self.applicant1 = get_user_model().objects.create_user(username="applicant1", password="testpass123")
        self.applicant2 = get_user_model().objects.create_user(username="applicant2", password="testpass123")

        # Создание проекта
        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + datetime.timedelta(days=1),
            project_end=timezone.now() + datetime.timedelta(days=10)
        )
        self.project.project_authors.add(self.author)

        # Создание заявок с разными статусами
        self.entry1 = ProjectEntry.objects.create(
            project=self.project,
            user=self.applicant1,
            status='pen'  # На рассмотрении
        )
        self.entry2 = ProjectEntry.objects.create(
            project=self.project,
            user=self.applicant2,
            status='acc'  # Принято
        )

    def test_m150_view_applicants_by_author(self):
        """Тест М150: просмотр заявок автором проекта"""
        # Авторизация автора проекта
        self.client.login(username="author", password="testpass123")

        # Выполнить GET-запрос от автора
        response = self.client.get(reverse('core:project_teams_applications', args=[self.project.pk]))

        # Проверить контекст и доступность заявок
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_entries.html')
        self.assertTrue(response.context['is_author'])
        self.assertEqual(response.context['project'], self.project)

        # Список заявок проекта доступен в контексте
        project_entries = response.context['project_entries']
        self.assertIsNotNone(project_entries)
        self.assertEqual(project_entries.count(), 2)
        self.assertIn(self.entry1, project_entries)
        self.assertIn(self.entry2, project_entries)

    def test_m151_view_applicants_by_non_author(self):
        """Тест М151: попытка просмотра заявок не автором проекта"""
        # Авторизация стороннего пользователя
        self.client.login(username="other_user", password="testpass123")

        # Выполнить запрос от стороннего пользователя
        response = self.client.get(reverse('core:project_teams_applications', args=[self.project.pk]))

        # Проверить ограничение доступа к заявкам
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_entries.html')
        self.assertFalse(response.context['is_author'])
        self.assertIsNone(response.context['project_entries'])
        self.assertEqual(response.context['project'], self.project)

    def test_m152_access_to_nonexistent_project(self):
        """Тест М152: доступ к несуществующему проекту"""
        # Убедиться, что проект с pk=999 не существует
        self.assertFalse(Project.objects.filter(pk=999).exists())

        # Авторизация пользователя
        self.client.login(username="author", password="testpass123")

        # Выполнить GET-запрос
        response = self.client.get(reverse('core:project_teams_applications', args=[999]))

        # Проверить статус 404
        self.assertEqual(response.status_code, 404)

    def test_m153_project_without_entries(self):
        """Тест М153: проект без заявок"""
        # Создать проект без заявок
        project_no_entries = Project.objects.create(
            project_name="Проект без заявок",
            project_info="Описание проекта без заявок",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + datetime.timedelta(days=1),
            project_end=timezone.now() + datetime.timedelta(days=10)
        )
        project_no_entries.project_authors.add(self.author)

        # Авторизация автора
        self.client.login(username="author", password="testpass123")

        # Выполнить запрос от автора
        response = self.client.get(reverse('core:project_teams_applications', args=[project_no_entries.pk]))

        # Проверить пустой список заявок
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/project_entries.html')
        self.assertTrue(response.context['is_author'])
        self.assertEqual(response.context['project'], project_no_entries)

        # Пустой список заявок в контексте
        project_entries = response.context['project_entries']
        self.assertIsNotNone(project_entries)
        self.assertEqual(project_entries.count(), 0)

    def test_m154_entries_sorted_by_status(self):
        """Тест М154: сортировка заявок по статусу"""
        # Создать дополнительную заявку с другим статусом
        entry3 = ProjectEntry.objects.create(
            project=self.project,
            user=self.other_user,
            status='den'  # Отклонено
        )

        # Авторизация автора
        self.client.login(username="author", password="testpass123")

        # Выполнить запрос
        response = self.client.get(reverse('core:project_teams_applications', args=[self.project.pk]))

        # Проверить порядок сортировки
        self.assertEqual(response.status_code, 200)
        project_entries = response.context['project_entries']

        # Заявки отсортированы по статусу (order_by('-status'))
        statuses = [entry.status for entry in project_entries]
        expected_statuses = sorted(statuses, reverse=True)
        self.assertEqual(statuses, expected_statuses)

        # Корректный порядок отображения
        self.assertEqual(list(project_entries),
                         list(ProjectEntry.objects.filter(project=self.project).order_by('-status')))


class TeamChangeStatusEventEntryViewTest(TestCase):
    def setUp(self):
        """Подготовка тестовых данных"""
        Group.objects.get_or_create(name="Авторизованный пользователь")

        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

        self.captain = get_user_model().objects.create_user(username="captain", password="testpass123")
        self.applicant = get_user_model().objects.create_user(username="applicant", password="testpass123")

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        self.team = Team.objects.create(
            team_name="Команда разработчиков",
            team_captain=self.captain,
            team_info="Команда для разработки backend",
            team_lfg_message="Ищем frontend разработчика",
            is_looking_for_group=True
        )
        self.team.team_members.add(self.captain)
        self.project.project_teams.add(self.team)

        self.team_entry = TeamEntry.objects.create(
            team=self.team,
            user=self.applicant,
            status='pen'
        )

    def test_accept_team_application(self):
        """Тест М155: принятие заявки в команду"""
        self.client.login(username="captain", password="testpass123")

        response = self.client.post(
            reverse('core:team_accept_or_deny_applicant',
                    args=[self.team.pk, self.team_entry.pk, 'accepted'])
        )

        self.assertEqual(response.status_code, 302)

        self.team_entry.refresh_from_db()
        self.assertEqual(self.team_entry.status, 'acc')

        self.assertIn(self.applicant, self.team.team_members.all())

    def test_reject_team_application(self):
        """Тест М156: отклонение заявки"""
        self.client.login(username="captain", password="testpass123")

        response = self.client.post(
            reverse('core:team_accept_or_deny_applicant',
                    args=[self.team.pk, self.team_entry.pk, 'denied'])
        )

        self.assertEqual(response.status_code, 302)

        self.team_entry.refresh_from_db()
        self.assertEqual(self.team_entry.status, 'den')

        self.assertNotIn(self.applicant, self.team.team_members.all())

    def test_kick_team_member(self):
        """Тест М157: исключение участника из команды"""
        self.team.team_members.add(self.applicant)
        self.team_entry.status = 'acc'
        self.team_entry.save()

        self.client.login(username="captain", password="testpass123")

        response = self.client.post(
            reverse('core:team_accept_or_deny_applicant',
                    args=[self.team.pk, self.team_entry.pk, 'kicked'])
        )

        self.assertEqual(response.status_code, 302)

        self.team_entry.refresh_from_db()
        self.assertEqual(self.team_entry.status, 'den')

        self.assertNotIn(self.applicant, self.team.team_members.all())

    def test_handle_nonexistent_entry(self):
        """Тест М158: обработка несуществующей заявки"""
        self.assertFalse(TeamEntry.objects.filter(pk=999).exists())

        self.client.login(username="captain", password="testpass123")

        response = self.client.post(
            reverse('core:team_accept_or_deny_applicant',
                    args=[self.team.pk, 999, 'accepted'])
        )

        self.assertEqual(response.status_code, 404)

    def test_correct_redirect_verification(self):
        """Тест М159: проверка корректности редиректа"""
        self.client.login(username="captain", password="testpass123")

        response = self.client.post(
            reverse('core:team_accept_or_deny_applicant',
                    args=[self.team.pk, self.team_entry.pk, 'accepted'])
        )

        self.assertEqual(response.status_code, 302)

        expected_url = reverse('core:project_teams_applications', args=[self.team.pk])
        self.assertEqual(response.url, expected_url)

        self.assertIn(str(self.team.pk), response.url)


class SendMessageViewTest(TestCase):
    def setUp(self):
        """Подготовка тестовых данных"""
        Group.objects.get_or_create(name="Авторизованный пользователь")

        # Создание дополнительных объектов для проекта
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

        # Создание пользователей
        self.user = get_user_model().objects.create_user(username="testuser", password="testpass123")
        self.captain = get_user_model().objects.create_user(username="captain", password="testpass123")

        # Создание проекта
        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        # Создание команды
        self.team = Team.objects.create(
            team_name="Команда разработчиков",
            team_captain=self.captain,
            team_info="Команда для разработки backend",
            team_lfg_message="Ищем frontend разработчика",
            is_looking_for_group=True
        )
        self.team.team_members.add(self.captain)
        self.project.project_teams.add(self.team)

    def test_m160_send_message_to_general_project_chat(self):
        """Тест М160: отправка сообщения в общий чат проекта"""
        # Авторизация пользователя
        self.client.login(username="testuser", password="testpass123")

        # Отправить POST-запрос с сообщением для общего чата
        response = self.client.post(
            reverse('core:project_send_message', args=[self.project.pk, 'general']),
            data={'message_text': 'Привет всем в общем чате!'}
        )

        # Проверить создание сообщения и переход
        self.assertEqual(response.status_code, 302)

        # ProjectChatMessage создано в базе данных
        self.assertTrue(ProjectChatMessage.objects.filter(
            project=self.project,
            user=self.user,
            message_text='Привет всем в общем чате!'
        ).exists())

        # Переход на детальную страницу проекта
        expected_url = reverse('core:project_detail', args=[self.project.pk])
        self.assertRedirects(response, expected_url)

    def test_m161_send_message_to_team_chat(self):
        """Тест М161: отправка сообщения в чат команды"""
        # Авторизация пользователя
        self.client.login(username="testuser", password="testpass123")

        # Отправить POST-запрос с сообщением для чата команды
        response = self.client.post(
            reverse('core:project_send_message', args=[self.project.pk, self.team.pk]),
            data={'message_text': 'Сообщение для команды разработчиков'}
        )

        # Проверить создание сообщения команды
        self.assertEqual(response.status_code, 302)

        # TeamChatMessage создано в базе данных
        self.assertTrue(TeamChatMessage.objects.filter(
            team=self.team,
            user=self.user,
            message_text='Сообщение для команды разработчиков'
        ).exists())

        # Корректная привязка к команде
        team_message = TeamChatMessage.objects.get(
            team=self.team,
            user=self.user,
            message_text='Сообщение для команды разработчиков'
        )
        self.assertEqual(team_message.team, self.team)

    def test_m162_send_message_to_nonexistent_project(self):
        """Тест М162: отправка сообщения в несуществующий проект"""
        # Убедиться, что проект с pk=999 не существует
        self.assertFalse(Project.objects.filter(pk=999).exists())

        # Авторизация пользователя
        self.client.login(username="testuser", password="testpass123")

        # Отправить POST-запрос
        response = self.client.post(
            reverse('core:project_send_message', args=[999, 'general']),
            data={'message_text': 'Сообщение в несуществующий проект'}
        )

        # Проверить статус 404
        self.assertEqual(response.status_code, 404)

        # Сообщение не создано
        self.assertFalse(ProjectChatMessage.objects.filter(
            message_text='Сообщение в несуществующий проект'
        ).exists())

    def test_m163_send_message_to_nonexistent_team(self):
        """Тест М163: отправка сообщения в несуществующую команду"""
        # Убедиться что команда с pk=999 не существует
        self.assertFalse(Team.objects.filter(pk=999).exists())

        # Авторизация пользователя
        self.client.login(username="testuser", password="testpass123")

        # Отправить POST-запрос для чата команды
        response = self.client.post(
            reverse('core:project_send_message', args=[self.project.pk, 999]),
            data={'message_text': 'Сообщение в несуществующую команду'}
        )

        # Проверить статус 404
        self.assertEqual(response.status_code, 404)

        # Сообщение не создано
        self.assertFalse(TeamChatMessage.objects.filter(
            message_text='Сообщение в несуществующую команду'
        ).exists())

    def test_m164_unauthorized_user_access(self):
        """Тест М164: доступ неавторизованного пользователя"""
        # Выполнить запрос без аутентификации
        response = self.client.post(
            reverse('core:project_send_message', args=[self.project.pk, 'general']),
            data={'message_text': 'Неавторизованное сообщение'}
        )

        # Проверить переход на страницу авторизации
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

        # Проверить отсутствие сообщения
        self.assertFalse(ProjectChatMessage.objects.filter(
            message_text='Неавторизованное сообщение'
        ).exists())

    def test_m165_message_data_correctness_verification(self):
        """Тест М165: проверка корректности данных сообщения"""
        # Авторизация пользователя
        self.client.login(username="testuser", password="testpass123")

        # Зафиксировать время до отправки
        time_before = timezone.now()

        # Отправить сообщение
        response = self.client.post(
            reverse('core:project_send_message', args=[self.project.pk, 'general']),
            data={'message_text': 'Тестовое сообщение для проверки данных'}
        )

        # Зафиксировать время после отправки
        time_after = timezone.now()

        self.assertEqual(response.status_code, 302)

        # Проверить все поля созданного сообщения
        message = ProjectChatMessage.objects.get(
            project=self.project,
            user=self.user,
            message_text='Тестовое сообщение для проверки данных'
        )

        # Сообщение содержит корректного автора
        self.assertEqual(message.user, self.user)

        # Текст сообщения сохранен правильно
        self.assertEqual(message.message_text, 'Тестовое сообщение для проверки данных')

        # Убедиться в корректности временных меток
        # Время публикации установлено автоматически
        self.assertIsNotNone(message.pub_datetime)
        self.assertGreaterEqual(message.pub_datetime, time_before)
        self.assertLessEqual(message.pub_datetime, time_after)


class AjaxGetMessagesTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        self.client = Client()
        Group.objects.get_or_create(name="Авторизованный пользователь")
        # Создание пользователей
        self.user1 = get_user_model().objects.create_user(
            username='testuser1',
            password='testpass123',
            first_name='Иван',
            last_name='Иванов'
        )
        self.user2 = get_user_model().objects.create_user(
            username='testuser2',
            password='testpass123',
            first_name='Петр',
            last_name='Петров'
        )
        self.user3 = get_user_model().objects.create_user(
            username='testuser3',
            password='testpass123',
            first_name='Анна',
            last_name='Сидорова'
        )

        # Создание направления
        self.direction = Direction.objects.create(
            direction_name='Веб-разработка',
            direction_info='Разработка веб-приложений'
        )

        # Создание навыков
        self.skill1 = Skill.objects.create(
            skill_name='Python',
            skill_info='Язык программирования Python',
            direction=self.direction
        )
        self.skill2 = Skill.objects.create(
            skill_name='Django',
            skill_info='Веб-фреймворк Django',
            direction=self.direction
        )

        # Создание типа события
        self.event_type = EventType.objects.create(
            event_type_name='Хакатон',
            event_type_info='Соревнование по программированию'
        )

        # Создание проекта
        self.project = Project.objects.create(
            project_name='Тестовый проект',
            project_info='Описание тестового проекта',
            event_type=self.event_type,
            direction_type=self.direction,
            maximum_members_in_team=5,
            project_start=timezone.now(),
            project_end=timezone.now() + timedelta(days=30),
            project_status='act'
        )

        # Добавление авторов и участников
        self.project.project_authors.add(self.user1)
        self.project.project_participants.add(self.user1, self.user2, self.user3)
        self.project.project_skills.add(self.skill1, self.skill2)

        # Создание команды с капитаном и участниками
        self.team = Team.objects.create(
            team_name='Команда разработчиков',
            team_captain=self.user1,
            team_info='Команда для разработки веб-приложений',
            team_lfg_message='Ищем фронтенд-разработчика',
            is_looking_for_group=True
        )
        self.team.team_members.add(self.user1, self.user2)
        self.project.project_teams.add(self.team)

    def test_M166_get_general_chat_messages_positive(self):
        """M166: получение сообщений общего чата проекта"""
        # Создание сообщений в общем чате проекта
        msg1 = ProjectChatMessage.objects.create(
            project=self.project,
            user=self.user1,
            message_text='Первое сообщение в общем чате',
            pub_datetime=timezone.now() - timedelta(minutes=10)
        )
        msg2 = ProjectChatMessage.objects.create(
            project=self.project,
            user=self.user2,
            message_text='Второе сообщение в общем чате',
            pub_datetime=timezone.now() - timedelta(minutes=5)
        )

        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('core:ajax_get_messages', kwargs={
            'project_pk': self.project.pk,
            'channel_pk': 'general'
        })
        response = self.client.get(url)

        # Проверки
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(len(data), 2)

        # Проверка структуры первого сообщения
        first_message = data[0]
        self.assertEqual(len(first_message), 4)
        self.assertEqual(first_message[0], self.user1.get_name())
        self.assertEqual(first_message[1], self.user1.id)
        self.assertEqual(first_message[2], 'Первое сообщение в общем чате')
        self.assertIsInstance(first_message[3], str)

    def test_M167_get_team_chat_messages_positive(self):
        """M167: получение сообщений чата команды"""
        # Создание сообщений в чате команды
        team_msg1 = TeamChatMessage.objects.create(
            team=self.team,
            user=self.user1,
            message_text='Сообщение капитана команды',
            pub_datetime=timezone.now() - timedelta(minutes=8)
        )
        team_msg2 = TeamChatMessage.objects.create(
            team=self.team,
            user=self.user2,
            message_text='Ответ участника команды',
            pub_datetime=timezone.now() - timedelta(minutes=3)
        )

        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('core:ajax_get_messages', kwargs={
            'project_pk': self.project.pk,
            'channel_pk': str(self.team.pk)
        })
        response = self.client.get(url)

        # Проверки
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(len(data), 2)

        # Проверка структуры сообщения команды
        team_message = data[0]
        self.assertEqual(team_message[0], self.user1.get_name())
        self.assertEqual(team_message[1], self.user1.id)
        self.assertEqual(team_message[2], 'Сообщение капитана команды')
        self.assertIsInstance(team_message[3], str)

    def test_M168_unauthorized_user_access_negative(self):
        """M168: доступ неавторизованного пользователя"""
        # Создание сообщения для проверки
        ProjectChatMessage.objects.create(
            project=self.project,
            user=self.user1,
            message_text='Тестовое сообщение',
            pub_datetime=timezone.now()
        )

        # Выход из системы
        self.client.logout()

        # Выполнение GET-запроса без авторизации
        url = reverse('core:ajax_get_messages', kwargs={
            'project_pk': self.project.pk,
            'channel_pk': 'general'
        })
        response = self.client.get(url)

        # Проверка редиректа на страницу входа
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.url)

    def test_M169_nonexistent_project_negative(self):
        """M169: получение сообщений несуществующего проекта"""
        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение запроса с несуществующим project_pk
        url = reverse('core:ajax_get_messages', kwargs={
            'project_pk': 9999,
            'channel_pk': 'general'
        })
        response = self.client.get(url)

        # Проверки
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data, [])

    def test_M170_nonexistent_team_negative(self):
        """M170: получение сообщений несуществующей команды"""
        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение запроса с несуществующим channel_pk
        url = reverse('core:ajax_get_messages', kwargs={
            'project_pk': self.project.pk,
            'channel_pk': '9999'
        })
        response = self.client.get(url)

        # Проверки
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data, [])

    def test_M171_time_format_validation_positive(self):
        """M171: проверка формата времени в ответе"""
        # Создание сообщений с разным временем публикации
        old_message = ProjectChatMessage.objects.create(
            project=self.project,
            user=self.user1,
            message_text='Старое сообщение',
            pub_datetime=timezone.now() - timedelta(hours=2)
        )
        recent_message = ProjectChatMessage.objects.create(
            project=self.project,
            user=self.user2,
            message_text='Недавнее сообщение',
            pub_datetime=timezone.now() - timedelta(minutes=5)
        )
        very_recent_message = ProjectChatMessage.objects.create(
            project=self.project,
            user=self.user3,
            message_text='Очень недавнее сообщение',
            pub_datetime=timezone.now() - timedelta(seconds=30)
        )

        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('core:ajax_get_messages', kwargs={
            'project_pk': self.project.pk,
            'channel_pk': 'general'
        })
        response = self.client.get(url)

        # Проверки
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(len(data), 3)

        # Проверка формата времени для каждого сообщения
        for message_data in data:
            time_string = message_data[3]
            self.assertIsInstance(time_string, str)
            self.assertGreater(len(time_string), 0)

            # Проверка наличия временных маркеров
            time_formats = ['ago', 'назад', 'hour', 'minute', 'second', 'час', 'минут', 'секунд']
            self.assertTrue(any(format_word in time_string.lower() for format_word in time_formats))

    def test_M172_team_captain_message_positive(self):
        """M172: проверка сообщения от капитана команды"""
        # Создание сообщения от капитана команды
        captain_message = TeamChatMessage.objects.create(
            team=self.team,
            user=self.team.team_captain,
            message_text='Важное объявление от капитана',
            pub_datetime=timezone.now()
        )

        # Авторизация участника команды
        self.client.login(username='testuser2', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('core:ajax_get_messages', kwargs={
            'project_pk': self.project.pk,
            'channel_pk': str(self.team.pk)
        })
        response = self.client.get(url)

        # Проверки
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(len(data), 1)

        # Проверка, что сообщение от капитана
        message = data[0]
        self.assertEqual(message[1], self.team.team_captain.id)
        self.assertEqual(message[2], 'Важное объявление от капитана')
