from django.test import TestCase
from apps.NewsFeed.forms import CreateNewsForm
from apps.NewsFeed.models import NewsArticle, Tag


class CreateNewsFormTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        # Создание тегов для тестирования
        self.tag1 = Tag.objects.create(tag_name='Технологии')
        self.tag2 = Tag.objects.create(tag_name='Новости')
        self.tag3 = Tag.objects.create(tag_name='Спорт')

    def test_M266_create_news_valid_data_positive(self):
        """
        Тест M266: создание новости с валидными данными
        Тип теста: позитивный
        """
        # Создание формы с валидными данными
        form_data = {
            'news_title': 'Заголовок новости',
            'news_text': 'Содержание новости',
            'tags': [self.tag1.id, self.tag2.id]
        }
        form = CreateNewsForm(data=form_data)

        # Проверка валидности формы
        self.assertTrue(form.is_valid())

        # Сохранение и проверка созданной статьи
        article = form.save()
        self.assertIsNotNone(article.id)
        self.assertEqual(article.news_title, 'Заголовок новости')
        self.assertEqual(article.news_text, 'Содержание новости')

        # Проверка корректной привязки тегов
        article_tags = list(article.tags.all())
        self.assertEqual(len(article_tags), 2)
        self.assertIn(self.tag1, article_tags)
        self.assertIn(self.tag2, article_tags)

    def test_M267_required_fields_validation_negative(self):
        """
        Тест M267: валидация обязательных полей
        Тип теста: негативный
        """
        # Создание формы с пустыми данными
        form_data = {
            'news_title': '',
            'news_text': '',
            'tags': []
        }
        form = CreateNewsForm(data=form_data)

        # Проверка невалидности формы
        self.assertFalse(form.is_valid())

        # Проверка наличия ошибок для обязательных полей
        self.assertIn('news_title', form.errors)
        self.assertIn('news_text', form.errors)

    def test_M268_field_labels_correctness_positive(self):
        """
        Тест M268: проверка корректности меток полей
        Тип теста: позитивный
        """
        # Создание экземпляра формы
        form = CreateNewsForm()

        # Проверка меток всех полей
        self.assertEqual(form.fields['news_title'].label, 'Заголовок')
        self.assertEqual(form.fields['news_text'].label, 'Текст статьи')
        self.assertEqual(form.fields['tags'].label, 'Тэги')

        # Сравнение с ожидаемыми значениями (корректное отображение русских названий)
        expected_labels = {
            'news_title': 'Заголовок',
            'news_text': 'Текст статьи',
            'tags': 'Тэги'
        }

        for field_name, expected_label in expected_labels.items():
            self.assertEqual(form.fields[field_name].label, expected_label)

    def test_M269_many_to_many_tags_field_positive(self):
        """
        Тест M269: работа с ManyToMany полем tags
        Тип теста: позитивный
        """
        # Создание формы с множественным выбором тегов
        form_data_multiple = {
            'news_title': 'Новость с несколькими тегами',
            'news_text': 'Содержание новости с тегами',
            'tags': [self.tag1.id, self.tag2.id, self.tag3.id]
        }
        form_multiple = CreateNewsForm(data=form_data_multiple)

        # Проверка корректной обработки тегов
        self.assertTrue(form_multiple.is_valid())
        article_multiple = form_multiple.save()
        self.assertEqual(article_multiple.tags.count(), 3)

        # Создание формы с пустым списком тегов
        form_data_empty = {
            'news_title': 'Новость без тегов',
            'news_text': 'Содержание новости без тегов',
            'tags': []
        }
        form_empty = CreateNewsForm(data=form_data_empty)

        # Проверка, что форма работает без тегов
        self.assertTrue(form_empty.is_valid())
        article_empty = form_empty.save()
        self.assertEqual(article_empty.tags.count(), 0)

        # Убедиться в корректности ManyToMany операций
        # Добавление тегов после создания
        article_empty.tags.add(self.tag1)
        self.assertEqual(article_empty.tags.count(), 1)

    def test_M270_max_length_validation_negative(self):
        """
        Тест M270: валидация максимальной длины полей
        Тип теста: негативный
        """
        # Создание формы с превышением лимитов
        form_data = {
            'news_title': 'a' * 201,  # больше 200 символов
            'news_text': 'Очень длинный текст новости ' * 100,  # Очень длинный текст
            'tags': [self.tag1.id]
        }
        form = CreateNewsForm(data=form_data)

        # Проверка ошибок валидации полей
        self.assertFalse(form.is_valid())
        self.assertIn('news_title', form.errors)

        # Убедиться в корректности сообщений об ошибках
        self.assertTrue(any('200' in str(error) or 'длин' in str(error).lower()
                            for error in form.errors['news_title']))

