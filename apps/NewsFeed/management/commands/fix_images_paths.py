# management/commands/fix_image_paths.py
from django.core.management.base import BaseCommand
from apps.NewsFeed.models import NewsArticle
import re


class Command(BaseCommand):
    help = 'Исправляет относительные пути к изображениям в статьях'

    def handle(self, *args, **options):
        articles = NewsArticle.objects.all()
        fixed_count = 0

        for article in articles:
            original_text = article.news_text

            # Заменяем относительные пути на абсолютные
            fixed_text = re.sub(
                r'src="\.\.\/\.\.\/\.\.\/media\/',
                'src="/media/',
                original_text
            )

            if fixed_text != original_text:
                article.news_text = fixed_text
                article.save()
                fixed_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Исправлена статья: {article.news_title}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'Исправлено статей: {fixed_count}')
        )
