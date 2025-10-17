from django.test import TestCase
from django.core.exceptions import ValidationError
from datetime import date
from apps.MyProfile.models import Profile
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

User = get_user_model()
class ProfileModelTestCase(TestCase):
    def setUp(self):
        Group.objects.create(name='Авторизованный пользователь')
        """Настройка тестовых данных"""
        # Создание пользователей
        self.user1 = User.objects.create_user(
            username='student1',
            email='student@example.com',
            password='testpass123'
        )

        self.user2 = User.objects.create_user(
            username='teacher1',
            email='teacher@example.com',
            password='testpass123'
        )

        self.user3 = User.objects.create_user(
            username='company1',
            email='company@example.com',
            password='testpass123'
        )

        self.user4 = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_M218_create_student_profile_positive(self):
        """
        Тест M218: создание профиля студента с базовыми данными
        Тип теста: позитивный
        """
        # Создание профиля студента
        profile = Profile.objects.create(
            user=self.user1,
            firstname='Иван',
            lastname='Иванов',
            sername='Иванович',
            status_id='student',
            direction='Веб-разработка',
            skills='Python, HTML, CSS',
            email='student@example.com',
            contact_info='89991234567'
        )

        # Проверка успешного создания профиля
        self.assertIsNotNone(profile.id)
        self.assertEqual(profile.firstname, 'Иван')
        self.assertEqual(profile.lastname, 'Иванов')
        self.assertEqual(profile.status_id, 'student')
        self.assertEqual(profile.direction, 'Веб-разработка')

        # Проверка строкового представления
        self.assertEqual(str(profile), self.user1.email)

        # Проверка сохранения в базе данных
        saved_profile = Profile.objects.get(id=profile.id)
        self.assertEqual(saved_profile.user, self.user1)
        self.assertEqual(saved_profile.status_id, 'student')
        self.assertEqual(saved_profile.direction, 'Веб-разработка')

    def test_M219_status_validation_negative(self):
        """
        Тест M219: валидация выбора статуса профиля
        Тип теста: негативный
        """
        # Создание профиля с некорректным статусом
        profile = Profile(
            user=self.user1,
            firstname='Тест',
            lastname='Пользователь',
            status_id='invalid_status',  # Некорректный статус
            skills='Test skills',
            email='test@example.com',
            contact_info='89991234567'
        )

        # Проверка ValidationError при некорректном статусе
        with self.assertRaises(ValidationError) as context:
            profile.full_clean()

        # Проверка, что ошибка связана с полем status_id
        self.assertIn('status_id', context.exception.message_dict)

    def test_M220_field_length_validation_negative(self):
        """
        Тест M220: валидация максимальной длины полей
        Тип теста: негативный
        """
        # Создание профиля с превышением лимитов полей
        profile = Profile(
            user=self.user1,
            firstname='a' * 31,  # Больше 30 символов
            lastname='Тест',
            skills='a' * 501,  # Больше 500 символов
            email='test@example.com',
            contact_info='a' * 19,  # Больше 18 символов
            status_id='student'
        )

        # Проверка ValidationError при превышении лимитов
        with self.assertRaises(ValidationError) as context:
            profile.full_clean()

        # Проверка ошибок валидации для каждого поля
        errors = context.exception.message_dict
        self.assertIn('firstname', errors)
        self.assertIn('skills', errors)
        self.assertIn('contact_info', errors)

    def test_M221_cascade_delete_user_positive(self):
        """
        Тест M221: каскадное удаление при удалении пользователя
        Тип теста: позитивный
        """
        # Создание профиля, связанного с пользователем
        profile = Profile.objects.create(
            user=self.user4,
            firstname='Тест',
            lastname='Пользователь',
            status_id='student',
            skills='Test skills',
            email='test@example.com',
            contact_info='89991234567'
        )

        profile_id = profile.id
        user_id = self.user4.id

        # Проверка существования профиля
        self.assertTrue(Profile.objects.filter(id=profile_id).exists())

        # Удаление пользователя
        self.user4.delete()

        # Проверка автоматического удаления профиля (CASCADE)
        self.assertFalse(Profile.objects.filter(id=profile_id).exists())

        # Проверка, что пользователь действительно удален
        self.assertFalse(User.objects.filter(id=user_id).exists())

    def test_M222_create_different_profile_types_positive(self):
        """
        Тест M222: создание профилей разных типов
        Тип теста: позитивный
        """
        # Создание профиля студента
        student_profile = Profile.objects.create(
            user=self.user1,
            firstname='Студент',
            lastname='Тестовый',
            status_id='student',
            direction='Информатика',
            graduate_date=date(2024, 6, 1),
            skills='Python',
            email='student@test.com',
            contact_info='89991111111'
        )

        # Создание профиля преподавателя
        teacher_profile = Profile.objects.create(
            user=self.user2,
            firstname='Преподаватель',
            lastname='Тестовый',
            status_id='teacher',
            job_title='Доцент',
            department='Информатики',
            company_title='Университет',
            skills='Математика',
            email='teacher@test.com',
            contact_info='89992222222'
        )

        # Создание профиля компании
        company_profile = Profile.objects.create(
            user=self.user3,
            firstname='Представитель',
            lastname='Компании',
            status_id='company',
            company_title='ТехКомпания',
            company_info='IT компания',
            company_links='https://company.com',
            job_title='HR',
            skills='Рекрутинг',
            email='company@test.com',
            contact_info='89993333333'
        )

        # Проверка корректности создания всех типов профилей
        self.assertEqual(student_profile.status_id, 'student')
        self.assertEqual(student_profile.direction, 'Информатика')
        self.assertEqual(student_profile.graduate_date, date(2024, 6, 1))

        self.assertEqual(teacher_profile.status_id, 'teacher')
        self.assertEqual(teacher_profile.job_title, 'Доцент')
        self.assertEqual(teacher_profile.department, 'Информатики')
        self.assertEqual(teacher_profile.company_title, 'Университет')

        self.assertEqual(company_profile.status_id, 'company')
        self.assertEqual(company_profile.company_title, 'ТехКомпания')
        self.assertEqual(company_profile.company_info, 'IT компания')
        self.assertEqual(company_profile.company_links, 'https://company.com')

        # Проверка сохранения специфичных полей
        self.assertEqual(Profile.objects.filter(status_id='student').count(), 1)
        self.assertEqual(Profile.objects.filter(status_id='teacher').count(), 1)
        self.assertEqual(Profile.objects.filter(status_id='company').count(), 1)

        # Проверка строкового представления для каждого типа
        self.assertEqual(str(student_profile), self.user1.email)
        self.assertEqual(str(teacher_profile), self.user2.email)
        self.assertEqual(str(company_profile), self.user3.email)


