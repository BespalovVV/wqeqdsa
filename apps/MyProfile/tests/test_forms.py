from django.test import TestCase
from datetime import date
from apps.MyProfile.forms import ProfileForm
from apps.MyProfile.models import Profile


class ProfileFormTestCase(TestCase):
    def test_M223_create_student_profile_required_fields_positive(self):
        """
        Тест M223: создание профиля студента с обязательными полями
        Тип теста: позитивный
        """
        # Создание формы с данными студента
        form_data = {
            'firstname': 'Иван',
            'lastname': 'Иванов',
            'sername': 'Иванович',
            'birth_date': '1995-01-15',
            'email': 'student@example.com',
            'contact_info': '89991234567',
            'skills': 'Python, JavaScript, HTML',
            'status_id': 'student',
            'direction': 'Веб-разработка',
            'graduate_date': '2024-06-01'
        }

        form = ProfileForm(data=form_data)

        # Проверка валидности формы
        self.assertTrue(form.is_valid())

        # Сохранение и проверка созданного профиля
        profile = form.save()
        self.assertIsNotNone(profile.id)
        self.assertEqual(profile.firstname, 'Иван')
        self.assertEqual(profile.lastname, 'Иванов')
        self.assertEqual(profile.status_id, 'student')
        self.assertEqual(profile.direction, 'Веб-разработка')
        self.assertEqual(profile.graduate_date, date(2024, 6, 1))

        # Проверка специфичных полей студента
        saved_profile = Profile.objects.get(id=profile.id)
        self.assertEqual(saved_profile.direction, 'Веб-разработка')
        self.assertEqual(saved_profile.graduate_date, date(2024, 6, 1))

    def test_M224_teacher_required_fields_validation_negative(self):
        """
        Тест M224: валидация обязательных полей для преподавателя
        Тип теста: негативный
        """
        # Создание формы преподавателя без обязательных полей
        form_data = {
            'firstname': 'Петр',
            'lastname': 'Петров',
            'birth_date': '1980-05-20',
            'email': 'teacher@example.com',
            'contact_info': '89997654321',
            'skills': 'Математика, Физика',
            'status_id': 'teacher',
            # Отсутствующие job_title и department
        }

        form = ProfileForm(data=form_data)

        # Проверка невалидности формы
        self.assertFalse(form.is_valid())

        # Проверка специфичных ошибок валидации
        self.assertIn('job_title', form.errors)
        self.assertIn('department', form.errors)
        self.assertEqual(form.errors['job_title'], ['Это поле обязательно для преподавателей.'])
        self.assertEqual(form.errors['department'], ['Это поле обязательно для преподавателей.'])

    def test_M225_company_required_fields_validation_negative(self):
        """
        Тест M225: валидация обязательных полей для компании
        Тип теста: негативный
        """
        # Создание формы компании без обязательных полей
        form_data = {
            'firstname': 'Анна',
            'lastname': 'Сидорова',
            'birth_date': '1985-03-10',
            'email': 'company@example.com',
            'contact_info': '89995555555',
            'skills': 'Менеджмент, HR',
            'status_id': 'company',
            # Отсутствующие company_title, company_info, company_links
        }

        form = ProfileForm(data=form_data)

        # Проверка невалидности формы
        self.assertFalse(form.is_valid())

        # Проверка ошибок валидации для каждого поля
        self.assertIn('company_title', form.errors)
        self.assertIn('company_info', form.errors)
        self.assertIn('company_links', form.errors)

        # Убедиться в корректности сообщений об ошибках
        self.assertEqual(form.errors['company_title'], ['Это поле обязательно для компаний.'])
        self.assertEqual(form.errors['company_info'], ['Это поле обязательно для компаний.'])
        self.assertEqual(form.errors['company_links'], ['Это поле обязательно для компаний.'])

    def test_M226_date_format_and_widgets_validation_positive(self):
        """
        Тест M226: валидация формата даты и виджетов
        Тип теста: позитивный
        """
        # Создание формы с различными форматами дат
        form_data = {
            'firstname': 'Тест',
            'lastname': 'Пользователь',
            'birth_date': '1990-12-25',  # Формат YYYY-MM-DD
            'email': 'test@example.com',
            'contact_info': '89991111111',
            'skills': 'Тестирование',
            'status_id': 'student',
            'direction': 'QA',
            'graduate_date': '2023-07-15'  # Формат YYYY-MM-DD
        }

        form = ProfileForm(data=form_data)

        # Проверка валидности формы с корректными датами
        self.assertTrue(form.is_valid())

        # Проверка обработки дат
        profile = form.save()
        self.assertEqual(profile.birth_date, date(1990, 12, 25))
        self.assertEqual(profile.graduate_date, date(2023, 7, 15))

        # Проверка атрибутов виджетов
        self.assertEqual(form.fields['birth_date'].widget.attrs['type'], 'date')
        self.assertEqual(form.fields['graduate_date'].widget.attrs['type'], 'date')
        self.assertEqual(form.fields['firstname'].widget.attrs['class'], 'form-control')
        self.assertEqual(form.fields['email'].widget.attrs['class'], 'form-control')
        self.assertEqual(form.fields['contact_info'].widget.attrs['maxlength'], 18)

    def test_M227_conditional_validation_by_status_positive(self):
        """
        Тест M227: условная валидация в зависимости от статуса
        Тип теста: позитивный
        """
        # Создание формы студента с корректными данными
        student_data = {
            'firstname': 'Студент',
            'lastname': 'Тестовый',
            'birth_date': '2000-01-01',
            'email': 'student@test.com',
            'contact_info': '89991111111',
            'skills': 'Python',
            'status_id': 'student',
            'direction': 'Программирование',
            'graduate_date': '2024-06-01'
        }

        student_form = ProfileForm(data=student_data)
        self.assertTrue(student_form.is_valid())

        # Создание формы преподавателя с корректными данными
        teacher_data = {
            'firstname': 'Преподаватель',
            'lastname': 'Тестовый',
            'birth_date': '1975-05-15',
            'email': 'teacher@test.com',
            'contact_info': '89992222222',
            'skills': 'Математика',
            'status_id': 'teacher',
            'job_title': 'Профессор',
            'department': 'Математики'
        }

        teacher_form = ProfileForm(data=teacher_data)
        self.assertTrue(teacher_form.is_valid())

        # Создание формы компании с корректными данными
        company_data = {
            'firstname': 'Представитель',
            'lastname': 'Компании',
            'birth_date': '1980-08-20',
            'email': 'company@test.com',
            'contact_info': '89993333333',
            'skills': 'Менеджмент',
            'status_id': 'company',
            'company_title': 'ТехКорп',
            'company_info': 'IT компания',
            'company_links': 'https://techcorp.com'
        }

        company_form = ProfileForm(data=company_data)
        self.assertTrue(company_form.is_valid())

        # Проверка, что поля других статусов не требуются
        # Студент не должен заполнять поля компании
        student_profile = student_form.save()
        self.assertEqual(student_profile.direction, 'Программирование')
        self.assertIsNone(student_profile.job_title)

        # Преподаватель не должен заполнять поля студента
        teacher_profile = teacher_form.save()
        self.assertEqual(teacher_profile.job_title, 'Профессор')
        self.assertIsNone(teacher_profile.company_title)

        # Компания не должна заполнять поля студента/преподавателя
        company_profile = company_form.save()
        self.assertEqual(company_profile.company_title, 'ТехКорп')
        self.assertIsNone(company_profile.direction)
