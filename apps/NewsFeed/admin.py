from django.contrib import admin

from .models import NewsArticle
from .models import Comment
from .models import NewsImage
from django.utils.html import format_html
@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('article', 'user_id', 'comment_text', 'pub_datetime')
    pass

admin.site.register(NewsArticle)


@admin.register(NewsImage)
class NewsImageAdmin(admin.ModelAdmin):
    list_display = ['id', 'image_preview', 'image', 'uploaded_at']
    list_filter = ['uploaded_at']
    readonly_fields = ['image_preview', 'uploaded_at']

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width: 150px; max-height: 150px; object-fit: cover;"/>',
                obj.image.url
            )
        return "Нет изображения"

    image_preview.short_description = "Превью"

#admin.site.register(Comment)

# Register your models here.
