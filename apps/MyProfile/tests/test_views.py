from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from apps.MyProfile.models import Profile
from apps.core.models import Project, Direction, Skill, EventType
from apps.MyProfile.forms import ProfileForm
from datetime import date


User = get_user_model()

class GetProfileViewTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        self.client = Client()
        Group.objects.get_or_create(name='Авторизованный пользователь')
        # Создание пользователей
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='testuser1@example.com',
            password='testpass123',
            first_name='Иван',
            last_name='Тестовый'
        )

        self.user2 = User.objects.create_user(
            username='testuser2',
            email='testuser2@example.com',
            password='testpass123',
            first_name='Петр',
            last_name='Другой'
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

    def test_M198_display_authorized_user_profile_positive(self):
        """
        Тест M198: отображение профиля авторизованного пользователя
        Тип теста: позитивный
        """
        # Создание профиля пользователя
        profile = Profile.objects.create(
            user=self.user1,
            firstname='Иван',
            lastname='Тестовый',
            sername='Иванович',
            birth_date='1990-01-01',
            skills='Python, Django',
            extrainfo='Дополнительная информация',
            contact_info='test@example.com',
            direction=self.direction,
            graduate_date='2020-06-01',
            status_id=1,
            job_title='Разработчик',
            department='IT',
            company_title='ТестКомпания',
            company_info='Информация о компании',
            company_links='https://company.com',
            links='https://github.com/user'
        )

        # Создание проектов с участием пользователя
        project1 = Project.objects.create(
            project_name='Проект как автор',
            project_info='Описание проекта',
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now(),
            project_end=timezone.now() + timedelta(days=30),
            project_status='act'
        )
        project1.project_authors.add(self.user1)

        project2 = Project.objects.create(
            project_name='Проект как участник',
            project_info='Описание проекта 2',
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now(),
            project_end=timezone.now() + timedelta(days=30),
            project_status='act'
        )
        project2.project_participants.add(self.user1)

        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('MyProfile:get_profile')
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка рендеринга шаблона
        self.assertTemplateUsed(response, 'MyProfile/main_profile.html')

        # Проверка контекста содержит все поля профиля
        context = response.context
        self.assertEqual(context['first_name'], 'Иван')
        self.assertEqual(context['last_name'], 'Тестовый')
        self.assertEqual(context['sername'], 'Иванович')
        self.assertEqual(context['email'], self.user1.email)
        self.assertEqual(context['skills'], 'Python, Django')
        self.assertEqual(context['extrainfo'], 'Дополнительная информация')
        self.assertEqual(context['contact_info'], 'test@example.com')
        self.assertEqual(context['direction'], self.direction.direction_name)

        # Проверка списка проектов пользователя в контексте
        projects_in_context = list(context['project_list'])
        self.assertEqual(len(projects_in_context), 2)
        self.assertIn(project1, projects_in_context)
        self.assertIn(project2, projects_in_context)

    def test_M199_redirect_when_profile_not_exists_positive(self):
        """
        Тест M199: редирект при отсутствии профиля
        Тип теста: позитивный
        """
        # Авторизация пользователя без профиля
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('MyProfile:get_profile')
        response = self.client.get(url)

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 302)

        # Проверка редиректа на создание профиля
        self.assertRedirects(response, reverse('MyProfile:create_profile'))

    def test_M200_unauthorized_user_access_negative(self):
        """
        Тест M200: доступ неавторизованного пользователя
        Тип теста: негативный
        """
        # Выход из системы
        self.client.logout()

        # Выполнение GET-запроса
        url = reverse('MyProfile:get_profile')
        response = self.client.get(url)

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 302)

        # Проверка перехода на страницу авторизации
        self.assertIn('/login/', response.url)

    def test_M201_display_user_projects_in_context_positive(self):
        """
        Тест M201: отображение проектов пользователя в контексте
        Тип теста: позитивный
        """
        # Создание профиля пользователя
        profile = Profile.objects.create(
            user=self.user1,
            firstname='Иван',
            lastname='Тестовый',
            direction=self.direction
        )

        # Создание проектов пользователя
        user_project1 = Project.objects.create(
            project_name='Проект пользователя 1',
            project_info='Описание',
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now(),
            project_end=timezone.now() + timedelta(days=30)
        )
        user_project1.project_authors.add(self.user1)

        user_project2 = Project.objects.create(
            project_name='Проект пользователя 2',
            project_info='Описание',
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now(),
            project_end=timezone.now() + timedelta(days=30)
        )
        user_project2.project_participants.add(self.user1)

        # Создание проектов других пользователей
        other_project = Project.objects.create(
            project_name='Проект другого пользователя',
            project_info='Описание',
            event_type=self.event_type,
            direction_type=self.direction,
            project_start=timezone.now(),
            project_end=timezone.now() + timedelta(days=30)
        )
        other_project.project_authors.add(self.user2)

        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('MyProfile:get_profile')
        response = self.client.get(url)

        # Проверка фильтрации проектов в контексте
        projects_in_context = list(response.context['project_list'])
        self.assertEqual(len(projects_in_context), 2)
        self.assertIn(user_project1, projects_in_context)
        self.assertIn(user_project2, projects_in_context)
        self.assertNotIn(other_project, projects_in_context)

    def test_M202_profile_data_correctness_in_context_positive(self):
        """
        Тест M202: корректность данных профиля в контексте
        Тип теста: позитивный
        """
        # Создание пользователя с полным профилем
        profile = Profile.objects.create(
            user=self.user1,
            firstname='Иван',
            lastname='Тестовый',
            sername='Иванович',
            birth_date='1990-01-01',
            skills='Python, Django, JavaScript',
            extrainfo='Опытный разработчик',
            contact_info='+7-999-123-45-67',
            direction=self.direction,
            graduate_date='2020-06-01',
            status_id=2,
            job_title='Senior Developer',
            department='Backend Development',
            company_title='ТехКомпания',
            company_info='Ведущая IT компания',
            company_links='https://techcompany.com',
            links='https://github.com/ivan, https://linkedin.com/in/ivan'
        )

        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('MyProfile:get_profile')
        response = self.client.get(url)

        # Проверка соответствия всех полей в контексте
        context = response.context

        # Проверка основных полей профиля
        self.assertEqual(context['first_name'], profile.firstname)
        self.assertEqual(context['last_name'], profile.lastname)
        self.assertEqual(context['sername'], profile.sername)
        self.assertEqual(context['birth_date'],  str(profile.birth_date))
        self.assertEqual(context['skills'], profile.skills)
        self.assertEqual(context['extrainfo'], profile.extrainfo)
        self.assertEqual(context['contact_info'], profile.contact_info)
        self.assertEqual(context['direction'], profile.direction)
        self.assertEqual(context['graduate_date'], profile.graduate_date)
        self.assertEqual(context['status_id'], str(profile.status_id))
        self.assertEqual(context['job_title'], profile.job_title)
        self.assertEqual(context['department'], profile.department)
        self.assertEqual(context['company_title'], profile.company_title)
        self.assertEqual(context['company_info'], profile.company_info)
        self.assertEqual(context['company_links'], profile.company_links)
        self.assertEqual(context['links'], profile.links)

        # Убедиться в корректности email из User модели
        self.assertEqual(context['email'], self.user1.email)
        self.assertNotEqual(context['email'], profile.contact_info)


class CreateProfileViewTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        self.client = Client()
        Group.objects.create(name='Авторизованный пользователь')
        # Создание пользователей
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='testuser1@example.com',
            password='testpass123',
            first_name='Иван',
            last_name='Тестовый'
        )

        self.user2 = User.objects.create_user(
            username='testuser2',
            email='testuser2@example.com',
            password='testpass123',
            first_name='Петр',
            last_name='Профильный'
        )

        # Создание направления для профиля
        self.direction = Direction.objects.create(
            direction_name='Веб-разработка',
            direction_info='Разработка веб-приложений'
        )

    def test_M203_create_profile_valid_data_positive(self):
        """
        Тест M203: создание профиля с валидными данными
        Тип теста: позитивный
        """
        # Авторизация пользователя без профиля
        self.client.login(username='testuser1', password='testpass123')

        # Подготовка валидных данных формы
        form_data = {
            'firstname': 'Иван',
            'lastname': 'Тестовый',
            'sername': 'Иванович',
            'birth_date': '1990-01-01',
            'skills': 'Python, Django',
            'extrainfo': 'Опытный разработчик',
            'contact_info': '+7-999-123-45-67',
            'direction': self.direction.id,
            'graduate_date': '2020-06-01',
            'status_id': 1,
            'job_title': 'Разработчик',
            'department': 'IT',
            'company_title': 'ТестКомпания',
            'company_info': 'Информация о компании',
            'company_links': 'https://company.com',
            'links': 'https://github.com/user'
        }

        # Отправка POST-запроса с валидными данными
        url = reverse('MyProfile:create_profile')
        response = self.client.post(url, form_data)

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 200)

        # Проверка перенаправления на get_profile
        self.assertRedirects(response, reverse('MyProfile:get_profile'))

        # Проверка создания профиля в базе данных
        self.assertTrue(Profile.objects.filter(user=self.user1).exists())

        # Проверка привязки профиля к текущему пользователю
        created_profile = Profile.objects.get(user=self.user1)
        self.assertEqual(created_profile.user, self.user1)
        self.assertEqual(created_profile.firstname, 'Иван')
        self.assertEqual(created_profile.lastname, 'Тестовый')

    def test_M204_display_create_profile_form_positive(self):
        """
        Тест M204: отображение формы создания профиля
        Тип теста: позитивный
        """
        # Авторизация пользователя без профиля
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('MyProfile:create_profile')
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка рендеринга шаблона
        self.assertTemplateUsed(response, 'MyProfile/create_profile.html')

        # Проверка наличия формы ProfileForm в контексте
        self.assertIn('form', response.context)
        self.assertIsInstance(response.context['form'], ProfileForm)

    def test_M205_redirect_existing_profile_positive(self):
        """
        Тест M205: редирект при существующем профиле
        Тип теста: позитивный
        """
        # Создание профиля для пользователя
        existing_profile = Profile.objects.create(
            user=self.user2,
            firstname='Петр',
            lastname='Профильный',
            direction=self.direction
        )

        # Авторизация пользователя с существующим профилем
        self.client.login(username='testuser2', password='testpass123')

        # Проверка количества профилей до запроса
        initial_profile_count = Profile.objects.count()

        # Выполнение GET-запроса
        url = reverse('MyProfile:create_profile')
        response = self.client.get(url)

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 302)

        # Проверка перенаправления на get_profile
        self.assertRedirects(response, reverse('MyProfile:get_profile'))

        # Проверка, что новый профиль не создается
        self.assertEqual(Profile.objects.count(), initial_profile_count)

        # Проверка POST-запроса с существующим профилем
        form_data = {
            'firstname': 'Новое имя',
            'lastname': 'Новая фамилия',
            'direction': self.direction.id
        }
        response_post = self.client.post(url, form_data)

        # Проверка редиректа и отсутствия создания нового профиля
        self.assertEqual(response_post.status_code, 302)
        self.assertEqual(Profile.objects.count(), initial_profile_count)

    def test_M206_invalid_form_data_negative(self):
        """
        Тест M206: обработка невалидных данных формы
        Тип теста: негативный
        """
        # Авторизация пользователя без профиля
        self.client.login(username='testuser1', password='testpass123')

        # Подготовка невалидных данных (отсутствуют обязательные поля)
        invalid_form_data = {
            'firstname': '',  # Пустое обязательное поле
            'lastname': '',  # Пустое обязательное поле
            'birth_date': 'invalid-date',  # Неверный формат даты
            'skills': 'a' * 1001,  # Превышение максимальной длины
        }

        # Проверка количества профилей до запроса
        initial_profile_count = Profile.objects.count()

        # Отправка POST-запроса с невалидными данными
        url = reverse('MyProfile:create_profile')
        response = self.client.post(url, invalid_form_data)

        # Проверка статус-кода 200 (форма с ошибками)
        self.assertEqual(response.status_code, 200)

        # Проверка рендеринга формы с ошибками
        self.assertTemplateUsed(response, 'MyProfile/create_profile.html')

        # Проверка, что профиль не создается в базе данных
        self.assertEqual(Profile.objects.count(), initial_profile_count)
        self.assertFalse(Profile.objects.filter(user=self.user1).exists())

        # Проверка наличия ошибок валидации в форме
        self.assertIn('form', response.context)
        form = response.context['form']
        self.assertFalse(form.is_valid())
        self.assertTrue(len(form.errors) > 0)

    def test_M207_unauthorized_user_access_negative(self):
        """
        Тест M207: доступ неавторизованного пользователя
        Тип теста: негативный
        """
        # Выход из системы
        self.client.logout()

        # Выполнение GET-запроса без авторизации
        url = reverse('MyProfile:create_profile')
        response = self.client.get(url)

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 302)

        # Проверка перенаправления на страницу авторизации
        self.assertIn('/login/', response.url)

        # Проверка POST-запроса без авторизации
        form_data = {
            'firstname': 'Тест',
            'lastname': 'Пользователь',
            'direction': self.direction.id
        }
        response_post = self.client.post(url, form_data)

        # Проверка редиректа на login
        self.assertEqual(response_post.status_code, 302)
        self.assertIn('/login/', response_post.url)


class DeleteProfileViewTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        self.client = Client()
        Group.objects.create(name='Авторизованный пользователь')
        # Создание пользователей
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='testuser1@example.com',
            password='testpass123',
            first_name='Иван',
            last_name='Тестовый'
        )

        self.user2 = User.objects.create_user(
            username='testuser2',
            email='testuser2@example.com',
            password='testpass123',
            first_name='Петр',
            last_name='Другой'
        )

        # Создание направления для профилей
        self.direction = Direction.objects.create(
            direction_name='Веб-разработка',
            direction_info='Разработка веб-приложений'
        )

    def test_M208_delete_profile_authorized_user_positive(self):
        """
        Тест M208: удаление профиля авторизованного пользователя
        Тип теста: позитивный
        """
        # Создание профиля пользователя
        profile = Profile.objects.create(
            user=self.user1,
            firstname='Иван',
            lastname='Тестовый',
            direction=self.direction
        )

        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Проверка существования профиля до удаления
        self.assertTrue(Profile.objects.filter(user=self.user1).exists())

        # Выполнение запроса к представлению
        url = reverse('MyProfile:delete_profile')
        response = self.client.get(url)

        # Проверка HTTP 302
        self.assertEqual(response.status_code, 302)

        # Проверка редиректа на '/news'
        self.assertEqual(response.url, '/news')

        # Проверка удаления профиля из базы данных
        self.assertFalse(Profile.objects.filter(user=self.user1).exists())

    def test_M209_missing_profile_handling_negative(self):
        """
        Тест M209: обработка отсутствующего профиля
        Тип теста: негативный
        """
        # Авторизация пользователя без профиля
        self.client.login(username='testuser1', password='testpass123')

        # Убеждаемся, что профиля нет
        self.assertFalse(Profile.objects.filter(user=self.user1).exists())

        # Выполнение запроса к представлению
        url = reverse('MyProfile:delete_profile')

        # Проверка возникновения исключения DoesNotExist
        with self.assertRaises(Profile.DoesNotExist):
            self.client.get(url)

    def test_M210_unauthorized_user_access_negative(self):
        """
        Тест M210: доступ неавторизованного пользователя
        Тип теста: негативный
        """
        # Выход из системы
        self.client.logout()

        # Выполнение запроса к представлению
        url = reverse('MyProfile:delete_profile')
        response = self.client.get(url)

        # Проверка HTTP 302
        self.assertEqual(response.status_code, 302)

        # Проверка редиректа на страницу входа
        self.assertIn('/login/', response.url)

    def test_M211_redirect_url_correctness_positive(self):
        """
        Тест M211: проверка корректности редиректа
        Тип теста: позитивный
        """
        # Создание профиля пользователя
        profile = Profile.objects.create(
            user=self.user1,
            firstname='Иван',
            lastname='Тестовый',
            direction=self.direction
        )

        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение запроса
        url = reverse('MyProfile:delete_profile')
        response = self.client.get(url)

        # Проверка точного URL редиректа
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/news')

        # Проверка корректного URL в Location заголовке
        self.assertEqual(response['Location'], '/news')

    def test_M212_deletion_security_positive(self):
        """
        Тест M212: проверка безопасности удаления
        Тип теста: позитивный
        """
        # Создание профилей для двух пользователей
        profile1 = Profile.objects.create(
            user=self.user1,
            firstname='Иван',
            lastname='Тестовый',
            direction=self.direction
        )

        profile2 = Profile.objects.create(
            user=self.user2,
            firstname='Петр',
            lastname='Другой',
            direction=self.direction
        )

        # Проверка существования обоих профилей
        self.assertTrue(Profile.objects.filter(user=self.user1).exists())
        self.assertTrue(Profile.objects.filter(user=self.user2).exists())

        # Авторизация под одним пользователем
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение удаления
        url = reverse('MyProfile:delete_profile')
        response = self.client.get(url)

        # Проверка успешного удаления
        self.assertEqual(response.status_code, 302)

        # Проверка, что удален только профиль текущего пользователя
        self.assertFalse(Profile.objects.filter(user=self.user1).exists())

        # Проверка, что профили других пользователей остаются
        self.assertTrue(Profile.objects.filter(user=self.user2).exists())

        # Дополнительная проверка количества профилей
        self.assertEqual(Profile.objects.count(), 1)
        remaining_profile = Profile.objects.first()
        self.assertEqual(remaining_profile.user, self.user2)


class UpdateProfileViewTestCase(TestCase):
    def setUp(self):
        Group.objects.create(name='Авторизованный пользователь')
        """Настройка тестовых данных"""
        self.client = Client()

        # Создание пользователей
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='testuser1@example.com',
            password='testpass123',
            first_name='Иван',
            last_name='Тестовый'
        )

        self.user2 = User.objects.create_user(
            username='testuser2',
            email='testuser2@example.com',
            password='testpass123',
            first_name='Петр',
            last_name='Безпрофильный'
        )

        # Создание направления для профилей
        self.direction = Direction.objects.create(
            direction_name='Веб-разработка',
            direction_info='Разработка веб-приложений'
        )

        # Создание профиля для user1
        self.profile = Profile.objects.create(
            user=self.user1,
            firstname='Старое',
            lastname='Имя',
            sername='Старое отчество',
            birth_date=date(1990, 1, 1),
            skills='Python',
            extrainfo='Старая информация',
            contact_info='Старый контакт',
            direction=self.direction,
            graduate_date=date(2020, 1, 1),
            status_id=1,
            job_title='Старая должность',
            department='Старый отдел',
            company_title='Старая компания',
            company_info='Старая информация о компании',
            company_links='http://oldcompany.com',
            links='http://oldlinks.com'
        )

    def test_M213_update_profile_valid_data_positive(self):
        """
        Тест M213: обновление профиля с валидными данными
        Тип теста: позитивный
        """
        # Авторизация пользователя
        self.client.login(username='testuser1', password='testpass123')

        # Подготовка обновленных валидных данных
        updated_data = {
            'firstname': 'Новое',
            'lastname': 'Имя',
            'sername': 'Новое отчество',
            'birth_date': '1991-02-02',
            'skills': 'Python, Django, JavaScript',
            'extrainfo': 'Обновленная информация',
            'contact_info': '+7-999-888-77-66',
            'direction': self.direction.id,
            'graduate_date': '2021-02-02',
            'status_id': 2,
            'job_title': 'Senior Developer',
            'department': 'Backend Development',
            'company_title': 'Новая компания',
            'company_info': 'Новая информация о компании',
            'company_links': 'http://newcompany.com',
            'links': 'http://newlinks.com'
        }

        # Отправка POST-запроса с обновленными данными
        url = reverse('MyProfile:update_profile')
        response = self.client.post(url, updated_data)

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 302)

        # Проверка перенаправления на get_profile
        self.assertRedirects(response, reverse('MyProfile:get_profile'))

        # Проверка обновления данных профиля в базе данных
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.firstname, 'Новое')
        self.assertEqual(self.profile.sername, 'Новое отчество')
        self.assertEqual(self.profile.skills, 'Python, Django, JavaScript')
        self.assertEqual(self.profile.status_id, 2)
        self.assertEqual(self.profile.job_title, 'Senior Developer')
        self.assertEqual(self.profile.company_title, 'Новая компания')

    def test_M214_display_update_profile_form_positive(self):
        """
        Тест M214: отображение формы редактирования профиля
        Тип теста: позитивный
        """
        # Авторизация пользователя с существующим профилем
        self.client.login(username='testuser1', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('MyProfile:update_profile')
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка рендеринга шаблона
        self.assertTemplateUsed(response, 'MyProfile/update_profile.html')

        # Проверка наличия формы в контексте
        self.assertIn('form', response.context)
        form = response.context['form']
        self.assertIsInstance(form, ProfileForm)

        # Проверка, что форма заполнена текущими данными профиля
        self.assertEqual(form.instance, self.profile)
        self.assertEqual(form.initial.get('firstname', form.instance.firstname), 'Старое')
        self.assertEqual(form.initial.get('lastname', form.instance.lastname), 'Имя')
        self.assertEqual(form.initial.get('skills', form.instance.skills), 'Python')

    def test_M215_missing_profile_handling_negative(self):
        """
        Тест M215: обработка отсутствующего профиля
        Тип теста: негативный
        """
        # Авторизация пользователя без профиля
        self.client.login(username='testuser2', password='testpass123')

        # Убеждаемся, что у пользователя нет профиля
        self.assertFalse(Profile.objects.filter(user=self.user2).exists())

        # Выполнение запроса к представлению
        url = reverse('MyProfile:update_profile')

        # Проверка возникновения исключения DoesNotExist
        with self.assertRaises(Profile.DoesNotExist):
            self.client.get(url)

    def test_M216_invalid_form_data_negative(self):
        """
        Тест M216: обработка невалидных данных формы
        Тип теста: негативный
        """
        # Авторизация пользователя с профилем
        self.client.login(username='testuser1', password='testpass123')

        # Сохранение исходных данных для сравнения
        original_firstname = self.profile.firstname
        original_skills = self.profile.skills
        original_status_id = self.profile.status_id

        # Подготовка невалидных данных
        invalid_data = {
            'firstname': '',  # Пустое обязательное поле
            'lastname': '',  # Пустое обязательное поле
            'birth_date': 'invalid-date',  # Неверный формат даты
            'skills': 'a' * 1001,  # Превышение максимальной длины
            'extrainfo': 'b' * 2001,  # Превышение лимита
            'direction': 9999,  # Несуществующее направление
            'status_id': 'invalid'  # Неверный тип данных
        }

        # Отправка POST-запроса с невалидными данными
        url = reverse('MyProfile:update_profile')
        response = self.client.post(url, invalid_data)

        # Проверка статус-кода 200 (форма с ошибками)
        self.assertEqual(response.status_code, 200)

        # Проверка рендеринга формы с ошибками
        self.assertTemplateUsed(response, 'MyProfile/update_profile.html')

        # Проверка наличия ошибок в форме
        self.assertIn('form', response.context)
        form = response.context['form']
        self.assertFalse(form.is_valid())
        self.assertTrue(len(form.errors) > 0)

        # Проверка, что данные профиля не изменились
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.firstname, original_firstname)
        self.assertEqual(self.profile.skills, original_skills)
        self.assertEqual(int(self.profile.status_id), original_status_id)

    def test_M217_unauthorized_user_access_negative(self):
        """
        Тест M217: доступ неавторизованного пользователя
        Тип теста: негативный
        """
        # Выход из системы
        self.client.logout()

        # Выполнение GET-запроса без авторизации
        url = reverse('MyProfile:update_profile')
        response = self.client.get(url)

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 302)

        # Проверка перенаправления на страницу авторизации
        self.assertIn('/login/', response.url)

        # Проверка POST-запроса без авторизации
        form_data = {
            'firstname': 'Тест',
            'lastname': 'Пользователь',
            'direction': self.direction.id
        }
        response_post = self.client.post(url, form_data)

        # Проверка редиректа на login
        self.assertEqual(response_post.status_code, 302)
        self.assertIn('/login/', response_post.url)