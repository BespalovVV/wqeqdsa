from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from markdownx.models import MarkdownxField
from markdownx.utils import markdownify
from taggit.managers import TaggableManager
from apps.UserSystem.models import CustomUser
from tinymce.models import HTMLField
from django.contrib.auth import get_user_model
import datetime
from django.utils.html import strip_tags
import re
from bs4 import BeautifulSoup

User = get_user_model()

class NewsArticle(models.Model):
    news_title = models.CharField(max_length=200, verbose_name="Заголовок")
    pub_date = models.DateField('date published', default=timezone.now)
    news_text = HTMLField(verbose_name="Текст статьи")  # TinyMCE поле
    tags = TaggableManager(verbose_name="Теги", help_text="Разделяйте теги запятыми")
    news_main_text_culling = models.IntegerField(
        default=800,
        validators=[MaxValueValidator(800), MinValueValidator(1)]
    )
    author = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)

    def get_absolute_url(self):
        return reverse('NewsFeed:detail', args=[int(self.id)])

    def __str__(self):
        return self.news_title

    def was_published_recently(self):
        now = timezone.now().date()
        return now - timezone.timedelta(days=4) <= self.pub_date <= now

    def get_first_image(self):
        """Извлекает первое изображение из HTML-контента статьи"""
        if not self.news_text:
            return None

        # Ищем первый тег img в HTML
        img_pattern = r'<img[^>]+src="([^"]+)"[^>]*>'
        match = re.search(img_pattern, self.news_text)

        if match:
            img_url = match.group(1)
            # Проверяем, что это не относительный путь
            if img_url.startswith('../../../media/'):
                img_url = img_url.replace('../../../media/', '/media/')
            return img_url
        return None

    def get_first_paragraph(self):
        """Возвращает первый абзац статьи без HTML тегов"""
        if not self.news_text:
            return ""

        # Уменьшаем лимит для превью (вместо news_main_text_culling)
        preview_limit = 300  # Фиксированный лимит для превью

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(self.news_text, 'html.parser')

            # Удаляем заголовки и служебные теги
            for tag in soup(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'script', 'style']):
                tag.decompose()

            # Ищем первый абзац
            first_p = soup.find('p')
            if first_p:
                text = first_p.get_text(strip=True)
                # Убираем HTML entities
                text = re.sub(r'&\w+;', ' ', text)
                # Убираем лишние пробелы
                text = ' '.join(text.split())

                # Используем фиксированный лимит
                if len(text) > preview_limit:
                    truncated = text[:preview_limit].rstrip()
                    return truncated + '...'
                return text

            # Если нет тега p, берем весь текст
            clean_text = soup.get_text(strip=True)
            clean_text = re.sub(r'&\w+;', ' ', clean_text)
            clean_text = ' '.join(clean_text.split())

            if len(clean_text) > preview_limit:
                truncated = clean_text[:preview_limit].rstrip()
                return truncated + '...'
            return clean_text

        except Exception as e:
            # Fallback на простую обработку
            clean_text = strip_tags(self.news_text)
            clean_text = ' '.join(clean_text.split())
            if len(clean_text) > preview_limit:
                truncated = clean_text[:preview_limit].rstrip()
                return truncated + '...'
            return clean_text

    def get_reading_time(self):
        """Примерное время чтения статьи в минутах"""
        if not self.news_text:
            return 1

        word_count = len(strip_tags(self.news_text).split())
        reading_time = max(1, word_count // 200)  # 200 слов в минуту
        return reading_time


    class Meta:
        verbose_name = "Статья"
        verbose_name_plural = "Статьи"
        ordering = ['-pub_date']


# Модель для загружаемых изображений
class NewsImage(models.Model):
    image = models.ImageField(upload_to='news_images/%Y/%m/%d/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    alt_text = models.CharField(max_length=200, blank=True, help_text="Альтернативный текст для изображения")

    class Meta:
        verbose_name = "Изображение новости"
        verbose_name_plural = "Изображения новостей"
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"Изображение {self.id}"

class Comment(models.Model):
    article = models.ForeignKey(NewsArticle, on_delete=models.CASCADE)
#    user_name = models.CharField(max_length=30)
    user_id = models.ForeignKey(CustomUser,  null=True, on_delete=models.SET_NULL)
    comment_text = models.CharField(max_length=600)
    pub_datetime = models.DateTimeField('date published')

    class Meta:
        ordering = ["pub_datetime"]

    def __str__(self):
        return self.user_id.username + ": " +str(self.comment_text)[:20] + " at " + str(self.pub_datetime.strftime("%Y-%m-%d %H:%M:%S"))

    def get_absolute_url(self):
        return reverse('NewsFeed:detail', args=[int(self.article.id)])



#class NewsPreview(models.Model): #Probably is unneeded, but if someone likes the idea I can work on that
#    news_title = models.CharField(max_length=200)
#    news_text_preview = models.CharField(max_length=800) #Possible data duplication... is there any way to avoid it? #Maybe we should just mark the end of the preview in original text by invisible markdown
#    main_article_link = models.CharField(max_length=300) #Questionable decision, about to be hardcoded, weak to directory renames and such
#                                                         #Possible solution? swap it with a link to a model and make Django do the job of putting links in
#    pub_date = models.DateField('date published')  # Implementing preview culling is possible to prevent data duplication, while custom headers are still ?optional?
#
#    def __str__(self):
#        return self.news_title
#
#    def was_published_recently(self):
#        now = timezone.now()
#        return now - datetime.timedelta(days=4) <= self.pub_date <= now


# Create your models here.
