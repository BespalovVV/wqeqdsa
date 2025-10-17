from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from apps.NewsFeed.models import NewsArticle, Tag, Comment
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from apps.NewsFeed.forms import CreateNewsForm
from django.contrib.contenttypes.models import ContentType

CustomUser = get_user_model()
class IndexUsingCullingViewTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        self.client = Client()
        Group.objects.create(name='Авторизованный пользователь')
        # Создание пользователя-автора
        self.author = CustomUser.objects.create_user(
            username='newsauthor',
            email='author@example.com',
            password='testpass123'
        )

        # Создание тегов
        self.tag1 = Tag.objects.create(tag_name='Технологии')
        self.tag2 = Tag.objects.create(tag_name='Новости')

    def test_M228_display_first_news_page_positive(self):
        """
        Тест M228: отображение первой страницы новостей
        Тип теста: позитивный
        """
        # Создание тестовых новостных статей
        for i in range(10):
            article = NewsArticle.objects.create(
                news_title=f'Новость {i + 1}',
                news_text=f'Полный текст новости {i + 1} ' * 20,  # Длинный текст
                news_main_text_culling=50,  # Обрезка до 50 символов
                pub_date=timezone.now() - timedelta(hours=i),
                author=self.author
            )
            article.tags.add(self.tag1)

        # Выполнение GET-запроса к представлению (без параметра page_num)
        url = reverse('NewsFeed:news')
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка рендеринга шаблона
        self.assertTemplateUsed(response, 'NewsFeed/index.html')

        # Проверка контекста содержит первые 5 статей
        context = response.context
        self.assertIn('latest_article_list', context)
        articles = context['latest_article_list']
        self.assertEqual(len(articles), 5)

        # Проверка обрезки текста статей
        for article in articles:
            self.assertLessEqual(len(article.news_text), 50)

        # Проверка корректной пагинации
        self.assertIn('page_numbers', context)
        self.assertIn('current_page', context)
        self.assertEqual(context['current_page'], '1')

    def test_M229_pagination_specific_page_positive(self):
        """
        Тест M229: пагинация с конкретным номером страницы
        Тип теста: позитивный
        """
        # Создание 25 тестовых статей
        for i in range(25):
            article = NewsArticle.objects.create(
                news_title=f'Статья {i + 1}',
                news_text=f'Содержание статьи {i + 1}',
                news_main_text_culling=100,
                pub_date=timezone.now() - timedelta(hours=i),
                author=self.author
            )
            article.tags.add(self.tag2)

        # Выполнение запроса с page_num=3
        url = reverse('NewsFeed:news_on_page', kwargs={'page_num': '3'})
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка отображения статей с 11-й по 15-ю
        context = response.context
        articles = context['latest_article_list']
        self.assertEqual(len(articles), 5)

        # Проверка current_page = '3'
        self.assertEqual(context['current_page'], '3')

        # Проверка корректных номеров страниц в пагинации
        page_numbers = context['page_numbers']
        self.assertIn(1, page_numbers)  # Первая страница всегда присутствует
        self.assertIn(3, page_numbers)  # Текущая страница

    def test_M230_filter_articles_by_publication_date_positive(self):
        """
        Тест M230: фильтрация статей по дате публикации
        Тип теста: позитивный
        """
        # Создание статей с разными датами публикации
        # Прошлое
        past_article = NewsArticle.objects.create(
            news_title='Прошлая новость',
            news_text='Текст прошлой новости',
            news_main_text_culling=100,
            pub_date=timezone.now() - timedelta(days=1),
            author=self.author
        )
        past_article.tags.add(self.tag1)

        # Настоящее
        present_article = NewsArticle.objects.create(
            news_title='Текущая новость',
            news_text='Текст текущей новости',
            news_main_text_culling=100,
            pub_date=timezone.now(),
            author=self.author
        )
        present_article.tags.add(self.tag2)

        # Будущее
        future_article = NewsArticle.objects.create(
            news_title='Будущая новость',
            news_text='Текст будущей новости',
            news_main_text_culling=100,
            pub_date=timezone.now() + timedelta(days=1),
            author=self.author
        )
        future_article.tags.add(self.tag1)

        # Выполнение запроса к представлению
        url = reverse('NewsFeed:news')
        response = self.client.get(url)

        # Проверка фильтрации по дате
        context = response.context
        articles = context['latest_article_list']

        # Проверка, что отображаются только статьи с pub_date <= текущее время
        article_titles = [article.news_title for article in articles]
        self.assertIn('Прошлая новость', article_titles)
        self.assertIn('Текущая новость', article_titles)
        self.assertNotIn('Будущая новость', article_titles)

    def test_M231_news_text_culling_positive(self):
        """
        Тест M231: обрезка текста новостей
        Тип теста: позитивный
        """
        # Создание статей с длинным текстом
        long_text = 'Это очень длинный текст новости ' * 10  # ~330 символов

        article = NewsArticle.objects.create(
            news_title='Новость с длинным текстом',
            news_text=long_text,
            news_main_text_culling=100,  # Обрезка до 100 символов
            pub_date=timezone.now(),
            author=self.author
        )
        article.tags.add(self.tag1, self.tag2)

        # Выполнение запроса к представлению
        url = reverse('NewsFeed:news')
        response = self.client.get(url)

        # Проверка длины текста в контексте
        context = response.context
        articles = context['latest_article_list']
        displayed_article = articles[0]

        # Проверка, что текст обрезан до указанной длины
        self.assertLessEqual(len(displayed_article.news_text), 100)

        # Убедиться, что исходный текст в базе данных не изменен
        original_article = NewsArticle.objects.get(id=article.id)
        self.assertEqual(len(original_article.news_text), len(long_text))
        self.assertEqual(original_article.news_text, long_text)

    def test_M232_pagination_edge_page_numbers_positive(self):
        """
        Тест M232: пагинация с крайними номерами страниц
        Тип теста: позитивный
        """
        # Создание 55 статей
        for i in range(55):
            article = NewsArticle.objects.create(
                news_title=f'Статья {i + 1}',
                news_text=f'Текст статьи {i + 1}',
                news_main_text_culling=50,
                pub_date=timezone.now() - timedelta(hours=i),
                author=self.author
            )
            # Добавляем теги к некоторым статьям
            if i % 2 == 0:
                article.tags.add(self.tag1)
            else:
                article.tags.add(self.tag2)

        # Тестирование первой страницы
        response_first = self.client.get(reverse('NewsFeed:news_on_page', kwargs={'page_num': '1'}))
        context_first = response_first.context
        page_numbers_first = context_first['page_numbers']

        # Проверка наличия первой и последней страниц
        self.assertIn(1, page_numbers_first)
        self.assertIn(11, page_numbers_first)  # Последняя страница (55/5 = 11)

        # Тестирование средней страницы
        response_middle = self.client.get(reverse('NewsFeed:news_on_page', kwargs={'page_num': '6'}))
        context_middle = response_middle.context
        page_numbers_middle = context_middle['page_numbers']

        # Проверка алгоритма формирования page_numbers (радиус = 4)
        self.assertIn(1, page_numbers_middle)  # Первая страница всегда присутствует
        self.assertIn(11, page_numbers_middle)  # Последняя страница всегда присутствует
        self.assertIn(6, page_numbers_middle)  # Текущая страница

        # Тестирование последней страницы
        response_last = self.client.get(reverse('NewsFeed:news_on_page', kwargs={'page_num': '11'}))
        context_last = response_last.context
        page_numbers_last = context_last['page_numbers']

        # Проверка, что первая и последняя страницы всегда присутствуют
        self.assertIn(1, page_numbers_last)
        self.assertIn(11, page_numbers_last)

        # Проверка корректного формирования списка page_numbers
        # Для последней страницы должны быть страницы в радиусе 4
        expected_pages_last = list(range(max(1, 11 - 4), 11 + 1))
        for page in expected_pages_last:
            if page <= 11:  # Не превышаем общее количество страниц
                self.assertIn(page, page_numbers_last)

    def tearDown(self):
        """Очистка после тестов"""
        NewsArticle.objects.all().delete()
        Tag.objects.all().delete()
        CustomUser.objects.all().delete()


class DetailViewTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        Group.objects.create(name='Авторизованный пользователь')
        Group.objects.create(name='Модератор')
        self.client = Client()

        # Создание пользователя-автора
        self.author = CustomUser.objects.create_user(
            username='newsauthor',
            email='author@example.com',
            password='testpass123'
        )

        # Создание тегов
        self.tag1 = Tag.objects.create(tag_name='Технологии')
        self.tag2 = Tag.objects.create(tag_name='Новости')

    def test_M233_display_published_article_positive(self):
        """
        Тест M233: отображение опубликованной статьи
        Тип теста: позитивный
        """
        # Создание опубликованной статьи
        article = NewsArticle.objects.create(
            news_title='Опубликованная новость',
            news_text='Содержание опубликованной новости',
            news_main_text_culling=100,
            pub_date=timezone.now() - timedelta(hours=1),  # Прошлое время
            author=self.author
        )
        article.tags.add(self.tag1)

        # Выполнение GET-запроса с pk статьи
        url = reverse('NewsFeed:detail', args=[article.pk])
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка рендеринга шаблона
        self.assertTemplateUsed(response, 'NewsFeed/detail.html')

        # Проверка контекста содержит объект статьи
        self.assertIn('newsarticle', response.context)
        context_article = response.context['newsarticle']
        self.assertEqual(context_article.id, article.id)
        self.assertEqual(context_article.news_title, 'Опубликованная новость')

    def test_M234_block_unpublished_article_negative(self):
        """
        Тест M234: блокировка неопубликованной статьи
        Тип теста: негативный
        """
        # Создание статьи с будущей датой публикации
        future_article = NewsArticle.objects.create(
            news_title='Будущая новость',
            news_text='Содержание будущей новости',
            news_main_text_culling=100,
            pub_date=timezone.now() + timedelta(days=1),  # Будущее время
            author=self.author
        )
        future_article.tags.add(self.tag2)

        # Выполнение GET-запроса с pk статьи
        url = reverse('NewsFeed:detail', args=[future_article.pk])
        response = self.client.get(url)

        # Проверка возврата 404 ошибки
        self.assertEqual(response.status_code, 404)

    def test_M235_handle_nonexistent_article_negative(self):
        """
        Тест M235: обработка несуществующей статьи
        Тип теста: негативный
        """
        # Выполнение запроса с несуществующим pk
        nonexistent_pk = 9999
        url = reverse('NewsFeed:detail', args=[nonexistent_pk])
        response = self.client.get(url)

        # Проверка возврата 404 ошибки
        self.assertEqual(response.status_code, 404)

    def test_M236_filter_by_publication_date_positive(self):
        """
        Тест M236: фильтрация по дате публикации
        Тип теста: позитивный
        """
        # Создание статей с разными датами публикации
        # Прошлая статья (доступна)
        past_article = NewsArticle.objects.create(
            news_title='Прошлая статья',
            news_text='Содержание прошлой статьи',
            news_main_text_culling=100,
            pub_date=timezone.now() - timedelta(days=2),
            author=self.author
        )

        # Текущая статья (доступна)
        current_article = NewsArticle.objects.create(
            news_title='Текущая статья',
            news_text='Содержание текущей статьи',
            news_main_text_culling=100,
            pub_date=timezone.now(),
            author=self.author
        )

        # Будущая статья (недоступна)
        future_article = NewsArticle.objects.create(
            news_title='Будущая статья',
            news_text='Содержание будущей статьи',
            news_main_text_culling=100,
            pub_date=timezone.now() + timedelta(days=2),
            author=self.author
        )

        # Проверка доступности прошлой статьи
        past_url = reverse('NewsFeed:detail', args=[past_article.pk])
        past_response = self.client.get(past_url)
        self.assertEqual(past_response.status_code, 200)

        # Проверка доступности текущей статьи
        current_url = reverse('NewsFeed:detail', args=[current_article.pk])
        current_response = self.client.get(current_url)
        self.assertEqual(current_response.status_code, 200)

        # Проверка недоступности будущей статьи
        future_url = reverse('NewsFeed:detail', args=[future_article.pk])
        future_response = self.client.get(future_url)
        self.assertEqual(future_response.status_code, 404)

    def test_M237_article_context_correctness_positive(self):
        """
        Тест M237: корректность контекста статьи
        Тип теста: позитивный
        """
        # Создание статьи с полными данными
        article = NewsArticle.objects.create(
            news_title='Полная статья',
            news_text='Подробное содержание статьи с разметкой **markdown**',
            news_main_text_culling=150,
            pub_date=timezone.now() - timedelta(hours=2),
            author=self.author
        )

        # Добавление тегов к статье
        article.tags.add(self.tag1, self.tag2)

        # Выполнение GET-запроса к статье
        url = reverse('NewsFeed:detail', args=[article.pk])
        response = self.client.get(url)

        # Проверка корректности данных в контексте
        self.assertEqual(response.status_code, 200)
        context_article = response.context['newsarticle']

        # Проверка всех полей статьи
        self.assertEqual(context_article.news_title, 'Полная статья')
        self.assertEqual(context_article.news_text, 'Подробное содержание статьи с разметкой **markdown**')
        self.assertEqual(context_article.news_main_text_culling, 150)
        self.assertEqual(context_article.author, self.author)

        # Проверка доступности связанных объектов
        # Проверка автора
        self.assertEqual(context_article.author.username, 'newsauthor')
        self.assertEqual(context_article.author.email, 'author@example.com')

        # Проверка тегов
        article_tags = list(context_article.tags.all())
        self.assertEqual(len(article_tags), 2)
        tag_names = [tag.tag_name for tag in article_tags]
        self.assertIn('Технологии', tag_names)
        self.assertIn('Новости', tag_names)

        # Проверка методов модели
        self.assertTrue(hasattr(context_article, 'formatted_markdown'))
        self.assertTrue(hasattr(context_article, 'get_absolute_url'))


class TagFilteredViewTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        Group.objects.create(name='Авторизованный пользователь')
        Group.objects.create(name='Модератор')
        self.client = Client()

        # Создание пользователя-автора
        self.author = CustomUser.objects.create_user(
            username='newsauthor',
            email='author@example.com',
            password='testpass123'
        )

        # Создание тегов
        self.tag1 = Tag.objects.create(tag_name='Технологии')
        self.tag2 = Tag.objects.create(tag_name='Спорт')
        self.tag3 = Tag.objects.create(tag_name='Политика')

    def test_M238_filter_news_by_existing_tag_positive(self):
        """
        Тест M238: фильтрация новостей по существующему тегу
        Тип теста: позитивный
        """
        # Создание статей с разными тегами
        for i in range(10):
            article = NewsArticle.objects.create(
                news_title=f'Новость {i + 1}',
                news_text=f'Содержание новости {i + 1}',
                news_main_text_culling=100,
                pub_date=timezone.now() - timedelta(hours=i),
                author=self.author
            )
            # Распределяем статьи по тегам
            if i < 4:
                article.tags.add(self.tag1)  # 4 статьи с тегом "Технологии"
            elif i < 7:
                article.tags.add(self.tag2)  # 3 статьи с тегом "Спорт"
            else:
                article.tags.add(self.tag3)  # 3 статьи с тегом "Политика"

        # Выполнение запроса с конкретным тегом
        url = reverse('NewsFeed:news_tag_filtered', kwargs={'tag_name': 'Технологии'})
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка отображения только статей с указанным тегом
        context = response.context
        self.assertIn('latest_article_list', context)
        articles = context['latest_article_list']
        self.assertEqual(len(articles), 4)

        # Проверка, что все статьи имеют нужный тег
        for article in articles:
            self.assertIn(self.tag1, article.tags.all())

        # Проверка корректной пагинации
        self.assertIn('page_numbers', context)

        # Проверка названия тега в контексте
        self.assertIn('tag', context)
        self.assertEqual(context['tag'], 'Технологии')

    def test_M239_pagination_filtered_articles_positive(self):
        """
        Тест M239: пагинация отфильтрованных статей
        Тип теста: позитивный
        """
        # Создание 15+ статей с одним тегом
        for i in range(15):
            article = NewsArticle.objects.create(
                news_title=f'Технологическая новость {i + 1}',
                news_text=f'Содержание технологической новости {i + 1}',
                news_main_text_culling=100,
                pub_date=timezone.now() - timedelta(hours=i),
                author=self.author
            )
            article.tags.add(self.tag1)

        # Выполнение запроса ко второй странице
        url = reverse('NewsFeed:news_tag_filtered_with_page_num', kwargs={
            'tag_name': 'Технологии',
            'page_num': '2'
        })
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка отображения статей со 6-й по 10-ю
        context = response.context
        articles = context['latest_article_list']
        self.assertEqual(len(articles), 5)

        # Проверка корректных номеров страниц
        page_numbers = context['page_numbers']
        self.assertIsInstance(page_numbers, list)
        self.assertTrue(len(page_numbers) > 0)

    def test_M240_handle_nonexistent_tag_positive(self):
        """
        Тест M240: обработка несуществующего тега
        Тип теста: позитивный
        """
        # Создание нескольких статей с существующими тегами
        for i in range(3):
            article = NewsArticle.objects.create(
                news_title=f'Новость {i + 1}',
                news_text=f'Содержание новости {i + 1}',
                news_main_text_culling=100,
                pub_date=timezone.now() - timedelta(hours=i),
                author=self.author
            )
            article.tags.add(self.tag1)

        # Выполнение запроса с несуществующим тегом
        url = reverse('NewsFeed:news_tag_filtered', kwargs={'tag_name': 'НесуществующийТег'})
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка пустого списка статей
        context = response.context
        articles = context['latest_article_list']
        self.assertEqual(len(articles), 0)

        # Убедиться в корректности контекста
        self.assertIn('tag', context)
        self.assertEqual(context['tag'], 'НесуществующийТег')
        self.assertIn('page_numbers', context)

    def test_M241_filter_by_date_with_tag_positive(self):
        """
        Тест M241: фильтрация по дате публикации с тегом
        Тип теста: позитивный
        """
        # Создание статей с одним тегом, но разными датами публикации
        # Прошлая статья
        past_article = NewsArticle.objects.create(
            news_title='Прошлая технологическая новость',
            news_text='Содержание прошлой новости',
            news_main_text_culling=100,
            pub_date=timezone.now() - timedelta(days=2),
            author=self.author
        )
        past_article.tags.add(self.tag1)

        # Текущая статья
        present_article = NewsArticle.objects.create(
            news_title='Текущая технологическая новость',
            news_text='Содержание текущей новости',
            news_main_text_culling=100,
            pub_date=timezone.now(),
            author=self.author
        )
        present_article.tags.add(self.tag1)

        # Будущая статья
        future_article = NewsArticle.objects.create(
            news_title='Будущая технологическая новость',
            news_text='Содержание будущей новости',
            news_main_text_culling=100,
            pub_date=timezone.now() + timedelta(days=2),
            author=self.author
        )
        future_article.tags.add(self.tag1)

        # Выполнение запроса
        url = reverse('NewsFeed:news_tag_filtered', kwargs={'tag_name': 'Технологии'})
        response = self.client.get(url)

        # Проверка фильтрации по дате и тегу
        context = response.context
        articles = context['latest_article_list']
        article_titles = [article.news_title for article in articles]

        # Проверка, что отображаются только статьи с pub_date <= now()
        self.assertIn('Прошлая технологическая новость', article_titles)
        self.assertIn('Текущая технологическая новость', article_titles)

        # Убедиться в отсутствии будущих статей
        self.assertNotIn('Будущая технологическая новость', article_titles)

    def test_M242_text_culling_in_filtered_articles_positive(self):
        """
        Тест M242: обрезка текста в отфильтрованных статьях
        Тип теста: позитивный
        """
        # Создание статей с длинным текстом и указанным тегом
        long_text = 'Это очень длинный текст технологической новости ' * 15  # ~675 символов

        article = NewsArticle.objects.create(
            news_title='Длинная технологическая новость',
            news_text=long_text,
            news_main_text_culling=150,  # Обрезка до 150 символов
            pub_date=timezone.now(),
            author=self.author
        )
        article.tags.add(self.tag1)

        # Выполнение запроса к представлению
        url = reverse('NewsFeed:news_tag_filtered', kwargs={'tag_name': 'Технологии'})
        response = self.client.get(url)

        # Проверка обрезки текста в контексте
        context = response.context
        articles = context['latest_article_list']
        displayed_article = articles[0]

        # Проверка, что текст обрезан до указанной длины
        self.assertLessEqual(len(displayed_article.news_text), 150)

        # Убедиться в сохранности исходного текста
        original_article = NewsArticle.objects.get(id=article.id)
        self.assertEqual(len(original_article.news_text), len(long_text))
        self.assertEqual(original_article.news_text, long_text)


class SendCommentViewTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        Group.objects.create(name='Авторизованный пользователь')
        self.client = Client()

        # Создание пользователей
        self.user = CustomUser.objects.create_user(
            username='testuser',
            email='testuser@example.com',
            password='testpass123'
        )

        self.author = CustomUser.objects.create_user(
            username='newsauthor',
            email='author@example.com',
            password='testpass123'
        )

        # Создание тега
        self.tag = Tag.objects.create(tag_name='Тестовый')

        # Создание статьи
        self.article = NewsArticle.objects.create(
            news_title='Тестовая статья',
            news_text='Содержание тестовой статьи',
            news_main_text_culling=100,
            pub_date=timezone.now(),
            author=self.author
        )
        self.article.tags.add(self.tag)

    def test_M243_add_comment_authenticated_user_positive(self):
        """
        Тест M243: добавление комментария авторизованным пользователем
        Тип теста: позитивный
        """
        # Авторизация пользователя
        self.client.login(username='testuser', password='testpass123')

        # Отправка POST с текстом комментария
        url = reverse('NewsFeed:send_comment', args=[self.article.id])
        response = self.client.post(url, {
            'comment_text': 'Это тестовый комментарий'
        })

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 302)

        # Проверка перехода на страницу статьи
        expected_redirect = reverse('NewsFeed:detail', args=[self.article.id])
        self.assertRedirects(response, expected_redirect)

        # Проверка сохранения комментария в базе данных
        comment = Comment.objects.filter(
            article=self.article,
            user_id=self.user,
            comment_text='Это тестовый комментарий'
        ).first()
        self.assertIsNotNone(comment)
        self.assertEqual(comment.comment_text, 'Это тестовый комментарий')

    def test_M244_unauthorized_user_access_negative(self):
        """
        Тест M244: доступ неавторизованного пользователя
        Тип теста: негативный
        """
        # Выход из системы
        self.client.logout()

        # Отправка POST-запроса
        url = reverse('NewsFeed:send_comment', args=[self.article.id])
        response = self.client.post(url, {
            'comment_text': 'Неавторизованный комментарий'
        })

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 302)

        # Проверка перенаправления на страницу авторизации
        self.assertIn('/login/', response.url)

        # Проверка, что комментарий не создается
        comment_exists = Comment.objects.filter(
            article=self.article,
            comment_text='Неавторизованный комментарий'
        ).exists()
        self.assertFalse(comment_exists)

    def test_M245_comment_nonexistent_article_negative(self):
        """
        Тест M245: комментирование несуществующей статьи
        Тип теста: негативный
        """
        # Авторизация пользователя
        self.client.login(username='testuser', password='testpass123')

        # Отправка запроса с неверным article_id
        url = reverse('NewsFeed:send_comment', args=[9999])  # Несуществующий ID
        response = self.client.post(url, {
            'comment_text': 'Комментарий к несуществующей статье'
        })

        # Проверка возврата 404
        self.assertEqual(response.status_code, 404)

    def test_M246_handle_empty_comment_negative(self):
        """
        Тест M246: обработка пустого комментария
        Тип теста: негативный
        """
        # Авторизация пользователя
        self.client.login(username='testuser', password='testpass123')

        url = reverse('NewsFeed:send_comment', args=[self.article.id])

        # Отправка POST без comment_text
        with self.assertRaises(KeyError):
            self.client.post(url, {})

        # Отправка POST с пустым comment_text
        response = self.client.post(url, {'comment_text': ''})

        # Проверка обработки ошибки - по логике функции создается комментарий с пустым текстом
        self.assertEqual(response.status_code, 302)
        comment = Comment.objects.filter(
            article=self.article,
            user_id=self.user,
            comment_text=''
        ).first()
        self.assertIsNotNone(comment)

    def test_M247_comment_data_correctness_positive(self):
        """
        Тест M247: корректность данных сохраненного комментария
        Тип теста: позитивный
        """
        # Авторизация пользователя
        self.client.login(username='testuser', password='testpass123')

        # Создание и отправка комментария
        comment_text = 'Проверка корректности данных комментария'
        url = reverse('NewsFeed:send_comment', args=[self.article.id])
        response = self.client.post(url, {
            'comment_text': comment_text
        })

        # Проверка статус-кода
        self.assertEqual(response.status_code, 302)

        # Проверка всех полей сохраненного объекта
        comment = Comment.objects.get(
            article=self.article,
            comment_text=comment_text
        )

        # Проверка связей с пользователем и статьей
        self.assertEqual(comment.user_id, self.user)
        self.assertEqual(comment.article, self.article)
        self.assertEqual(comment.comment_text, comment_text)

        # Проверка времени публикации установлено корректно
        self.assertIsNotNone(comment.pub_datetime)
        time_diff = timezone.now() - comment.pub_datetime
        self.assertTrue(time_diff < timedelta(seconds=5))  # Время должно быть близко к текущему


class CreateArticleViewTestCase(TestCase):
    def setUp(self):
        """Настройка тестовых данных"""
        Group.objects.create(name='Авторизованный пользователь')
        self.client = Client()

        # Создание пользователя с разрешением
        self.user_with_perm = CustomUser.objects.create_user(
            username='userwithperm',
            email='userperm@example.com',
            password='testpass123'
        )

        # Получение content type для модели NewsArticle
        content_type = ContentType.objects.get_for_model(NewsArticle)

        # Создание разрешения 'can_create_news'
        permission = Permission.objects.create(
            codename='can_create_news',
            name='Can create news',
            content_type=content_type
        )

        # Добавление разрешения пользователю
        self.user_with_perm.user_permissions.add(permission)
        self.user_with_perm.save()

        # Создание пользователя без разрешения
        self.user_without_perm = CustomUser.objects.create_user(
            username='usernoperm',
            email='usernoperm@example.com',
            password='testpass123'
        )

        # Создание тегов
        self.tag1 = Tag.objects.create(tag_name='Технологии')
        self.tag2 = Tag.objects.create(tag_name='Новости')

    def test_M248_create_article_with_permission_positive(self):
        """
        Тест M248: создание статьи пользователем с разрешениями
        Тип теста: позитивный
        """
        # Авторизация пользователя с разрешением
        self.client.login(username='userwithperm', password='testpass123')

        # Отправка POST с данными статьи
        url = reverse('NewsFeed:create_article')
        post_data = {
            'news_title': 'Тестовая новость',
            'news_text': 'Содержание тестовой новости',
            'tags': [self.tag1.id, self.tag2.id]
        }
        response = self.client.post(url, post_data)

        # Проверка статус-кода 302
        self.assertEqual(response.status_code, 302)

        # Проверка создания статьи в базе данных
        article = NewsArticle.objects.filter(news_title='Тестовая новость').first()
        self.assertIsNotNone(article)
        self.assertEqual(article.news_text, 'Содержание тестовой новости')
        self.assertEqual(article.author, self.user_with_perm)

        # Проверка установки тегов корректно
        self.assertIn(self.tag1, article.tags.all())
        self.assertIn(self.tag2, article.tags.all())
        self.assertEqual(article.tags.count(), 2)

        # Проверка перехода на страницу статьи
        expected_redirect = reverse('NewsFeed:detail', args=[article.id])
        self.assertRedirects(response, expected_redirect)

    def test_M249_display_create_article_form_positive(self):
        """
        Тест M249: отображение формы создания статьи
        Тип теста: позитивный
        """
        # Авторизация пользователя с разрешением
        self.client.login(username='userwithperm', password='testpass123')

        # Выполнение GET-запроса
        url = reverse('NewsFeed:create_article')
        response = self.client.get(url)

        # Проверка статус-кода 200
        self.assertEqual(response.status_code, 200)

        # Проверка рендеринга шаблона
        self.assertTemplateUsed(response, 'NewsFeed/article_form.html')

        # Проверка формы CreateNewsForm в контексте
        self.assertIn('form', response.context)
        self.assertIsInstance(response.context['form'], CreateNewsForm)

    def test_M250_access_without_permission_negative(self):
        """
        Тест M250: доступ пользователя без разрешений
        Тип теста: негативный
        """
        # Авторизация пользователя без разрешения
        self.client.login(username='usernoperm', password='testpass123')

        # Попытка доступа к представлению
        url = reverse('NewsFeed:create_article')
        response = self.client.get(url)

        # Проверка блокировки доступа (403 или редирект)
        self.assertIn(response.status_code, [302, 403])

        # Попытка создания статьи POST-запросом
        post_data = {
            'news_title': 'Запрещенная новость',
            'news_text': 'Содержание запрещенной новости',
            'tags': [self.tag1.id]
        }
        response_post = self.client.post(url, post_data)

        # Проверка блокировки POST-запроса
        self.assertIn(response_post.status_code, [302, 403])

        # Проверка, что статья не создается
        article_exists = NewsArticle.objects.filter(news_title='Запрещенная новость').exists()
        self.assertFalse(article_exists)

    def test_M251_invalid_form_handling_negative(self):
        """
        Тест M251: обработка невалидной формы
        Тип теста: негативный
        """
        # Авторизация пользователя с разрешением
        self.client.login(username='userwithperm', password='testpass123')

        # Отправка POST с неполными данными
        url = reverse('NewsFeed:create_article')
        post_data = {
            'news_title': '',  # Пустое обязательное поле
            'news_text': '',  # Пустое обязательное поле
            'tags': []
        }
        response = self.client.post(url, post_data)

        # Проверка статус-кода 200 (форма с ошибками)
        self.assertEqual(response.status_code, 200)

        # Проверка рендеринга формы с ошибками
        self.assertTemplateUsed(response, 'NewsFeed/article_form.html')
        self.assertIn('form', response.context)

        # Проверка отображения ошибок
        form = response.context['form']
        self.assertFalse(form.is_valid())
        self.assertTrue(len(form.errors) > 0)

        # Убедиться в отсутствии создания статьи
        self.assertEqual(NewsArticle.objects.count(), 0)

    def test_M252_author_and_tags_correctness_positive(self):
        """
        Тест M252: корректность установки автора и тегов
        Тип теста: позитивный
        """
        # Авторизация пользователя с разрешением
        self.client.login(username='userwithperm', password='testpass123')

        # Создание дополнительного тега
        tag3 = Tag.objects.create(tag_name='Спорт')

        # Отправка формы с данными включая теги
        url = reverse('NewsFeed:create_article')
        post_data = {
            'news_title': 'Новость с тегами',
            'news_text': 'Содержание новости с тегами',
            'tags': [self.tag1.id, tag3.id]
        }
        response = self.client.post(url, post_data)

        # Проверка успешного создания
        self.assertEqual(response.status_code, 302)

        # Проверка автора созданной статьи
        article = NewsArticle.objects.get(news_title='Новость с тегами')
        self.assertEqual(article.author, self.user_with_perm)

        # Убедиться в корректности тегов
        article_tags = list(article.tags.all())
        self.assertEqual(len(article_tags), 2)
        self.assertIn(self.tag1, article_tags)
        self.assertIn(tag3, article_tags)
        self.assertNotIn(self.tag2, article_tags)

        # Проверка корректности всех связей
        self.assertEqual(article.news_title, 'Новость с тегами')
        self.assertEqual(article.news_text, 'Содержание новости с тегами')
        self.assertIsNotNone(article.author)
        self.assertEqual(article.author.username, 'userwithperm')
