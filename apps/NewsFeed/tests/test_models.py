from django.test import TestCase
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from apps.NewsFeed.models import NewsArticle, Tag, Comment
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission

CustomUser = get_user_model()
class NewsArticleModelTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        # Создание пользователя-автора
        Group.objects.create(name='Авторизованный пользователь')
        self.author = CustomUser.objects.create_user(
            username='author1',
            email='author1@example.com',
            password='testpass123'
        )

        # Создание тегов
        self.tag1 = Tag.objects.create(tag_name='Технологии')
        self.tag2 = Tag.objects.create(tag_name='Новости')
        self.tag3 = Tag.objects.create(tag_name='Спорт')

    def test_M253_create_news_article_basic_data_positive(self):
        """
        Тест M253: создание новостной статьи с базовыми данными
        Тип теста: позитивный
        """
        # Создание статьи с базовыми данными
        article = NewsArticle.objects.create(
            news_title='Тестовая новость',
            news_text='Содержание новости',
            author=self.author,
            pub_date=timezone.now().date()
        )

        # Проверка успешного создания статьи
        self.assertIsNotNone(article.id)
        self.assertEqual(article.news_title, 'Тестовая новость')
        self.assertEqual(article.news_text, 'Содержание новости')
        self.assertEqual(article.author, self.author)

        # Проверка строкового представления
        self.assertEqual(str(article), 'Тестовая новость')

        # Проверка значений по умолчанию
        self.assertEqual(article.news_main_text_culling, 800)  # Значение по умолчанию

        # Проверка сохранения в базе данных
        saved_article = NewsArticle.objects.get(id=article.id)
        self.assertEqual(saved_article.news_title, 'Тестовая новость')
        self.assertEqual(saved_article.author, self.author)

    def test_M254_news_main_text_culling_validation_negative(self):
        """
        Тест M254: валидация поля news_main_text_culling
        Тип теста: негативный
        """
        # Создание статьи с значением меньше минимума (0)
        article_low = NewsArticle(
            news_title='Новость с низким culling',
            news_text='Содержание новости',
            author=self.author,
            news_main_text_culling=0
        )

        # Проверка ValidationError при значении меньше минимума
        with self.assertRaises(ValidationError) as context_low:
            article_low.full_clean()

        self.assertIn('news_main_text_culling', context_low.exception.message_dict)

        # Создание статьи с значением больше максимума (801)
        article_high = NewsArticle(
            news_title='Новость с высоким culling',
            news_text='Содержание новости',
            author=self.author,
            news_main_text_culling=801
        )

        # Проверка ValidationError при значении больше максимума
        with self.assertRaises(ValidationError) as context_high:
            article_high.full_clean()

        self.assertIn('news_main_text_culling', context_high.exception.message_dict)

    def test_M255_many_to_many_tags_positive(self):
        """
        Тест M255: работа с тегами через ManyToMany связь
        Тип теста: позитивный
        """
        # Создание статьи
        article = NewsArticle.objects.create(
            news_title='Новость с тегами',
            news_text='Содержание новости с тегами',
            author=self.author
        )

        # Добавление тегов к статье
        article.tags.add(self.tag1, self.tag2)

        # Проверка корректного добавления тегов
        self.assertEqual(article.tags.count(), 2)
        self.assertIn(self.tag1, article.tags.all())
        self.assertIn(self.tag2, article.tags.all())

        # Добавление еще одного тега
        article.tags.add(self.tag3)
        self.assertEqual(article.tags.count(), 3)

        # Удаление одного тега
        article.tags.remove(self.tag1)
        self.assertEqual(article.tags.count(), 2)
        self.assertNotIn(self.tag1, article.tags.all())
        self.assertIn(self.tag2, article.tags.all())
        self.assertIn(self.tag3, article.tags.all())

        # Проверка работы ManyToMany связей
        tag_names = [tag.tag_name for tag in article.tags.all()]
        self.assertIn('Новости', tag_names)
        self.assertIn('Спорт', tag_names)

    def test_M256_author_set_null_on_delete_positive(self):
        """
        Тест M256: поведение при удалении автора (SET_NULL)
        Тип теста: позитивный
        """
        # Создание статьи с назначенным автором
        article = NewsArticle.objects.create(
            news_title='Новость с автором',
            news_text='Содержание новости',
            author=self.author
        )

        article_id = article.id
        author_id = self.author.id

        # Проверка, что автор назначен
        self.assertEqual(article.author, self.author)

        # Удаление пользователя-автора
        self.author.delete()

        # Проверка, что author = None после удаления
        article.refresh_from_db()
        self.assertIsNone(article.author)

        # Проверка, что статья остается в базе данных
        self.assertTrue(NewsArticle.objects.filter(id=article_id).exists())
        saved_article = NewsArticle.objects.get(id=article_id)
        self.assertEqual(saved_article.news_title, 'Новость с автором')

        # Проверка, что автор действительно удален
        self.assertFalse(CustomUser.objects.filter(id=author_id).exists())

    def test_M257_model_methods_correctness_positive(self):
        """
        Тест M257: методы модели и их корректность
        Тип теста: позитивный
        """
        # Создание статьи с прошлой датой
        past_date = timezone.now() - timedelta(days=2)
        article_past = NewsArticle.objects.create(
            news_title='Прошлая статья',
            news_text='**Жирный текст** и *курсивный текст*',
            pub_date=past_date.date(),
            author=self.author
        )

        # Создание статьи с будущей датой
        future_date = timezone.now() + timedelta(days=2)
        article_future = NewsArticle.objects.create(
            news_title='Будущая статья',
            news_text='Обычный текст',
            pub_date=future_date.date(),
            author=self.author
        )

        # Создание недавней статьи
        recent_date = timezone.now() - timedelta(days=1)
        article_recent = NewsArticle.objects.create(
            news_title='Недавняя статья',
            news_text='Текст недавней статьи',
            pub_date=recent_date.date(),
            author=self.author
        )

        # Проверка get_absolute_url()
        expected_url = reverse('NewsFeed:detail', args=[article_past.id])
        self.assertEqual(article_past.get_absolute_url(), expected_url)

        # Проверка formatted_markdown()
        formatted = article_past.formatted_markdown()
        self.assertIn('<strong>Жирный текст</strong>', formatted)
        self.assertIn('<em>курсивный текст</em>', formatted)

        # Проверка was_published_recently()
        self.assertTrue(article_recent.was_published_recently())  # Недавняя статья
        self.assertFalse(article_future.was_published_recently())  # Будущая статья

        # Проверка __str__()
        self.assertEqual(str(article_past), 'Прошлая статья')
        self.assertEqual(str(article_future), 'Будущая статья')

        # Проверка ordering (по умолчанию -pub_date)
        articles = list(NewsArticle.objects.all())
        self.assertEqual(articles[0], article_future)  # Самая поздняя дата
        self.assertEqual(articles[-1], article_past)  # Самая ранняя дата


class TagModelTestCase(TestCase):
    def test_M258_create_tag_basic_data_positive(self):
        """
        Тест M258: создание тега с базовыми данными
        Тип теста: позитивный
        """
        # Создание тега с названием
        tag = Tag.objects.create(tag_name='Технологии')

        # Проверка успешного создания тега
        self.assertIsNotNone(tag.id)
        self.assertEqual(tag.tag_name, 'Технологии')

        # Проверка строкового представления
        self.assertEqual(str(tag), 'Технологии')

        # Проверка корректного сохранения в базе данных
        saved_tag = Tag.objects.get(id=tag.id)
        self.assertEqual(saved_tag.tag_name, 'Технологии')

        # Убедиться в корректности данных
        self.assertEqual(len(saved_tag.tag_name), 10)
        self.assertIsInstance(saved_tag.tag_name, str)

    def test_M259_tag_name_max_length_validation_negative(self):
        """
        Тест M259: валидация максимальной длины tag_name
        Тип теста: негативный
        """
        # Создание тега с превышением лимита (> 20 символов)
        long_tag_name = 'a' * 21  # 21 символ
        tag = Tag(tag_name=long_tag_name)

        # Проверка ValidationError при превышении лимита
        with self.assertRaises(ValidationError) as context:
            tag.full_clean()

        # Проверка возникновения ошибки валидации
        self.assertIn('tag_name', context.exception.message_dict)

        # Дополнительная проверка с очень длинным названием
        very_long_tag_name = 'Очень длинное название тега которое превышает лимит'
        tag_long = Tag(tag_name=very_long_tag_name)

        with self.assertRaises(ValidationError) as context_long:
            tag_long.full_clean()

        self.assertIn('tag_name', context_long.exception.message_dict)

    def test_M260_tag_boundary_length_values_positive(self):
        """
        Тест M260: создание тегов с граничными значениями длины
        Тип теста: позитивный
        """
        # Создание тега с минимальной длиной (1 символ)
        tag_min = Tag.objects.create(tag_name='A')

        # Проверка успешного сохранения минимального тега
        self.assertIsNotNone(tag_min.id)
        self.assertEqual(tag_min.tag_name, 'A')
        self.assertEqual(len(tag_min.tag_name), 1)
        self.assertEqual(str(tag_min), 'A')

        # Создание тега с максимальной длиной (20 символов)
        max_tag_name = 'a' * 20  # Ровно 20 символов
        tag_max = Tag.objects.create(tag_name=max_tag_name)

        # Проверка успешного сохранения максимального тега
        self.assertIsNotNone(tag_max.id)
        self.assertEqual(tag_max.tag_name, max_tag_name)
        self.assertEqual(len(tag_max.tag_name), 20)
        self.assertEqual(str(tag_max), max_tag_name)

        # Убедиться в корректности данных для обоих тегов
        saved_tag_min = Tag.objects.get(id=tag_min.id)
        saved_tag_max = Tag.objects.get(id=tag_max.id)

        self.assertEqual(saved_tag_min.tag_name, 'A')
        self.assertEqual(saved_tag_max.tag_name, max_tag_name)

        # Проверка валидации граничных значений
        tag_min.full_clean()  # Не должно вызывать ошибку
        tag_max.full_clean()  # Не должно вызывать ошибку


class CommentModelTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        # Создание пользователей
        Group.objects.create(name='Авторизованный пользователь')
        self.user1 = CustomUser.objects.create_user(
            username='commenter1',
            email='commenter1@example.com',
            password='testpass123'
        )

        self.user2 = CustomUser.objects.create_user(
            username='commenter2',
            email='commenter2@example.com',
            password='testpass123'
        )

        self.author = CustomUser.objects.create_user(
            username='newsauthor',
            email='author@example.com',
            password='testpass123'
        )

        # Создание тега и статьи
        self.tag = Tag.objects.create(tag_name='Тестовый')

        self.article = NewsArticle.objects.create(
            news_title='Тестовая статья',
            news_text='Содержание тестовой статьи',
            news_main_text_culling=100,
            pub_date=timezone.now().date(),
            author=self.author
        )
        self.article.tags.add(self.tag)

    def test_M261_create_comment_basic_data_positive(self):
        """
        Тест M261: создание комментария с базовыми данными
        Тип теста: позитивный
        """
        # Создание комментария
        comment = Comment.objects.create(
            article=self.article,
            user_id=self.user1,
            comment_text='Отличная статья!',
            pub_datetime=timezone.now()
        )

        # Проверка успешного создания комментария
        self.assertIsNotNone(comment.id)
        self.assertEqual(comment.article, self.article)
        self.assertEqual(comment.user_id, self.user1)
        self.assertEqual(comment.comment_text, 'Отличная статья!')
        self.assertIsNotNone(comment.pub_datetime)

        # Проверка строкового представления
        expected_str = f"{self.user1.username}: Отличная статья! at {comment.pub_datetime.strftime('%Y-%m-%d %H:%M:%S')}"
        self.assertEqual(str(comment), expected_str)

        # Проверка корректного сохранения всех полей
        saved_comment = Comment.objects.get(id=comment.id)
        self.assertEqual(saved_comment.article, self.article)
        self.assertEqual(saved_comment.user_id, self.user1)
        self.assertEqual(saved_comment.comment_text, 'Отличная статья!')

    def test_M262_comment_text_max_length_validation_negative(self):
        """
        Тест M262: валидация максимальной длины comment_text
        Тип теста: негативный
        """
        # Создание комментария с превышением лимита (> 600 символов)
        long_comment_text = 'a' * 601  # 601 символ
        comment = Comment(
            article=self.article,
            user_id=self.user1,
            comment_text=long_comment_text,
            pub_datetime=timezone.now()
        )

        # Проверка ValidationError при превышении лимита
        with self.assertRaises(ValidationError) as context:
            comment.full_clean()

        # Проверка возникновения ошибки валидации
        self.assertIn('comment_text', context.exception.message_dict)

        # Дополнительная проверка с очень длинным комментарием
        very_long_comment = 'Очень длинный комментарий ' * 30  # > 600 символов
        comment_long = Comment(
            article=self.article,
            user_id=self.user1,
            comment_text=very_long_comment,
            pub_datetime=timezone.now()
        )

        with self.assertRaises(ValidationError) as context_long:
            comment_long.full_clean()

        self.assertIn('comment_text', context_long.exception.message_dict)

    def test_M263_cascade_delete_article_positive(self):
        """
        Тест M263: каскадное удаление при удалении статьи
        Тип теста: позитивный
        """
        # Создание комментария, связанного со статьей
        comment = Comment.objects.create(
            article=self.article,
            user_id=self.user1,
            comment_text='Комментарий для удаления',
            pub_datetime=timezone.now()
        )

        comment_id = comment.id
        article_id = self.article.id

        # Проверка существования комментария
        self.assertTrue(Comment.objects.filter(id=comment_id).exists())

        # Удаление статьи
        self.article.delete()

        # Проверка автоматического удаления комментария (CASCADE)
        self.assertFalse(Comment.objects.filter(id=comment_id).exists())

        # Проверка, что статья действительно удалена
        self.assertFalse(NewsArticle.objects.filter(id=article_id).exists())

        # Проверка, что пользователь остался
        self.assertTrue(CustomUser.objects.filter(id=self.user1.id).exists())

    def test_M264_set_null_delete_user_positive(self):
        """
        Тест M264: SET_NULL при удалении пользователя
        Тип теста: позитивный
        """
        # Создание комментария, связанного с пользователем
        comment = Comment.objects.create(
            article=self.article,
            user_id=self.user2,
            comment_text='Комментарий от пользователя',
            pub_datetime=timezone.now()
        )

        comment_id = comment.id
        user_id = self.user2.id

        # Проверка существования комментария с пользователем
        self.assertEqual(comment.user_id, self.user2)

        # Удаление пользователя
        self.user2.delete()

        # Проверка, что user_id = None после удаления (SET_NULL)
        comment.refresh_from_db()
        self.assertIsNone(comment.user_id)

        # Проверка, что комментарий остается в базе данных
        self.assertTrue(Comment.objects.filter(id=comment_id).exists())
        saved_comment = Comment.objects.get(id=comment_id)
        self.assertEqual(saved_comment.comment_text, 'Комментарий от пользователя')
        self.assertEqual(saved_comment.article, self.article)

        # Проверка, что пользователь действительно удален
        self.assertFalse(CustomUser.objects.filter(id=user_id).exists())

    def test_M265_model_methods_and_ordering_positive(self):
        """
        Тест M265: методы модели и сортировка
        Тип теста: позитивный
        """
        # Создание комментариев с разными датами
        comment1 = Comment.objects.create(
            article=self.article,
            user_id=self.user1,
            comment_text='Первый комментарий',
            pub_datetime=timezone.now() - timedelta(hours=2)
        )

        comment2 = Comment.objects.create(
            article=self.article,
            user_id=self.user1,
            comment_text='Второй комментарий',
            pub_datetime=timezone.now() - timedelta(hours=1)
        )

        # Создание комментария с длинным текстом
        long_text = 'Это очень длинный комментарий который должен быть обрезан в строковом представлении'
        comment3 = Comment.objects.create(
            article=self.article,
            user_id=self.user1,
            comment_text=long_text,
            pub_datetime=timezone.now()
        )

        # Проверка get_absolute_url()
        expected_url = reverse('NewsFeed:detail', args=[self.article.id])
        self.assertEqual(comment1.get_absolute_url(), expected_url)
        self.assertEqual(comment2.get_absolute_url(), expected_url)
        self.assertEqual(comment3.get_absolute_url(), expected_url)

        # Проверка сортировки по pub_datetime (ordering = ["pub_datetime"])
        comments = list(Comment.objects.all())
        self.assertEqual(comments[0], comment1)  # Самый ранний
        self.assertEqual(comments[1], comment2)  # Средний
        self.assertEqual(comments[2], comment3)  # Самый поздний

        # Проверка __str__ обрезает текст до 20 символов
        comment3_str = str(comment3)
        # Проверяем, что текст обрезан до 20 символов
        expected_text_part = long_text[:20]
        self.assertIn(expected_text_part, comment3_str)
        self.assertIn(self.user1.username, comment3_str)
        self.assertIn('at', comment3_str)
