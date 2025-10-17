from django.test import TestCase
from django.core.exceptions import ValidationError
from apps.UserSystem.models import CustomUser, Role
from django.contrib.auth.models import Group, Permission

class CustomUserModelTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        # Создание ролей для тестирования
        Group.objects.create(name='Авторизованный пользователь')
        self.role1 = Role.objects.create(role_name='Администратор')
        self.role2 = Role.objects.create(role_name='Модератор')
        self.role3 = Role.objects.create(role_name='Пользователь')

    def test_M271_create_user_basic_data_positive(self):
        """
        Тест M271: создание пользователя с базовыми данными
        Тип теста: позитивный
        """
        # Создание пользователя с базовыми данными
        user = CustomUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        # Проверка успешного создания пользователя
        self.assertIsNotNone(user.id)
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@example.com')
        self.assertTrue(user.check_password('testpass123'))

        # Проверка наследования функциональности AbstractUser
        self.assertTrue(hasattr(user, 'is_active'))
        self.assertTrue(hasattr(user, 'is_staff'))
        self.assertTrue(hasattr(user, 'date_joined'))
        self.assertTrue(user.is_active)  # По умолчанию активен

        # Проверка дополнительных полей установлены по умолчанию
        self.assertIsNone(user.user_mask_name)
        self.assertIsNone(user.user_bio)
        self.assertEqual(user.roles.count(), 0)

        # Проверка сохранения в базе данных
        saved_user = CustomUser.objects.get(id=user.id)
        self.assertEqual(saved_user.username, 'testuser')
        self.assertEqual(saved_user.email, 'test@example.com')

    def test_M272_max_length_validation_negative(self):
        """
        Тест M272: валидация максимальной длины полей
        Тип теста: негативный
        """
        # Создание пользователя с превышением лимитов
        user = CustomUser(
            username='testuser',
            email='test@example.com',
            user_mask_name='a' * 31,  # больше 30 символов
            user_bio='a' * 301  # больше 300 символов
        )

        # Проверка ValidationError при превышении лимитов
        with self.assertRaises(ValidationError) as context:
            user.full_clean()

        # Проверка возникновения ошибок валидации
        errors = context.exception.message_dict
        self.assertIn('user_mask_name', errors)
        self.assertIn('user_bio', errors)

    def test_M273_many_to_many_roles_positive(self):
        """
        Тест M273: работа с ролями через ManyToMany связь
        Тип теста: позитивный
        """
        # Создание пользователя
        user = CustomUser.objects.create_user(
            username='roleuser',
            email='roleuser@example.com',
            password='testpass123'
        )

        # Добавление ролей к пользователю
        user.roles.add(self.role1, self.role2)

        # Проверка корректного добавления ролей
        self.assertEqual(user.roles.count(), 2)
        self.assertIn(self.role1, user.roles.all())
        self.assertIn(self.role2, user.roles.all())

        # Добавление еще одной роли
        user.roles.add(self.role3)
        self.assertEqual(user.roles.count(), 3)

        # Удаление одной роли
        user.roles.remove(self.role1)
        self.assertEqual(user.roles.count(), 2)
        self.assertNotIn(self.role1, user.roles.all())
        self.assertIn(self.role2, user.roles.all())
        self.assertIn(self.role3, user.roles.all())

        # Проверка работы ManyToMany связей
        role_names = [role.role_name for role in user.roles.all()]
        self.assertIn('Модератор', role_names)
        self.assertIn('Пользователь', role_names)

    def test_M274_get_name_method_with_mask_positive(self):
        """
        Тест M274: метод get_name() с маской пользователя
        Тип теста: позитивный
        """
        # Создание пользователя с установленной user_mask_name
        user_with_mask = CustomUser.objects.create_user(
            username='realusername',
            email='masked@example.com',
            password='testpass123',
            user_mask_name='МаскаПользователя'
        )

        # Проверка, что возвращается user_mask_name если установлена
        self.assertEqual(user_with_mask.get_name(), 'МаскаПользователя')

        # Создание пользователя без user_mask_name
        user_without_mask = CustomUser.objects.create_user(
            username='plainusername',
            email='plain@example.com',
            password='testpass123'
        )

        # Проверка, что возвращается username если маска пустая
        self.assertEqual(user_without_mask.get_name(), 'plainusername')

        # Проверка приоритета маски над username
        user_without_mask.user_mask_name = 'НоваяМаска'
        user_without_mask.save()
        self.assertEqual(user_without_mask.get_name(), 'НоваяМаска')

        # Проверка с пустой строкой в маске
        user_without_mask.user_mask_name = ''
        user_without_mask.save()
        self.assertEqual(user_without_mask.get_name(), 'plainusername')

    def test_M275_create_user_full_data_positive(self):
        """
        Тест M275: создание пользователя с полными данными
        Тип теста: позитивный
        """
        # Создание пользователя с полными данными
        user = CustomUser.objects.create_user(
            username='fulluser',
            email='fulluser@example.com',
            password='testpass123',
            first_name='Полное',
            last_name='Имя',
            user_mask_name='ПолнаяМаска',
            user_bio='Полная биография пользователя с описанием его интересов и деятельности'
        )

        # Назначение ролей пользователю
        user.roles.add(self.role1, self.role3)

        # Проверка корректности всех полей
        self.assertEqual(user.username, 'fulluser')
        self.assertEqual(user.email, 'fulluser@example.com')
        self.assertEqual(user.first_name, 'Полное')
        self.assertEqual(user.last_name, 'Имя')
        self.assertEqual(user.user_mask_name, 'ПолнаяМаска')
        self.assertEqual(user.user_bio, 'Полная биография пользователя с описанием его интересов и деятельности')

        # Проверка корректности связей
        self.assertEqual(user.roles.count(), 2)
        self.assertIn(self.role1, user.roles.all())
        self.assertIn(self.role3, user.roles.all())

        # Проверка работы метода get_name()
        self.assertEqual(user.get_name(), 'ПолнаяМаска')

        # Проверка сохранения в базе данных
        saved_user = CustomUser.objects.get(id=user.id)
        self.assertEqual(saved_user.user_mask_name, 'ПолнаяМаска')
        self.assertEqual(saved_user.user_bio, 'Полная биография пользователя с описанием его интересов и деятельности')
        self.assertEqual(saved_user.roles.count(), 2)

    def tearDown(self):
        """Очистка после тестов"""
        CustomUser.objects.all().delete()
        Role.objects.all().delete()
