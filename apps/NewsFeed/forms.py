# forms.py
from django import forms
from django.forms import ModelForm
from tinymce.widgets import TinyMCE
from .models import NewsArticle

class CreateNewsForm(ModelForm):
    class Meta:
        model = NewsArticle
        fields = ['news_title', 'news_text', 'tags']
        labels = {
            'news_title': 'Заголовок', 
            'news_text': 'Текст статьи', 
            'tags': 'Теги'
        }
        widgets = {
            'news_title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите заголовок статьи'
            }),
            'news_text': TinyMCE(attrs={
                'cols': 80,
                'rows': 30,
                'class': 'form-control'
            }),
            'tags': forms.TextInput(attrs={
                'class': 'form-control tags-input',
                'placeholder': 'Введите теги через запятую',
                'data-role': 'tagsinput'
            })
        }
        help_texts = {
            'tags': 'Введите теги через запятую. Например: django, веб-разработка, python'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Если редактируем существующую статью, показываем теги
        if self.instance.pk:
            self.fields['tags'].initial = ', '.join([tag.name for tag in self.instance.tags.all()])