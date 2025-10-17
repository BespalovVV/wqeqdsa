from django.test import TestCase
from apps.core.forms import NewUserForm, CreateTeamForm  # Импортируйте путь к вашей форме
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from apps.core.forms import CreateProjectForm
from apps.core.models import Project, Direction, EventType, Skill, Team
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
# Тестирование функции управления аккаунта

class NewUserFormTest(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name='Авторизованный пользователь')
        self.valid_data = {
            "username": "testuser",
            "email": "testuser@example.com",
            "password1": "qwerty12345",
            "password2": "qwerty12345",
        }

    """Тест М7: успешная регистрация пользователя."""
    def test_form_valid_with_correct_data(self):
        form = NewUserForm(data=self.valid_data)
        self.assertTrue(form.is_valid())
        user = form.save()
        self.assertTrue(get_user_model().objects.filter(username="testuser").exists())
        self.assertEqual(user.email, "testuser@example.com")

    def test_form_invalid_if_username_exists(self):
        get_user_model().objects.create_user(
            username="testuser", email="another@example.com", password="somepass"
        )
        form = NewUserForm(data=self.valid_data)
        self.assertFalse(form.is_valid())
        self.assertIn("username", form.errors)
        self.assertIn("Это имя пользователя уже занято.", form.errors["username"])

    def test_form_invalid_if_email_exists(self):
        get_user_model().objects.create_user(
            username="anotheruser", email="testuser@example.com", password="somepass"
        )
        form = NewUserForm(data=self.valid_data)
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)
        self.assertIn("Аккаунт с данной почтой уже существует.", form.errors["email"])

    def test_form_invalid_if_passwords_do_not_match(self):
        data = self.valid_data.copy()
        data["password2"] = "differentpass"
        form = NewUserForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("password2", form.errors)

    def test_form_invalid_if_required_fields_missing(self):
        form = NewUserForm(data={})
        self.assertFalse(form.is_valid())
        self.assertIn("username", form.errors)
        self.assertIn("email", form.errors)
        self.assertIn("password1", form.errors)
        self.assertIn("password2", form.errors)

# Тестирование функции управления проектами

class CreateProjectFormTest(TestCase):
    def setUp(self):
        self.direction = Direction.objects.create(
            direction_name="IT",
            direction_info="Информационные технологии"
        )

        self.event_type = EventType.objects.create(
            event_type_name="Хакатон",
            event_type_info="Соревнование по программированию"
        )

        self.skill1 = Skill.objects.create(
            skill_name="Python",
            skill_info="Язык программирования",
            direction=self.direction
        )

        self.skill2 = Skill.objects.create(
            skill_name="Django",
            skill_info="Веб-фреймворк",
            direction=self.direction
        )

        self.valid_data = {
            'project_name': 'Тестовый проект',
            'project_info': 'Описание тестового проекта',
            'event_type': self.event_type.id,
            'direction_type': self.direction.id,
            'project_skills': [self.skill1.id, self.skill2.id],
            'project_start': (timezone.now() + timedelta(days=1)).strftime('%d/%m/%Y %H:%M'),
            'project_end': (timezone.now() + timedelta(days=10)).strftime('%d/%m/%Y %H:%M'),
        }

    def test_form_creation_with_valid_data(self):
        """Тест М124: создание формы с валидными данными"""
        form = CreateProjectForm(data=self.valid_data)

        self.assertTrue(form.is_valid(), f"Форма должна быть валидной. Ошибки: {form.errors}")

        project = form.save()
        self.assertIsNotNone(project.id)
        self.assertEqual(project.project_name, 'Тестовый проект')
        self.assertEqual(project.event_type, self.event_type)
        self.assertEqual(project.direction_type, self.direction)

        project_skills = list(project.project_skills.all())
        self.assertIn(self.skill1, project_skills)
        self.assertIn(self.skill2, project_skills)

    def test_validation_of_past_dates(self):
        """Тест М125: валидация дат в прошлом"""
        past_data = self.valid_data.copy()
        past_data['project_start'] = (timezone.now() - timedelta(days=1)).strftime('%d/%m/%Y %H:%M')
        past_data['project_end'] = (timezone.now() - timedelta(days=1)).strftime('%d/%m/%Y %H:%M')

        form = CreateProjectForm(data=past_data)

        self.assertFalse(form.is_valid())

        self.assertIn('project_start', form.errors)
        self.assertIn('project_end', form.errors)
        self.assertIn('Время начала не может быть в прошлом', str(form.errors['project_start']))
        self.assertIn('Время конца не может быть в прошлом', str(form.errors['project_end']))

    def test_validation_of_start_end_date_logic(self):
        """Тест М126: валидация логики дат начала и окончания"""
        invalid_data = self.valid_data.copy()
        start_date = timezone.now() + timedelta(days=10)
        end_date = timezone.now() + timedelta(days=5)

        invalid_data['project_start'] = start_date.strftime('%d/%m/%Y %H:%M')
        invalid_data['project_end'] = end_date.strftime('%d/%m/%Y %H:%M')

        form = CreateProjectForm(data=invalid_data)

        is_valid = form.is_valid()

        if is_valid:
            print(f"Форма валидна. Ошибки: {form.errors}")
            print(f"Очищенные данные: {form.cleaned_data}")

        self.assertFalse(is_valid)
        self.assertIn('project_end', form.errors)

    def test_date_format_validation(self):
        """Тест М127: проверка формата дат"""
        correct_format_data = self.valid_data.copy()
        form = CreateProjectForm(data=correct_format_data)
        self.assertTrue(form.is_valid())

        incorrect_format_data = self.valid_data.copy()
        incorrect_format_data['project_start'] = 'invalid-date-format'
        incorrect_format_data['project_end'] = 'another-invalid-format'

        form2 = CreateProjectForm(data=incorrect_format_data)
        self.assertFalse(form2.is_valid())
        self.assertIn('project_start', form2.errors)
        self.assertIn('project_end', form2.errors)

    def test_dynamic_skills_filtering_by_direction(self):
        """Тест М128: динамическая фильтрация навыков по направлению"""
        other_direction = Direction.objects.create(
            direction_name="Дизайн",
            direction_info="Графический дизайн"
        )

        design_skill = Skill.objects.create(
            skill_name="Photoshop",
            skill_info="Графический редактор",
            direction=other_direction
        )

        form_data = self.valid_data.copy()
        form_data['direction_type'] = other_direction.id
        form_data['project_skills'] = [design_skill.id]

        form = CreateProjectForm(data=form_data)

        form.is_valid()  # Вызываем валидацию для активации clean методов

        direction_from_form = form.clean_direction_type()
        self.assertEqual(direction_from_form, other_direction)

        skills_queryset = form.fields['project_skills'].queryset
        self.assertIn(design_skill, skills_queryset)
        self.assertNotIn(self.skill1, skills_queryset)

    def test_form_initialization_and_querysets(self):
        """Тест М129: инициализация формы и queryset'ов"""
        form = CreateProjectForm()

        direction_queryset = form.fields['direction_type'].queryset
        self.assertIn(self.direction, direction_queryset)

        skills_queryset = form.fields['project_skills'].queryset
        self.assertEqual(skills_queryset.count(), 0)

        self.assertTrue(hasattr(form, 'fields'))
        self.assertIn('direction_type', form.fields)
        self.assertIn('project_skills', form.fields)

# Тестирование функции управления командами
class CreateTeamFormTestCase(TestCase):
    def test_M193_create_team_valid_data_positive(self):
        """
        Тест M193: создание команды с валидными данными
        Тип теста: позитивный
        """
        # Создание формы с валидными данными
        form_data = {
            'team_name': 'Команда разработчиков',
            'team_info': 'Описание команды',
            'team_lfg_message': 'Ищем участников',
            'is_looking_for_group': True
        }
        form = CreateTeamForm(data=form_data)

        # Проверка валидности формы
        self.assertTrue(form.is_valid())

        # Сохранение и проверка созданной команды
        team = form.save()
        self.assertIsNotNone(team.id)
        self.assertEqual(team.team_name, form_data['team_name'])
        self.assertEqual(team.team_info, form_data['team_info'])
        self.assertEqual(team.team_lfg_message, form_data['team_lfg_message'])
        self.assertEqual(team.is_looking_for_group, form_data['is_looking_for_group'])

        # Проверка сохранения в базе данных
        saved_team = Team.objects.get(id=team.id)
        self.assertEqual(saved_team.team_name, 'Команда разработчиков')

    def test_M194_team_name_required_validation_negative(self):
        """
        Тест M194: валидация обязательного поля team_name
        Тип теста: негативный
        """
        # Создание формы без названия команды
        form_data = {
            'team_name': '',
            'team_info': 'Описание команды',
            'team_lfg_message': 'Ищем участников',
            'is_looking_for_group': True
        }
        form = CreateTeamForm(data=form_data)

        # Проверка невалидности формы
        self.assertFalse(form.is_valid())

        # Проверка наличия ошибки для team_name
        self.assertIn('team_name', form.errors)
        self.assertTrue(len(form.errors['team_name']) > 0)

    def test_M195_max_length_validation_negative(self):
        """
        Тест M195: валидация максимальной длины полей
        Тип теста: негативный
        """
        # Создание формы с превышением лимитов
        form_data = {
            'team_name': 'a' * 81,  # больше 80 символов
            'team_info': 'a' * 801,  # больше 800 символов
            'team_lfg_message': 'a' * 801,  # больше 800 символов
            'is_looking_for_group': True
        }
        form = CreateTeamForm(data=form_data)

        # Проверка ошибок валидации полей
        self.assertFalse(form.is_valid())
        self.assertIn('team_name', form.errors)
        self.assertIn('team_info', form.errors)
        self.assertIn('team_lfg_message', form.errors)

        # Убедиться в корректности сообщений об ошибках
        self.assertTrue(any('80' in str(error) or 'длин' in str(error).lower()
                            for error in form.errors['team_name']))
        self.assertTrue(any('800' in str(error) or 'длин' in str(error).lower()
                            for error in form.errors['team_info']))
        self.assertTrue(any('800' in str(error) or 'длин' in str(error).lower()
                            for error in form.errors['team_lfg_message']))

    def test_M196_field_labels_positive(self):
        """
        Тест M196: проверка корректности меток полей
        Тип теста: позитивный
        """
        # Создание экземпляра формы
        form = CreateTeamForm()

        # Проверка меток всех полей
        self.assertEqual(form.fields['team_name'].label, 'Название команды')
        self.assertEqual(form.fields['team_info'].label, 'Информация о команде')
        self.assertEqual(form.fields['team_lfg_message'].label, 'Сообщение в канал поиска участников')
        self.assertEqual(form.fields['is_looking_for_group'].label, 'Открывать ли команду для поиска участников')

        # Сравнение с ожидаемыми значениями (корректное отображение русских названий)
        expected_labels = {
            'team_name': 'Название команды',
            'team_info': 'Информация о команде',
            'is_looking_for_group': 'Открывать ли команду для поиска участников',
            'team_lfg_message': 'Сообщение в канал поиска участников'
        }

        for field_name, expected_label in expected_labels.items():
            self.assertEqual(form.fields[field_name].label, expected_label)

    def test_M197_create_team_minimal_data_positive(self):
        """
        Тест M197: создание команды с минимальными данными
        Тип теста: позитивный
        """
        # Создание формы только с названием
        form_data = {
            'team_name': 'Команда',
            'team_info': '',
            'team_lfg_message': '',
            'is_looking_for_group': False
        }
        form = CreateTeamForm(data=form_data)

        # Проверка валидности и сохранения
        self.assertTrue(form.is_valid())
        team = form.save()

        # Убедиться в корректных значениях по умолчанию
        self.assertEqual(team.team_name, 'Команда')
        self.assertEqual(team.team_info, None)
        self.assertEqual(team.team_lfg_message, None)
        self.assertFalse(team.is_looking_for_group)

        # Проверка сохранения в базе данных
        saved_team = Team.objects.get(id=team.id)
        self.assertEqual(saved_team.team_name, 'Команда')
        self.assertEqual(saved_team.team_info, None)
        self.assertFalse(saved_team.is_looking_for_group)
