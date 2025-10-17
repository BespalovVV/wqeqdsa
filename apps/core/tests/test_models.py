from django.utils import timezone
from django.test import TestCase
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission, Group
from django.db import DataError
from apps.core.models import Project, Direction, EventType, Skill, Team, ProjectEntry, ProjectResult, ProjectNotice, \
    TeamEntry, ProjectChatMessage,TeamChatMessage
from datetime import timedelta
from django.db import IntegrityError

User = get_user_model()

# Тестирование моделей управления проектами
class ProjectModelTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

        self.author = User.objects.create_user(username="author", password="testpass123")
        self.participant = User.objects.create_user(username="participant", password="testpass123")

        self.team = Team.objects.create(
            team_name="Тестовая команда",
            team_captain=self.author
        )

    def test_project_creation_with_required_fields(self):
        """Тест М80: создание проекта с обязательными полями"""
        project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание тестового проекта",
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        self.assertEqual(project.project_name, "Тестовый проект")
        self.assertEqual(project.project_info, "Описание тестового проекта")
        self.assertIsNotNone(project.project_start)
        self.assertIsNotNone(project.project_end)

        self.assertEqual(project.project_status, 'pen')
        self.assertEqual(project.maximum_members_in_team, 4)
        self.assertIsNotNone(project.pub_date)

    def test_string_representation_check(self):
        """Тест М81: проверка строкового представления модели"""
        project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание",
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        self.assertEqual(str(project), "Тестовый проект")

    def test_get_absolute_url_method_check(self):
        """Тест М82: проверка метода get_absolute_url"""
        project = Project.objects.create(
            project_name="Проект для URL",
            project_info="Описание",
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        actual_url = project.get_absolute_url()

        expected_url = reverse('core:project_detail', args=[project.id])
        self.assertEqual(actual_url, expected_url)

    def test_project_status_validation(self):
        """Тест М83: валидация выбора статуса проекта"""
        project = Project.objects.create(
            project_name="Проект для тестирования статусов",
            project_info="Описание",
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        valid_statuses = ['pen', 'acc', 'den', 'act', 'fin']
        for status in valid_statuses:
            project.project_status = status
            project.save()
            project.refresh_from_db()
            self.assertEqual(project.project_status, status)

        project.project_status = 'inv'
        project.save()  # Django не валидирует choices на уровне модели автоматически

        project.project_status = 'inv'
        with self.assertRaises(ValidationError):
            project.full_clean()

    def test_many_to_many_relationships_testing(self):
        """Тест М84: тестирование связей ManyToMany"""
        project = Project.objects.create(
            project_name="Проект для тестирования связей",
            project_info="Описание",
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        project.project_skills.add(self.skill)
        project.project_authors.add(self.author)
        project.project_participants.add(self.participant)
        project.project_teams.add(self.team)

        self.assertIn(self.skill, project.project_skills.all())
        self.assertIn(self.author, project.project_authors.all())
        self.assertIn(self.participant, project.project_participants.all())
        self.assertIn(self.team, project.project_teams.all())

        self.assertIn(project, self.author.project_authors.all())
        self.assertIn(project, self.participant.project_participants.all())

    def test_foreign_key_set_null_testing(self):
        """Тест М85: тестирование связей ForeignKey с SET_NULL"""
        project = Project.objects.create(
            project_name="Проект для тестирования FK",
            project_info="Описание",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        self.assertEqual(project.event_type, self.event_type)
        self.assertEqual(project.direction_type, self.direction)

        event_type_id = self.event_type.id
        direction_id = self.direction.id
        self.event_type.delete()
        self.direction.delete()

        project.refresh_from_db()
        self.assertIsNone(project.event_type)
        self.assertIsNone(project.direction_type)

    def test_default_values_check(self):
        """Тест М86: проверка значений по умолчанию"""
        project = Project.objects.create(
            project_name="Проект для тестирования defaults",
            project_info="Описание",
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        self.assertEqual(project.project_status, 'pen')
        self.assertEqual(project.maximum_members_in_team, 4)
        self.assertIsNotNone(project.pub_date)

        time_diff = abs((project.pub_date - timezone.now()).total_seconds())
        self.assertLess(time_diff, 10)  # Разница не более 5 секунд

    def test_project_start_ordering_check(self):
        """Тест М87: проверка сортировки по project_start"""
        project1 = Project.objects.create(
            project_name="Поздний проект",
            project_info="Описание",
            project_start=timezone.now() + timedelta(days=10),
            project_end=timezone.now() + timedelta(days=20)
        )

        project2 = Project.objects.create(
            project_name="Ранний проект",
            project_info="Описание",
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=5)
        )

        projects = Project.objects.all()

        self.assertEqual(projects[0], project2)  # Ранний проект должен быть первым
        self.assertEqual(projects[1], project1)  # Поздний проект должен быть вторым

    def test_field_constraints_validation(self):
        """Тест М88: валидация ограничений полей"""
        long_name = "x" * 151  # Превышение max_length=150

        project_with_long_name = Project(
            project_name=long_name,
            project_info="Нормальное описание",
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        with self.assertRaises(ValidationError):
            project_with_long_name.full_clean()

        long_info = "x" * 1501  # Превышение max_length=1500

        project_with_long_info = Project(
            project_name="Нормальное название",
            project_info=long_info,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        with self.assertRaises(ValidationError):
            project_with_long_info.full_clean()

    def test_model_permissions_check(self):
        """Тест М89: проверка разрешений модели"""
        expected_permissions = [
            ("can_manage_projects", "Can manage projects"),
            ("can_moderate_projects", "Can moderate incoming projects"),
            ("can_create_projects", "Can create projects"),
            ("can_enter_projects", "Can enter projects"),
            ("can_view_project_details", "Can view project details"),
        ]

        self.assertEqual(Project._meta.permissions, expected_permissions)

        for codename, name in expected_permissions:
            permission_exists = Permission.objects.filter(
                codename=codename,
                content_type__app_label='core',
                content_type__model='project'
            ).exists()
            self.assertTrue(permission_exists, f"Разрешение {codename} не найдено")


class EventTypeModelTest(TestCase):
    def setUp(self):
        self.direction = Direction.objects.create(direction_name="IT")
        self.skill = Skill.objects.create(skill_name="Python", direction=self.direction)

    def test_event_type_creation_with_required_fields(self):
        """Тест М90: создание типа мероприятия с обязательными полями"""
        event_type = EventType.objects.create(
            event_type_name="Хакатон"
        )

        self.assertEqual(event_type.event_type_name, "Хакатон")
        self.assertIsNotNone(event_type.id)

        self.assertEqual(event_type.event_type_info, "")
        self.assertTrue(hasattr(event_type, 'event_type_info'))

    def test_string_representation_check(self):
        """Тест М91: проверка строкового представления модели"""
        event_type = EventType.objects.create(
            event_type_name="Хакатон",
            event_type_info="Соревнование по программированию"
        )

        self.assertEqual(str(event_type), "Хакатон")

    def test_unique_name_validation(self):
        """Тест М92: проверка уникальности названий"""
        EventType.objects.create(
            event_type_name="Конференция",
            event_type_info="Первая конференция"
        )

        with self.assertRaises(IntegrityError):
            EventType.objects.create(
                event_type_name="Конференция",
                event_type_info="Вторая конференция"
            )

    def test_field_length_constraints_validation(self):
        """Тест М93: валидация ограничений длины полей"""
        long_name = "x" * 51

        event_type_long_name = EventType(
            event_type_name=long_name,
            event_type_info="Нормальное описание"
        )

        with self.assertRaises(ValidationError):
            event_type_long_name.full_clean()

        long_info = "x" * 801

        event_type_long_info = EventType(
            event_type_name="Нормальное название",
            event_type_info=long_info
        )

        with self.assertRaises(ValidationError):
            event_type_long_info.full_clean()

    def test_creation_with_full_field_set(self):
        """Тест М94: создание с полным набором полей"""
        event_type = EventType.objects.create(
            event_type_name="Воркшоп",
            event_type_info="Практическое занятие по изучению новых технологий"
        )

        self.assertEqual(event_type.event_type_name, "Воркшоп")
        self.assertEqual(event_type.event_type_info, "Практическое занятие по изучению новых технологий")
        self.assertIsNotNone(event_type.id)

    def test_empty_description_handling(self):
        """Тест М95: проверка обработки пустого описания"""
        event_type = EventType.objects.create(
            event_type_name="Семинар"
        )

        self.assertEqual(event_type.event_type_info, "")
        self.assertFalse(event_type.event_type_info)

    def test_project_relationship_check(self):
        """Тест М96: проверка связи с моделью Project"""
        event_type = EventType.objects.create(
            event_type_name="Олимпиада",
            event_type_info="Соревнование по программированию"
        )

        project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        self.assertEqual(project.event_type, event_type)

        event_type_id = event_type.id
        event_type.delete()

        project.refresh_from_db()
        self.assertIsNone(project.event_type)

    def test_case_sensitivity_uniqueness_check(self):
        """Тест М97: проверка регистронезависимости уникальности"""
        EventType.objects.create(
            event_type_name="Хакатон",
            event_type_info="Первый хакатон"
        )

        try:
            event_type_lower = EventType.objects.create(
                event_type_name="хакатон",
                event_type_info="Хакатон в нижнем регистре"
            )
            self.assertNotEqual("Хакатон", "хакатон")
            self.assertEqual(event_type_lower.event_type_name, "хакатон")

        except IntegrityError:
            self.fail("База данных не различает регистр в уникальных полях")


class DirectionModelTest(TestCase):
    def setUp(self):
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

    def test_direction_creation_with_required_fields(self):
        """Тест М98: создание направления с обязательными полями"""
        direction = Direction.objects.create(
            direction_name="IT"
        )

        self.assertEqual(direction.direction_name, "IT")
        self.assertIsNotNone(direction.id)

        self.assertEqual(direction.direction_info, "")
        self.assertTrue(hasattr(direction, 'direction_info'))

    def test_string_representation_check(self):
        """Тест М99: проверка строкового представления модели"""
        direction = Direction.objects.create(
            direction_name="IT",
            direction_info="Информационные технологии"
        )

        self.assertEqual(str(direction), "IT")

    def test_field_length_constraints_validation(self):
        """Тест М100: валидация ограничений длины полей"""
        long_name = "x" * 101

        direction_long_name = Direction(
            direction_name=long_name,
            direction_info="Нормальное описание"
        )

        with self.assertRaises(ValidationError):
            direction_long_name.full_clean()

        long_info = "x" * 801

        direction_long_info = Direction(
            direction_name="Нормальное название",
            direction_info=long_info
        )

        with self.assertRaises(ValidationError):
            direction_long_info.full_clean()

    def test_creation_with_full_field_set(self):
        """Тест М101: создание с полным набором полей"""
        direction = Direction.objects.create(
            direction_name="Дизайн",
            direction_info="Графический и веб-дизайн, UX/UI проектирование"
        )

        self.assertEqual(direction.direction_name, "Дизайн")
        self.assertEqual(direction.direction_info, "Графический и веб-дизайн, UX/UI проектирование")
        self.assertIsNotNone(direction.id)

    def test_project_relationship_check(self):
        """Тест М102: проверка связи с моделью Project"""
        direction = Direction.objects.create(
            direction_name="Маркетинг",
            direction_info="Цифровой маркетинг и продвижение"
        )

        project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        self.assertEqual(project.direction_type, direction)

        direction_id = direction.id
        direction.delete()

        project.refresh_from_db()
        self.assertIsNone(project.direction_type)


class SkillModelTest(TestCase):
    def setUp(self):
        self.direction = Direction.objects.create(
            direction_name="IT",
            direction_info="Информационные технологии"
        )

    def test_skill_creation_with_required_fields(self):
        """Тест М103: создание навыка с обязательными полями"""
        skill = Skill.objects.create(
            skill_name="JavaScript"
        )

        self.assertEqual(skill.skill_name, "JavaScript")
        self.assertIsNotNone(skill.id)

        self.assertEqual(skill.skill_info, "")
        self.assertIsNone(skill.direction)

    def test_string_representation_check(self):
        """Тест М104: проверка строкового представления модели"""
        skill = Skill.objects.create(
            skill_name="Python",
            skill_info="Язык программирования высокого уровня"
        )

        self.assertEqual(str(skill), "Python")

    def test_unique_skill_name_validation(self):
        """Тест М105: проверка уникальности названий навыков"""
        Skill.objects.create(
            skill_name="React",
            skill_info="Библиотека для создания пользовательских интерфейсов"
        )

        with self.assertRaises(IntegrityError):
            Skill.objects.create(
                skill_name="React",
                skill_info="Другое описание React"
            )

    def test_field_length_constraints_validation(self):
        """Тест М106: валидация ограничений длины полей"""
        long_name = "x" * 81

        skill_long_name = Skill(
            skill_name=long_name,
            skill_info="Нормальное описание"
        )

        with self.assertRaises(ValidationError):
            skill_long_name.full_clean()

        long_info = "x" * 801

        skill_long_info = Skill(
            skill_name="Нормальное название",
            skill_info=long_info
        )

        with self.assertRaises(ValidationError):
            skill_long_info.full_clean()

    def test_direction_relationship_cascade_check(self):
        """Тест М107: проверка связи с моделью Direction (CASCADE)"""

        skill = Skill.objects.create(
            skill_name="Django",
            skill_info="Веб-фреймворк для Python",
            direction=self.direction
        )

        self.assertEqual(skill.direction, self.direction)

        direction_id = self.direction.id
        skill_id = skill.id

        self.assertTrue(Skill.objects.filter(id=skill_id).exists())

        self.direction.delete()

        self.assertFalse(Skill.objects.filter(id=skill_id).exists())

    def test_skill_creation_with_full_field_set(self):
        """Тест М108: создание навыка с полным набором полей"""
        skill = Skill.objects.create(
            skill_name="Node.js",
            skill_info="Платформа для выполнения JavaScript на сервере",
            direction=self.direction
        )

        self.assertEqual(skill.skill_name, "Node.js")
        self.assertEqual(skill.skill_info, "Платформа для выполнения JavaScript на сервере")
        self.assertEqual(skill.direction, self.direction)
        self.assertIsNotNone(skill.id)

        skills_in_direction = self.direction.skill_set.all()
        self.assertIn(skill, skills_in_direction)


class ProjectEntryModelTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

        self.user = User.objects.create_user(
            username="testuser",
            password="testpass123"
        )

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

    def test_project_entry_creation_with_required_fields(self):
        """Тест М109: создание заявки с обязательными полями"""
        time_before = timezone.now()

        entry = ProjectEntry.objects.create(
            project=self.project,
            user=self.user
        )

        time_after = timezone.now()

        self.assertEqual(entry.project, self.project)
        self.assertEqual(entry.user, self.user)
        self.assertIsNotNone(entry.id)

        self.assertEqual(entry.status, 'pen')

        self.assertIsNotNone(entry.pub_date)
        self.assertIsNotNone(entry.status_changed_date)
        self.assertGreaterEqual(entry.pub_date, time_before)
        self.assertLessEqual(entry.pub_date, time_after)
        self.assertGreaterEqual(entry.status_changed_date, time_before)
        self.assertLessEqual(entry.status_changed_date, time_after)

    def test_string_representation_check(self):
        """Тест М110: проверка строкового представления модели"""
        entry = ProjectEntry.objects.create(
            project=self.project,
            user=self.user
        )

        self.assertEqual(str(entry), "Тестовый проект")
        self.assertEqual(str(entry), self.project.project_name)

    def test_entry_status_validation(self):
        """Тест М111: валидация выбора статуса заявки"""
        entry = ProjectEntry.objects.create(
            project=self.project,
            user=self.user
        )

        valid_statuses = ['pen', 'acc', 'den']
        for status in valid_statuses:
            entry.status = status
            entry.save()
            entry.refresh_from_db()
            self.assertEqual(entry.status, status)

        entry.status = 'inv'  # Используем 3 символа, но не из choices
        with self.assertRaises(ValidationError):
            entry.full_clean()

    def test_cascade_deletion_check(self):
        """Тест М112: проверка каскадного удаления связей"""
        entry1 = ProjectEntry.objects.create(
            project=self.project,
            user=self.user
        )

        another_user = User.objects.create_user(
            username="anotheruser",
            password="testpass123"
        )
        entry2 = ProjectEntry.objects.create(
            project=self.project,
            user=another_user
        )

        entry1_id = entry1.id
        entry2_id = entry2.id

        self.assertTrue(ProjectEntry.objects.filter(id=entry1_id).exists())
        self.assertTrue(ProjectEntry.objects.filter(id=entry2_id).exists())

        self.project.delete()
        self.assertFalse(ProjectEntry.objects.filter(id=entry1_id).exists())
        self.assertFalse(ProjectEntry.objects.filter(id=entry2_id).exists())

        new_project = Project.objects.create(
            project_name="Новый проект",
            project_info="Описание",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

        new_user = User.objects.create_user(
            username="newuser",
            password="testpass123"
        )

        entry3 = ProjectEntry.objects.create(
            project=new_project,
            user=new_user
        )

        entry3_id = entry3.id

        new_user.delete()
        self.assertFalse(ProjectEntry.objects.filter(id=entry3_id).exists())

    def test_automatic_datetime_fields_filling(self):
        """Тест М113: проверка автоматического заполнения временных полей"""
        time_before_creation = timezone.now()

        entry = ProjectEntry.objects.create(
            project=self.project,
            user=self.user
        )

        time_after_creation = timezone.now()

        self.assertIsNotNone(entry.pub_date)
        self.assertIsNotNone(entry.status_changed_date)

        self.assertGreaterEqual(entry.pub_date, time_before_creation)
        self.assertLessEqual(entry.pub_date, time_after_creation)
        self.assertGreaterEqual(entry.status_changed_date, time_before_creation)
        self.assertLessEqual(entry.status_changed_date, time_after_creation)

    def test_entry_status_change(self):
        """Тест М114: изменение статуса заявки"""
        entry = ProjectEntry.objects.create(
            project=self.project,
            user=self.user
        )

        self.assertEqual(entry.status, 'pen')
        original_status_changed_date = entry.status_changed_date

        import time
        time.sleep(0.01)

        entry.status = 'acc'
        entry.status_changed_date = timezone.now()
        entry.save()

        entry.refresh_from_db()
        self.assertEqual(entry.status, 'acc')

        self.assertGreater(entry.status_changed_date, original_status_changed_date)


class ProjectResultModelTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

        self.user = User.objects.create_user(
            username="testuser",
            password="testpass123"
        )

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

    def test_project_result_creation_with_required_fields(self):
        """Тест М115: создание результата проекта с обязательными полями"""
        result = ProjectResult.objects.create(
            project_result="Проект завершен успешно",
            users_team="Команда разработчиков"
        )

        self.assertEqual(result.project_result, "Проект завершен успешно")
        self.assertEqual(result.users_team, "Команда разработчиков")
        self.assertIsNotNone(result.id)

        self.assertIsNone(result.project)
        self.assertIsNone(result.user)

    def test_string_representation_check(self):
        """Тест М116: проверка строкового представления модели"""
        result = ProjectResult.objects.create(
            project_result="Проект завершен успешно",
            users_team="Команда тестировщиков",
            project=self.project,
            user=self.user
        )

        self.assertEqual(str(result), "Проект завершен успешно")
        self.assertEqual(str(result), result.project_result)

    def test_field_length_constraints_validation(self):
        """Тест М117: валидация ограничений длины полей"""
        long_result = "x" * 151

        result_long_description = ProjectResult(
            project_result=long_result,
            users_team="Нормальная команда"
        )

        with self.assertRaises(ValidationError):
            result_long_description.full_clean()

        long_team = "x" * 81

        result_long_team = ProjectResult(
            project_result="Нормальный результат",
            users_team=long_team
        )

        with self.assertRaises(ValidationError):
            result_long_team.full_clean()

    def test_set_null_relationships_check(self):
        """Тест М118: проверка связей SET_NULL"""
        result = ProjectResult.objects.create(
            project_result="Успешное завершение проекта",
            users_team="Команда frontend",
            project=self.project,
            user=self.user
        )

        self.assertEqual(result.project, self.project)
        self.assertEqual(result.user, self.user)

        result_id = result.id

        self.project.delete()
        result.refresh_from_db()
        self.assertIsNone(result.project)

        self.assertTrue(ProjectResult.objects.filter(id=result_id).exists())
        self.assertEqual(result.project_result, "Успешное завершение проекта")

        new_user = User.objects.create_user(
            username="newuser",
            password="testpass123"
        )

        result.user = new_user
        result.save()

        new_user.delete()
        result.refresh_from_db()
        self.assertIsNone(result.user)

        self.assertTrue(ProjectResult.objects.filter(id=result_id).exists())

    def test_creation_with_full_field_set(self):
        """Тест М119: создание результата с полным набором полей"""
        result = ProjectResult.objects.create(
            project_result="Проект выполнен в срок с высоким качеством",
            users_team="Команда fullstack разработчиков",
            project=self.project,
            user=self.user
        )

        self.assertEqual(result.project_result, "Проект выполнен в срок с высоким качеством")
        self.assertEqual(result.users_team, "Команда fullstack разработчиков")
        self.assertEqual(result.project, self.project)
        self.assertEqual(result.user, self.user)
        self.assertIsNotNone(result.id)

        self.assertEqual(result.project.project_name, "Тестовый проект")
        self.assertEqual(result.user.username, "testuser")


class ProjectNoticeModelTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="Авторизованный пользователь")
        self.direction = Direction.objects.create(direction_name="IT")
        self.event_type = EventType.objects.create(event_type_name="Хакатон")

        self.user = User.objects.create_user(
            username="testuser",
            password="testpass123"
        )

        self.project = Project.objects.create(
            project_name="Тестовый проект",
            project_info="Описание проекта",
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now() + timedelta(days=1),
            project_end=timezone.now() + timedelta(days=10)
        )

    def test_project_notice_creation_with_required_fields(self):
        """Тест М120: создание объявления с обязательными полями"""
        notice = ProjectNotice.objects.create(
            project=self.project,
            notice_text="Важное объявление для участников проекта"
        )

        self.assertEqual(notice.project, self.project)
        self.assertEqual(notice.notice_text, "Важное объявление для участников проекта")
        self.assertIsNotNone(notice.id)

        self.assertIsNone(notice.user)

        self.assertIsNotNone(notice.pub_datetime)

        time_diff = abs((notice.pub_datetime - timezone.now()).total_seconds())
        self.assertLess(time_diff, 10)  # Разница не более 10 секунд

    def test_notice_text_length_constraints_validation(self):
        """Тест М121: валидация ограничений длины текста"""
        long_text = "x" * 801

        notice_long_text = ProjectNotice(
            project=self.project,
            notice_text=long_text
        )

        with self.assertRaises(ValidationError):
            notice_long_text.full_clean()

    def test_cascade_deletion_when_project_deleted(self):
        """Тест М122: проверка каскадного удаления при удалении проекта"""
        notice = ProjectNotice.objects.create(
            project=self.project,
            notice_text="Объявление для каскадного удаления",
            user=self.user
        )

        notice_id = notice.id

        self.assertTrue(ProjectNotice.objects.filter(id=notice_id).exists())

        self.project.delete()

        self.assertFalse(ProjectNotice.objects.filter(id=notice_id).exists())

    def test_set_null_relationship_with_user(self):
        """Тест М123: проверка связи SET_NULL с пользователем"""
        notice = ProjectNotice.objects.create(
            project=self.project,
            notice_text="Объявление с автором",
            user=self.user
        )

        self.assertEqual(notice.user, self.user)

        notice_id = notice.id

        self.user.delete()

        notice.refresh_from_db()

        self.assertIsNone(notice.user)

        self.assertTrue(ProjectNotice.objects.filter(id=notice_id).exists())
        self.assertEqual(notice.notice_text, "Объявление с автором")

#Тестирование моделей для управления командами

class TeamModelTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        # Создание пользователей для тестов
        Group.objects.get_or_create(name='Авторизованный пользователь')
        self.user1 = get_user_model().objects.create_user(
            username='captain1',
            email='captain@example.com',
            password='testpass123',
            first_name='Иван',
            last_name='Капитанов'
        )

        self.user2 = get_user_model().objects.create_user(
            username='member1',
            email='member1@example.com',
            password='testpass123',
            first_name='Петр',
            last_name='Участников'
        )

        self.user3 = get_user_model().objects.create_user(
            username='member2',
            email='member2@example.com',
            password='testpass123',
            first_name='Анна',
            last_name='Разработчик'
        )

    def test_M173_create_team_with_basic_data_positive(self):
        """
        Тест M173: создание команды с базовыми данными
        Тип теста: позитивный
        """
        # Создание команды с минимальными данными
        team = Team.objects.create(
            team_name='Тестовая команда',
            team_captain=self.user1
        )

        # Проверка успешного создания
        self.assertIsNotNone(team.id)
        self.assertEqual(team.team_name, 'Тестовая команда')
        self.assertEqual(team.team_captain, self.user1)

        # Проверка строкового представления
        self.assertEqual(str(team), 'Тестовая команда')

        # Проверка значения по умолчанию
        self.assertFalse(team.is_looking_for_group)

        # Проверка сохранения в базе данных
        saved_team = Team.objects.get(id=team.id)
        self.assertEqual(saved_team.team_name, 'Тестовая команда')
        self.assertEqual(saved_team.team_captain, self.user1)

    def test_M174_add_team_members_positive(self):
        """
        Тест M174: добавление участников в команду
        Тип теста: позитивный
        """
        # Создание команды
        team = Team.objects.create(
            team_name='Команда разработчиков',
            team_captain=self.user1
        )

        # Добавление участников через team_members.add()
        team.team_members.add(self.user1, self.user2, self.user3)

        # Проверка количества участников
        self.assertEqual(team.team_members.count(), 3)

        # Проверка корректности связей ManyToMany
        team_members = list(team.team_members.all())
        self.assertIn(self.user1, team_members)
        self.assertIn(self.user2, team_members)
        self.assertIn(self.user3, team_members)

        # Проверка обратной связи
        user1_teams = self.user1.team_members.all()
        self.assertIn(team, user1_teams)

        # Проверка добавления одного участника
        user4 = get_user_model().objects.create_user(
            username='member3',
            email='member3@example.com',
            password='testpass123'
        )
        team.team_members.add(user4)
        self.assertEqual(team.team_members.count(), 4)

    def test_M175_field_length_validation_negative(self):
        """
        Тест M175: валидация максимальной длины полей
        Тип теста: негативный
        """
        # Создание команды с превышением лимита team_name (> 80 символов)
        long_team_name = 'Очень длинное название команды ' * 5  # > 80 символов
        team_long_name = Team(
            team_name=long_team_name,
            team_captain=self.user1
        )

        # Проверка ValidationError для team_name
        with self.assertRaises(ValidationError) as context:
            team_long_name.full_clean()

        self.assertIn('team_name', context.exception.message_dict)

        # Создание команды с превышением лимита team_info (> 800 символов)
        long_team_info = 'Очень длинное описание команды ' * 30  # > 800 символов
        team_long_info = Team(
            team_name='Нормальное название',
            team_captain=self.user1,
            team_info=long_team_info
        )

        # Проверка ValidationError для team_info
        with self.assertRaises(ValidationError) as context:
            team_long_info.full_clean()

        self.assertIn('team_info', context.exception.message_dict)

        # Проверка превышения лимита team_lfg_message (> 800 символов)
        long_lfg_message = 'Очень длинное сообщение поиска участников ' * 25  # > 800 символов
        team_long_lfg = Team(
            team_name='Нормальное название',
            team_captain=self.user1,
            team_lfg_message=long_lfg_message
        )

        # Проверка ValidationError для team_lfg_message
        with self.assertRaises(ValidationError) as context:
            team_long_lfg.full_clean()

        self.assertIn('team_lfg_message', context.exception.message_dict)

    def test_M176_delete_team_captain_set_null_positive(self):
        """
        Тест M176: удаление капитана команды (SET_NULL)
        Тип теста: позитивный
        """
        # Создание команды с назначенным капитаном
        team = Team.objects.create(
            team_name='Команда для теста удаления',
            team_captain=self.user1,
            team_info='Тестовая команда'
        )

        # Проверка, что капитан назначен
        self.assertEqual(team.team_captain, self.user1)
        team_id = team.id

        # Удаление пользователя-капитана
        captain_id = self.user1.id
        self.user1.delete()

        # Проверка, что team_captain = None после удаления
        team.refresh_from_db()
        self.assertIsNone(team.team_captain)

        # Проверка, что команда остается в базе данных
        self.assertTrue(Team.objects.filter(id=team_id).exists())
        saved_team = Team.objects.get(id=team_id)
        self.assertEqual(saved_team.team_name, 'Команда для теста удаления')
        self.assertEqual(saved_team.team_info, 'Тестовая команда')

        # Проверка, что пользователь действительно удален
        self.assertFalse(get_user_model().objects.filter(id=captain_id).exists())

    def test_M177_set_looking_for_group_flag_positive(self):
        """
        Тест M177: установка флага поиска участников
        Тип теста: позитивный
        """
        # Создание команды
        team = Team.objects.create(
            team_name='Команда в поиске',
            team_captain=self.user1
        )

        # Установка флага поиска и сообщения
        team.is_looking_for_group = True
        team.team_lfg_message = 'Ищем разработчика'
        team.save()

        # Проверка сохранения значений
        team.refresh_from_db()
        self.assertTrue(team.is_looking_for_group)
        self.assertEqual(team.team_lfg_message, 'Ищем разработчика')

        # Проверка изменения флага на False
        team.is_looking_for_group = False
        team.team_lfg_message = ''
        team.save()

        team.refresh_from_db()
        self.assertFalse(team.is_looking_for_group)
        self.assertEqual(team.team_lfg_message, '')

        # Проверка работы с более длинным сообщением
        long_message = 'Ищем опытного Python/Django разработчика для участия в хакатоне'
        team.is_looking_for_group = True
        team.team_lfg_message = long_message
        team.save()

        team.refresh_from_db()
        self.assertTrue(team.is_looking_for_group)
        self.assertEqual(team.team_lfg_message, long_message)


class TeamEntryModelTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        # Создание пользователей
        Group.objects.create(name='Авторизованный пользователь')
        self.user1 = get_user_model().objects.create_user(
            username='applicant1',
            email='applicant1@example.com',
            password='testpass123',
            first_name='Иван',
            last_name='Заявитель'
        )

        self.user2 = get_user_model().objects.create_user(
            username='applicant2',
            email='applicant2@example.com',
            password='testpass123',
            first_name='Петр',
            last_name='Кандидат'
        )

        self.captain = get_user_model().objects.create_user(
            username='captain1',
            email='captain@example.com',
            password='testpass123',
            first_name='Анна',
            last_name='Капитан'
        )

        # Создание команды
        self.team = Team.objects.create(
            team_name='Команда разработчиков',
            team_captain=self.captain,
            team_info='Команда для разработки веб-приложений'
        )

    def test_M178_create_team_entry_positive(self):
        """
        Тест M178: создание заявки на вступление в команду
        Тип теста: позитивный
        """
        # Создание заявки TeamEntry
        entry = TeamEntry.objects.create(
            team=self.team,
            user=self.user1
        )

        # Проверка успешного создания заявки
        self.assertIsNotNone(entry.id)
        self.assertEqual(entry.team, self.team)
        self.assertEqual(entry.user, self.user1)

        # Проверка значения по умолчанию для status
        self.assertEqual(entry.status, 'pen')

        # Проверка строкового представления
        expected_str = f"{self.user1.username} to {self.team.team_name}"
        self.assertEqual(str(entry), expected_str)

        # Проверка сохранения в базе данных
        saved_entry = TeamEntry.objects.get(id=entry.id)
        self.assertEqual(saved_entry.team, self.team)
        self.assertEqual(saved_entry.user, self.user1)
        self.assertEqual(saved_entry.status, 'pen')

    def test_M179_change_entry_status_positive(self):
        """
        Тест M179: изменение статуса заявки
        Тип теста: позитивный
        """
        # Создание заявки со статусом 'pen'
        entry = TeamEntry.objects.create(
            team=self.team,
            user=self.user1
        )

        # Проверка начального статуса
        self.assertEqual(entry.status, 'pen')

        # Изменение статуса на 'acc' (принято)
        entry.status = 'acc'
        entry.save()

        # Проверка сохранения изменений
        entry.refresh_from_db()
        self.assertEqual(entry.status, 'acc')

        # Изменение статуса на 'den' (отклонено)
        entry.status = 'den'
        entry.save()

        # Проверка сохранения изменений
        entry.refresh_from_db()
        self.assertEqual(entry.status, 'den')

        # Проверка возврата к статусу 'pen'
        entry.status = 'pen'
        entry.save()

        entry.refresh_from_db()
        self.assertEqual(entry.status, 'pen')

    def test_M180_cascade_delete_team_positive(self):
        """
        Тест M180: каскадное удаление при удалении команды
        Тип теста: позитивный
        """
        # Создание заявки, связанной с командой
        entry = TeamEntry.objects.create(
            team=self.team,
            user=self.user1,
            status='pen'
        )

        entry_id = entry.id
        team_id = self.team.id

        # Проверка существования заявки
        self.assertTrue(TeamEntry.objects.filter(id=entry_id).exists())

        # Удаление команды
        self.team.delete()

        # Проверка автоматического удаления заявки (CASCADE)[5]
        self.assertFalse(TeamEntry.objects.filter(id=entry_id).exists())

        # Проверка, что команда действительно удалена
        self.assertFalse(Team.objects.filter(id=team_id).exists())

        # Проверка, что пользователь остался
        self.assertTrue(get_user_model().objects.filter(id=self.user1.id).exists())

    def test_M181_cascade_delete_user_positive(self):
        """
        Тест M181: каскадное удаление при удалении пользователя
        Тип теста: позитивный
        """
        # Создание заявки, связанной с пользователем
        entry = TeamEntry.objects.create(
            team=self.team,
            user=self.user2,
            status='acc'
        )

        entry_id = entry.id
        user_id = self.user2.id

        # Проверка существования заявки
        self.assertTrue(TeamEntry.objects.filter(id=entry_id).exists())

        # Удаление пользователя
        self.user2.delete()

        # Проверка автоматического удаления заявки (CASCADE)[5]
        self.assertFalse(TeamEntry.objects.filter(id=entry_id).exists())

        # Проверка, что пользователь действительно удален
        self.assertFalse(get_user_model().objects.filter(id=user_id).exists())

        # Проверка, что команда осталась
        self.assertTrue(Team.objects.filter(id=self.team.id).exists())

    def test_M182_validate_entry_status_negative(self):
        """
        Тест M182: валидация статуса заявки
        Тип теста: негативный
        """
        # Создание заявки с некорректным статусом
        entry = TeamEntry(
            team=self.team,
            user=self.user1,
            status='invalid_status'  # Некорректный статус
        )

        # Проверка ValidationError при некорректном статусе[7]
        with self.assertRaises(ValidationError) as context:
            entry.full_clean()

        # Проверка, что ошибка связана с полем status
        self.assertIn('status', context.exception.message_dict)

        # Проверка с другим некорректным статусом
        entry_invalid = TeamEntry(
            team=self.team,
            user=self.user2,
            status='xyz'  # Другой некорректный статус
        )

        with self.assertRaises(ValidationError) as context:
            entry_invalid.full_clean()

        self.assertIn('status', context.exception.message_dict)

        # Проверка, что корректные статусы проходят валидацию
        for valid_status in ['pen', 'acc', 'den']:
            entry_valid = TeamEntry(
                team=self.team,
                user=self.user1,
                status=valid_status
            )
            try:
                entry_valid.full_clean()
            except ValidationError:
                self.fail(f"ValidationError raised for valid status: {valid_status}")


class ProjectChatMessageModelTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        # Создание пользователей
        Group.objects.create(name='Авторизованный пользователь')
        self.user1 = get_user_model().objects.create_user(
            username='testuser1',
            email='user1@example.com',
            password='testpass123',
            first_name='Иван',
            last_name='Тестовый'
        )

        self.user2 = get_user_model().objects.create_user(
            username='testuser2',
            email='user2@example.com',
            password='testpass123',
            first_name='Петр',
            last_name='Участник'
        )

        # Создание направления и навыков
        self.direction = Direction.objects.create(
            direction_name='Веб-разработка',
            direction_info='Разработка веб-приложений'
        )

        self.skill = Skill.objects.create(
            skill_name='Python',
            skill_info='Язык программирования Python',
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
            project_start=timezone.now(),
            project_end=timezone.now() + timedelta(days=30),
            project_status='act'
        )
        self.project.project_authors.add(self.user1)
        self.project.project_skills.add(self.skill)

    def test_M183_create_project_chat_message_positive(self):
        """
        Тест M183: создание сообщения в чате проекта
        Тип теста: позитивный
        """
        # Создание сообщения ProjectChatMessage
        message = ProjectChatMessage.objects.create(
            project=self.project,
            user=self.user1,
            message_text='Тестовое сообщение',
            pub_datetime=timezone.now()
        )

        # Проверка успешного создания сообщения
        self.assertIsNotNone(message.id)
        self.assertEqual(message.project, self.project)
        self.assertEqual(message.user, self.user1)
        self.assertEqual(message.message_text, 'Тестовое сообщение')
        self.assertIsNotNone(message.pub_datetime)

        # Проверка строкового представления
        self.assertEqual(str(message), 'Тестовое сообщение')

        # Проверка сохранения в базе данных
        saved_message = ProjectChatMessage.objects.get(id=message.id)
        self.assertEqual(saved_message.project, self.project)
        self.assertEqual(saved_message.user, self.user1)
        self.assertEqual(saved_message.message_text, 'Тестовое сообщение')
        self.assertIsInstance(saved_message.pub_datetime, type(timezone.now()))

    def test_M184_validate_message_max_length_negative(self):
        """
        Тест M184: валидация максимальной длины сообщения
        Тип теста: негативный
        """
        # Создание сообщения с превышением лимита (> 800 символов)
        long_message_text = 'Очень длинное сообщение ' * 35  # > 800 символов

        message = ProjectChatMessage(
            project=self.project,
            user=self.user1,
            message_text=long_message_text,
            pub_datetime=timezone.now()
        )

        # Проверка ValidationError при превышении лимита[3][5]
        with self.assertRaises(ValidationError) as context:
            message.full_clean()

        # Проверка, что ошибка связана с полем message_text
        self.assertIn('message_text', context.exception.message_dict)

        # Дополнительная проверка с точным превышением лимита
        exact_long_message = 'a' * 801  # Ровно 801 символ
        message_exact = ProjectChatMessage(
            project=self.project,
            user=self.user1,
            message_text=exact_long_message,
            pub_datetime=timezone.now()
        )

        with self.assertRaises(ValidationError) as context:
            message_exact.full_clean()

        self.assertIn('message_text', context.exception.message_dict)

    def test_M185_cascade_delete_project_positive(self):
        """
        Тест M185: каскадное удаление при удалении проекта
        Тип теста: позитивный
        """
        # Создание сообщения, связанного с проектом
        message = ProjectChatMessage.objects.create(
            project=self.project,
            user=self.user1,
            message_text='Сообщение для удаления',
            pub_datetime=timezone.now()
        )

        message_id = message.id
        project_id = self.project.id

        # Проверка существования сообщения
        self.assertTrue(ProjectChatMessage.objects.filter(id=message_id).exists())

        # Удаление проекта
        self.project.delete()

        # Проверка автоматического удаления сообщения (CASCADE)
        self.assertFalse(ProjectChatMessage.objects.filter(id=message_id).exists())

        # Проверка, что проект действительно удален
        self.assertFalse(Project.objects.filter(id=project_id).exists())

        # Проверка, что пользователь остался
        self.assertTrue(get_user_model().objects.filter(id=self.user1.id).exists())

    def test_M186_set_null_delete_user_positive(self):
        """
        Тест M186: SET_NULL при удалении пользователя
        Тип теста: позитивный
        """
        # Создание сообщения, связанного с пользователем
        message = ProjectChatMessage.objects.create(
            project=self.project,
            user=self.user2,
            message_text='Сообщение от пользователя',
            pub_datetime=timezone.now()
        )

        message_id = message.id
        user_id = self.user2.id

        # Проверка существования сообщения с пользователем
        self.assertEqual(message.user, self.user2)

        # Удаление пользователя
        self.user2.delete()

        # Проверка, что user = None после удаления (SET_NULL)
        message.refresh_from_db()
        self.assertIsNone(message.user)

        # Проверка, что сообщение остается в базе данных
        self.assertTrue(ProjectChatMessage.objects.filter(id=message_id).exists())
        saved_message = ProjectChatMessage.objects.get(id=message_id)
        self.assertEqual(saved_message.message_text, 'Сообщение от пользователя')
        self.assertEqual(saved_message.project, self.project)

        # Проверка, что пользователь действительно удален
        self.assertFalse(get_user_model().objects.filter(id=user_id).exists())

    def test_M187_create_message_with_null_user_positive(self):
        """
        Тест M187: создание сообщения с пустым пользователем
        Тип теста: позитивный
        """
        # Создание сообщения без пользователя (user = None)
        message = ProjectChatMessage.objects.create(
            project=self.project,
            user=None,
            message_text='Системное сообщение',
            pub_datetime=timezone.now()
        )

        # Проверка успешного создания с user = NULL
        self.assertIsNotNone(message.id)
        self.assertEqual(message.project, self.project)
        self.assertIsNone(message.user)
        self.assertEqual(message.message_text, 'Системное сообщение')

        # Проверка корректного сохранения и отображения
        self.assertEqual(str(message), 'Системное сообщение')

        # Проверка сохранения в базе данных
        saved_message = ProjectChatMessage.objects.get(id=message.id)
        self.assertEqual(saved_message.project, self.project)
        self.assertIsNone(saved_message.user)
        self.assertEqual(saved_message.message_text, 'Системное сообщение')

        # Проверка возможности создания нескольких системных сообщений
        message2 = ProjectChatMessage.objects.create(
            project=self.project,
            user=None,
            message_text='Второе системное сообщение',
            pub_datetime=timezone.now()
        )

        self.assertIsNone(message2.user)
        self.assertEqual(message2.message_text, 'Второе системное сообщение')

        # Проверка количества сообщений без пользователя
        null_user_messages = ProjectChatMessage.objects.filter(project=self.project, user=None)
        self.assertEqual(null_user_messages.count(), 2)


class TeamChatMessageModelTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        # Создание пользователей
        Group.objects.create(name='Авторизованный пользователь')
        self.user1 = get_user_model().objects.create_user(
            username='teamuser1',
            email='teamuser1@example.com',
            password='testpass123',
            first_name='Иван',
            last_name='Командный'
        )

        self.user2 = get_user_model().objects.create_user(
            username='teamuser2',
            email='teamuser2@example.com',
            password='testpass123',
            first_name='Петр',
            last_name='Участник'
        )

        self.captain = get_user_model().objects.create_user(
            username='captain1',
            email='captain@example.com',
            password='testpass123',
            first_name='Анна',
            last_name='Капитан'
        )

        # Создание команды
        self.team = Team.objects.create(
            team_name='Команда разработчиков',
            team_captain=self.captain,
            team_info='Команда для разработки приложений'
        )
        self.team.team_members.add(self.user1, self.user2)

    def test_M188_create_team_chat_message_positive(self):
        """
        Тест M188: создание сообщения в чате команды
        Тип теста: позитивный
        """
        # Создание сообщения TeamChatMessage
        message = TeamChatMessage.objects.create(
            team=self.team,
            user=self.user1,
            message_text='Сообщение команды',
            pub_datetime=timezone.now()
        )

        # Проверка успешного создания сообщения
        self.assertIsNotNone(message.id)
        self.assertEqual(message.team, self.team)
        self.assertEqual(message.user, self.user1)
        self.assertEqual(message.message_text, 'Сообщение команды')
        self.assertIsNotNone(message.pub_datetime)

        # Проверка строкового представления
        self.assertEqual(str(message), 'Сообщение команды')

        # Проверка сохранения в базе данных
        saved_message = TeamChatMessage.objects.get(id=message.id)
        self.assertEqual(saved_message.team, self.team)
        self.assertEqual(saved_message.user, self.user1)
        self.assertEqual(saved_message.message_text, 'Сообщение команды')
        self.assertIsInstance(saved_message.pub_datetime, type(timezone.now()))

    def test_M189_validate_message_max_length_negative(self):
        """
        Тест M189: валидация максимальной длины сообщения
        Тип теста: негативный
        """
        # Создание сообщения с превышением лимита (> 800 символов)
        long_message_text = 'Очень длинное сообщение команды ' * 30  # > 800 символов

        message = TeamChatMessage(
            team=self.team,
            user=self.user1,
            message_text=long_message_text,
            pub_datetime=timezone.now()
        )

        # Проверка ValidationError при превышении лимита
        with self.assertRaises(ValidationError) as context:
            message.full_clean()

        # Проверка, что ошибка связана с полем message_text
        self.assertIn('message_text', context.exception.message_dict)

        # Дополнительная проверка с точным превышением лимита
        exact_long_message = 'a' * 801  # Ровно 801 символ
        message_exact = TeamChatMessage(
            team=self.team,
            user=self.user1,
            message_text=exact_long_message,
            pub_datetime=timezone.now()
        )

        with self.assertRaises(ValidationError) as context:
            message_exact.full_clean()

        self.assertIn('message_text', context.exception.message_dict)

    def test_M190_cascade_delete_team_positive(self):
        """
        Тест M190: каскадное удаление при удалении команды
        Тип теста: позитивный
        """
        # Создание сообщения, связанного с командой
        message = TeamChatMessage.objects.create(
            team=self.team,
            user=self.user1,
            message_text='Сообщение для удаления',
            pub_datetime=timezone.now()
        )

        message_id = message.id
        team_id = self.team.id

        # Проверка существования сообщения
        self.assertTrue(TeamChatMessage.objects.filter(id=message_id).exists())

        # Удаление команды
        self.team.delete()

        # Проверка автоматического удаления сообщения (CASCADE)
        self.assertFalse(TeamChatMessage.objects.filter(id=message_id).exists())

        # Проверка, что команда действительно удалена
        self.assertFalse(Team.objects.filter(id=team_id).exists())

        # Проверка, что пользователь остался
        self.assertTrue(get_user_model().objects.filter(id=self.user1.id).exists())

    def test_M191_set_null_delete_user_positive(self):
        """
        Тест M191: SET_NULL при удалении пользователя
        Тип теста: позитивный
        """
        # Создание сообщения, связанного с пользователем
        message = TeamChatMessage.objects.create(
            team=self.team,
            user=self.user2,
            message_text='Сообщение от пользователя команды',
            pub_datetime=timezone.now()
        )

        message_id = message.id
        user_id = self.user2.id

        # Проверка существования сообщения с пользователем
        self.assertEqual(message.user, self.user2)

        # Удаление пользователя
        self.user2.delete()

        # Проверка, что user = None после удаления (SET_NULL)
        message.refresh_from_db()
        self.assertIsNone(message.user)

        # Проверка, что сообщение остается в базе данных
        self.assertTrue(TeamChatMessage.objects.filter(id=message_id).exists())
        saved_message = TeamChatMessage.objects.get(id=message_id)
        self.assertEqual(saved_message.message_text, 'Сообщение от пользователя команды')
        self.assertEqual(saved_message.team, self.team)

        # Проверка, что пользователь действительно удален
        self.assertFalse(get_user_model().objects.filter(id=user_id).exists())

    def test_M192_create_message_with_null_user_positive(self):
        """
        Тест M192: создание сообщения с пустым пользователем
        Тип теста: позитивный
        """
        # Создание сообщения без пользователя (user = None)
        message = TeamChatMessage.objects.create(
            team=self.team,
            user=None,
            message_text='Системное сообщение команды',
            pub_datetime=timezone.now()
        )

        # Проверка успешного создания с user = NULL
        self.assertIsNotNone(message.id)
        self.assertEqual(message.team, self.team)
        self.assertIsNone(message.user)
        self.assertEqual(message.message_text, 'Системное сообщение команды')

        # Проверка корректного сохранения и отображения
        self.assertEqual(str(message), 'Системное сообщение команды')

        # Проверка сохранения в базе данных
        saved_message = TeamChatMessage.objects.get(id=message.id)
        self.assertEqual(saved_message.team, self.team)
        self.assertIsNone(saved_message.user)
        self.assertEqual(saved_message.message_text, 'Системное сообщение команды')

        # Проверка возможности создания нескольких системных сообщений
        message2 = TeamChatMessage.objects.create(
            team=self.team,
            user=None,
            message_text='Второе системное сообщение команды',
            pub_datetime=timezone.now()
        )

        self.assertIsNone(message2.user)
        self.assertEqual(message2.message_text, 'Второе системное сообщение команды')

        # Проверка количества сообщений без пользователя
        null_user_messages = TeamChatMessage.objects.filter(team=self.team, user=None)
        self.assertEqual(null_user_messages.count(), 2)
