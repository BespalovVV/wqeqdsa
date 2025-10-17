import math

from django.contrib.auth.decorators import login_required, permission_required
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponseRedirect
from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views import generic
from django.contrib import messages
from apps.NewsFeed.forms import CreateNewsForm
from apps.NewsFeed.models import NewsArticle, Comment, NewsImage
from django.core.paginator import Paginator
from django.shortcuts import redirect
from PIL import Image
from django.http import JsonResponse, Http404



def clear_messages(request):
    """Очищает все сообщения из сессии"""
    storage = messages.get_messages(request)
    for message in storage:
        pass


class IndexView(generic.ListView):
    template_name = 'NewsFeed/index.html'
    context_object_name = 'latest_article_list'

    def get_queryset(self):
        """Return the last ten published articles."""
        return NewsArticle.objects.filter(pub_date__lte=timezone.now()).order_by('-pub_date')[:5]


# Create your views here.


class DetailView(generic.DetailView):
    model = NewsArticle
    template_name = 'NewsFeed/detail.html'

    def get_queryset(self):
        """
        Excludes any articles that aren't published yet.
        """
        return NewsArticle.objects.filter(pub_date__lte=timezone.now())




@login_required
def send_comment(request, article_id):
    if request.user.is_authenticated:
        article = get_object_or_404(NewsArticle, pk=article_id)
        q = Comment(article=article, user_id=request.user,
                    pub_datetime=timezone.now(), comment_text=request.POST['comment_text'])
        q.save()
    return HttpResponseRedirect(reverse('NewsFeed:detail', args=(article_id,)))


def index_using_culling(request, page_num='1'):
    """Главная страница новостей с пагинацией"""
    all_articles = NewsArticle.objects.filter(pub_date__lte=timezone.now()).order_by('-pub_date')

    paginator = Paginator(all_articles, 5)
    page_obj = paginator.get_page(page_num)

    for item in page_obj:
        item.news_text = item.news_text[:item.news_main_text_culling]

    page_numbers = get_page_numbers(paginator.num_pages, int(page_num))

    context = {
        'latest_article_list': page_obj,
        'page_numbers': page_numbers,
        'current_page': int(page_num),
        'total_pages': paginator.num_pages,
    }

    return render(request, 'NewsFeed/index.html', context)


def tag_filtered(request, tag_name, page_num='1'):
    """Фильтрация новостей по тегу с использованием django-taggit"""
    # Исправленная фильтрация для taggit
    all_articles = NewsArticle.objects.filter(
        tags__name=tag_name,  # Изменено с tags__tag_name на tags__name
        pub_date__lte=timezone.now()
    ).distinct().order_by('-pub_date')  # distinct() для избежания дублей

    # Используем Django Paginator
    paginator = Paginator(all_articles, 5)
    page_obj = paginator.get_page(page_num)

    # Обрезаем текст статей
    for item in page_obj:
        item.news_text = item.news_text[:item.news_main_text_culling]

    # Создаем номера страниц
    page_numbers = get_page_numbers(paginator.num_pages, int(page_num))

    context = {
        'latest_article_list': page_obj,
        'page_numbers': page_numbers,
        'current_page': int(page_num),
        'total_pages': paginator.num_pages,
        'tag': tag_name,
    }

    return render(request, 'NewsFeed/index.html', context)


def get_page_numbers(total_pages, current_page, slice_radius=4):
    """Вспомогательная функция для создания списка номеров страниц"""
    if total_pages <= 1:
        return []

    if current_page > slice_radius:
        first_slice = current_page - slice_radius
    else:
        first_slice = 1

    second_slice = min(current_page + slice_radius, total_pages)

    page_numbers = list(range(first_slice, second_slice + 1))

    if page_numbers and page_numbers[0] != 1:
        page_numbers.insert(0, 1)
        if page_numbers[1] != 2:
            page_numbers.insert(1, '...')

    if page_numbers and page_numbers[-1] != total_pages:
        if page_numbers[-1] != total_pages - 1:
            page_numbers.append('...')
        page_numbers.append(total_pages)

    return page_numbers

#TODO: Medium priority: make tag reset button (Should be easy really, use ?=next) DONE


@permission_required('apps.core.can_create_news')
def create_article_view(request):
    """Создание новой статьи с django-taggit и загрузкой изображений"""

    if request.method == 'POST':
        form = CreateNewsForm(request.POST, request.FILES)

        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            form.save_m2m()

            if 'images' in request.FILES:
                for image_file in request.FILES.getlist('images'):
                    if is_valid_image(image_file):
                        news_image = NewsImage.objects.create(image=image_file)
                        process_uploaded_image(news_image.image.path, target_width=800, target_height=600)
            clear_messages(request)
            messages.success(request, 'Статья успешно создана!')
            return redirect('NewsFeed:detail', pk=article.id)
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме.')
    else:
        form = CreateNewsForm()

    return render(request, 'NewsFeed/article_form.html', {'form': form})


@csrf_exempt
@login_required
def tinymce_upload(request):
    """Загрузка изображений для TinyMCE редактора"""

    if request.method != 'POST':
        return JsonResponse({'error': 'Только POST запросы'}, status=405)

    try:
        # Получаем файл
        file = request.FILES.get('file')
        if not file:
            return JsonResponse({'error': 'Файл не найден'}, status=400)

        # Проверяем файл
        if not is_valid_image(file):
            return JsonResponse({'error': 'Неподдерживаемый файл'}, status=400)

        # Сохраняем изображение
        news_image = NewsImage.objects.create(image=file)

        # Обрабатываем изображение (изменяем размер для TinyMCE)
        process_uploaded_image(news_image.image.path, target_width=800, target_height=600)

        # ИСПРАВЛЕНИЕ: создаем правильный абсолютный URL
        scheme = request.scheme  # http или https
        host = request.get_host()  # localhost:8000
        media_url = news_image.image.url  # /media/news_images/...

        absolute_url = f"{scheme}://{host}{media_url}"
        print(f"Возвращаемый URL: {absolute_url}")  # Для отладки
        return JsonResponse({
            'location': absolute_url
        })

    except Exception as e:
        return JsonResponse({'error': f'Ошибка загрузки: {str(e)}'}, status=500)


def is_valid_image(file):
    """Проверяет валидность изображения"""
    allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
    if file.content_type not in allowed_types:
        return False

    max_size = 10 * 1024 * 1024  # 10MB
    if file.size > max_size:
        return False

    return True


def process_uploaded_image(image_path, target_width=800, target_height=600):
    """Обрабатывает загруженное изображение - изменяет размер с сохранением пропорций"""

    try:
        with Image.open(image_path) as img:
            if img.mode != 'RGB':
                img = convert_to_rgb(img)

            processed_img = resize_image_proportional(img, target_width, target_height)

            processed_img.save(image_path, 'JPEG', quality=85, optimize=True)

    except Exception as e:
        print(f"Ошибка обработки изображения: {e}")


def convert_to_rgb(img):
    if img.mode in ('RGBA', 'LA', 'P'):
        background = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'P':
            img = img.convert('RGBA')
        if img.mode in ('RGBA', 'LA'):
            background.paste(img, mask=img.split()[-1])
        else:
            background.paste(img)
        return background
    else:
        return img.convert('RGB')


def resize_image_proportional(img, max_width, max_height):
    """Изменяет размер изображения с сохранением пропорций"""

    current_width, current_height = img.size

    width_ratio = max_width / current_width
    height_ratio = max_height / current_height

    scale_ratio = min(width_ratio, height_ratio)

    if scale_ratio > 1:
        scale_ratio = 1

    new_width = int(current_width * scale_ratio)
    new_height = int(current_height * scale_ratio)

    return img.resize((new_width, new_height), Image.Resampling.LANCZOS)


@permission_required('apps.core.can_get_moderation_functions')
def edit_article_view(request, pk):
    """Редактирование статьи с TinyMCE редактором"""
    article = get_object_or_404(NewsArticle, pk=pk)

    if request.method == 'POST':
        form = CreateNewsForm(request.POST, request.FILES, instance=article)

        if form.is_valid():
            updated_article = form.save(commit=False)
            updated_article.author = article.author
            updated_article.save()
            form.save_m2m()

            if 'images' in request.FILES:
                for image_file in request.FILES.getlist('images'):
                    if is_valid_image(image_file):
                        news_image = NewsImage.objects.create(image=image_file)
                        process_uploaded_image(news_image.image.path, target_width=800, target_height=600)
            clear_messages(request)
            messages.success(request, 'Статья успешно обновлена!')
            return redirect('NewsFeed:detail', pk=article.id)
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме.')
    else:
        form = CreateNewsForm(instance=article)

    return render(request, 'NewsFeed/article_edit_form.html', {
        'form': form,
        'article': article
    })


@permission_required('apps.core.can_get_moderation_functions')
def delete_article_view(request, pk):
    """Удаление статьи модератором"""
    article = get_object_or_404(NewsArticle, pk=pk)

    if request.method == 'POST':
        article_title = article.news_title
        article.delete()
        messages.success(request, f'Статья "{article_title}" успешно удалена!')
        clear_messages(request)
        return redirect('NewsFeed:news')

    return render(request, 'NewsFeed/article_confirm_delete.html', {
        'article': article
    })
