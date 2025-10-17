from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.humanize.templatetags.humanize import naturaltime
from django.forms import DateInput
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.views.decorators.http import require_POST
from django.urls import reverse_lazy, reverse
from django.utils import timezone
from django.views import generic
from django.views.generic import CreateView, UpdateView, DeleteView
from django.views.generic.base import View
from django.template.loader import render_to_string
from apps.core.models import Project, ProjectEntry, Team, TeamEntry, Direction, EventType, ProjectResult, Skill, \
    ProjectEvaluationSettings, ProjectWorkCard, ProjectVerificationRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.decorators import method_decorator
from . import models
from formtools.wizard.views import SessionWizardView
from .forms import NewUserForm, CreateTeamForm, CreateProjectForm, ProjectEvaluationForm, ProjectWorkCardForm
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required, user_passes_test
from django.contrib.auth import get_user_model
from .models import CustomUser
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
# def index(request):
#     return HttpResponse("Hello, world. You're at the core's index.")
from functools import wraps
from django.http import HttpResponseForbidden
from django.db.models import Count,  Case, When, IntegerField,Avg
from django.db.models import Q, Max, Min


def check_project_editable(view_func):
    """Простой декоратор для проверки возможности редактирования проекта"""

    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        # Ищем project_pk в разных местах
        project_pk = (kwargs.get('project_pk') or
                     kwargs.get('pk') or
                     kwargs.get('project_id'))  # <- Добавили project_id

        # Для карточек работ
        if 'card_id' in kwargs:
            work_card = get_object_or_404(ProjectWorkCard, pk=kwargs['card_id'])
            project = work_card.project
        # Для обычных проектов
        elif project_pk:
            project = get_object_or_404(Project, pk=project_pk)
        else:
            return view_func(request, *args, **kwargs)

        # Простая проверка
        if project.project_status == 'fin':
            messages.error(request, 'Проект завершен. Изменения запрещены.')
            return redirect('core:project_detail', pk=project_pk)   # Перенаправляем на список проектов

        return view_func(request, *args, **kwargs)

    return _wrapped_view


def guest_or_authenticated_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated or request.session.get('is_guest', False):
            return view_func(request, *args, **kwargs)
        else:
            return HttpResponseForbidden("You do not have permission to view this project.")
    return _wrapped_view

def event(request):
    latest_projects_list = Project.objects.all()
    return HttpResponse(
        "This is event placeholder:" + latest_projects_list[0].project_name + " " + latest_projects_list[
            0].project_info)


# should implement checking user permissions here (can manage the project? is the project owner? can join the project?)
class ProjectDetailedView(generic.DetailView):  # also check if already joined the project and check status of joining
    model = Project
    template_name = 'core/project_detail.html'

def is_guest_user(request):
    return request.session.get('is_guest', False)


@guest_or_authenticated_required
def project_detail_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    users_entry = None
    already_entered = False
    is_author = False
    general_messages = None
    team = None
    can_change_status = False
    can_create_team = False
    can_manage_teams = False

    if request.user.is_authenticated:
        # Проверка является ли пользователь автором
        is_author = project.is_author(request.user)
        
        # Проверка может ли пользователь менять статус
        can_change_status = project.can_change_status(request.user)
        
        # Проверка заявки на участие
        users_entry = models.ProjectEntry.objects.filter(
            user=request.user, 
            project=project
        ).first()
        
        already_entered = bool(users_entry) or is_author
        
        # Получаем команду пользователя ТОЛЬКО в текущем проекте
        if already_entered:
            general_messages = models.ProjectChatMessage.objects.filter(project=project)
            
            # Исправленный запрос - ищем команды, которые связаны с проектом
            team = project.project_teams.filter(  # Используем related_name из Project
                team_members=request.user
            ).first()
            
            # Проверка прав на создание/управление командами
            can_create_team = project.can_create_team(request.user)
            can_manage_teams = project.can_manage_teams(request.user)

    context = {
        'project': project,
        'project_entry': users_entry,
        'already_entered': already_entered,
        'is_author': is_author,
        'general_messages': general_messages,
        'team': team,
        'can_change_status': can_change_status,
        'can_create_team': can_create_team,
        'can_manage_teams': can_manage_teams,
    }
    
    return render(request, 'core/project_detail/index.html', context)

@check_project_editable
@login_required
def manage_project_authors(request, pk):
    """Управление авторами проекта"""
    project = get_object_or_404(models.Project, pk=pk)

    # Проверяем права: только существующие авторы могут добавлять новых авторов
    if not project.is_author(request.user):
        messages.error(request, 'У вас нет прав для управления авторами этого проекта')
        return redirect('core:project_detail', pk=pk)

    # Получаем участников, которые не являются авторами
    potential_authors = project.project_participants.exclude(
        id__in=project.project_authors.all()
    ).order_by('first_name', 'last_name')

    # Поиск среди участников
    search_query = request.GET.get('search')
    if search_query:
        potential_authors = potential_authors.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(username__icontains=search_query)
        )

    # Пагинация
    paginator = Paginator(potential_authors, 10)
    page_number = request.GET.get('page')
    potential_authors = paginator.get_page(page_number)

    context = {
        'project': project,
        'potential_authors': potential_authors,
        'current_authors': project.project_authors.all(),
        'search_query': search_query
    }

    return render(request, 'core/manage_project_authors/index.html', context)

@check_project_editable
@login_required
def add_project_author(request, pk, user_id):
    """Добавление автора к проекту"""
    project = get_object_or_404(models.Project, pk=pk)
    user_to_add = get_object_or_404(models.CustomUser, pk=user_id)

    # Проверяем права
    if not project.is_author(request.user):
        messages.error(request, 'У вас нет прав для добавления авторов')
        return redirect('core:project_detail', pk=pk)

    # Проверяем, что пользователь является участником проекта
    if user_to_add not in project.project_participants.all():
        messages.error(request, 'Пользователь должен быть участником проекта')
        return redirect('core:manage_project_authors', pk=pk)

    # Проверяем, что пользователь еще не автор
    if user_to_add in project.project_authors.all():
        messages.warning(request, 'Пользователь уже является автором проекта')
        return redirect('core:manage_project_authors', pk=pk)

    if request.method == 'POST':
        project.project_authors.add(user_to_add)
        messages.success(request, f'{user_to_add.get_name()} добавлен в авторы проекта')
        return redirect('core:manage_project_authors', pk=pk)

    return render(request, 'core/confirm_add_author.html', {
        'project': project,
        'user_to_add': user_to_add
    })

@check_project_editable
@login_required
def remove_project_author(request, pk, user_id):
    """Удаление автора из проекта"""
    project = get_object_or_404(models.Project, pk=pk)
    user_to_remove = get_object_or_404(models.CustomUser, pk=user_id)

    # Проверяем права
    if not project.is_author(request.user):
        messages.error(request, 'У вас нет прав для удаления авторов')
        return redirect('core:project_detail', pk=pk)

    # Нельзя удалить себя, если ты единственный автор
    if user_to_remove == request.user and project.project_authors.count() == 1:
        messages.error(request, 'Нельзя удалить единственного автора проекта')
        return redirect('core:manage_project_authors', pk=pk)

    if request.method == 'POST':
        project.project_authors.remove(user_to_remove)
        messages.success(request, f'{user_to_remove.get_name()} удален из авторов проекта')

        # Если пользователь удалил себя, перенаправляем на детали проекта
        if user_to_remove == request.user:
            return redirect('core:project_detail', pk=pk)

        return redirect('core:manage_project_authors', pk=pk)

    return render(request, 'core/confirm_remove_author.html', {
        'project': project,
        'user_to_remove': user_to_remove,
        'is_self': user_to_remove == request.user
    })

@check_project_editable
@login_required
def change_project_status_view(request, project_id):
    """Смена статуса проекта автором"""
    project = get_object_or_404(Project, id=project_id)

    if not project.can_change_status(request.user):
        messages.error(request, 'У вас нет прав для изменения статуса этого проекта')
        return redirect('core:project_detail', pk=project.id)

    available_statuses = project.get_available_next_statuses(request.user)

    available_statuses = [
        status for status in available_statuses
        if status[0] != 'fin'
    ]

    if not available_statuses:
        messages.info(request, 'Нет доступных статусов для изменения')
        return redirect('core:project_detail', pk=project.id)

    if request.method == 'POST':
        new_status = request.POST.get('new_status')
        notes = request.POST.get('notes', '')

        if new_status == 'fin':
            messages.error(request, 'Статус "Проект завершен" может быть установлен только системой после верификации')
            return redirect('core:project_detail', pk=project.id)

        available_status_codes = [status[0] for status in available_statuses]
        if new_status not in available_status_codes:
            messages.error(request, 'Недопустимый статус')
            return redirect('core:project_detail', pk=project.id)

        old_status = project.project_status
        project.project_status = new_status
        project.save()

        messages.success(request, f'Статус проекта изменен на "{project.get_project_status_display()}"')
        return redirect('core:project_detail', pk=project.id)

    context = {
        'project': project,
        'available_statuses': available_statuses
    }

    return render(request, 'core/change_project_statuc/index.html', context)


@method_decorator(guest_or_authenticated_required, name='dispatch')
class ProjectListView(generic.ListView):
    model = Project
    paginate_by = 10
    template_name = 'core/project_list/index.html'

    def get_queryset(self):
        # Исключаем проекты на рассмотрении (pen) и отклоненные (den)
        queryset = Project.objects.filter(
            project_status__in=['acc', 'recruitment', 'team_formation', 'active_work', 'evaluation', 'fin']
        ).order_by('-pub_date')

        # Добавляем фильтрацию по статусу из GET-параметров
        status_filter = self.request.GET.get('status')
        if status_filter and status_filter != 'all':
            queryset = queryset.filter(project_status=status_filter)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_status'] = self.request.GET.get('status', 'all')
        return context


# deprecated
def register_request(request):
    if request.method == "POST":
        form = NewUserForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()
            messages.info(request,
                          "Регистрация прошла успешно. Ожидайте подтверждения модератором для активации аккаунта.")
            return render(request, "core/register/index.html", {"registration_success": True})
        else:
            return render(request=request, template_name="core/register/index.html", context={"register_form": form})

    form = NewUserForm()
    return render(request=request, template_name="core/register/index.html", context={"register_form": form})


@login_required
def dashboard(request):
    return render(request, 'account/dashboard.html', {'section': 'dashboard'})


def logout_view(request):
    logout(request)
    return redirect('NewsFeed:news')




def is_admin_or_moderator(user):
    """Проверяет, является ли пользователь суперпользователем или модератором"""
    if user.is_superuser:
        return True

    # Проверяем, состоит ли пользователь в группе "Модератор"
    return user.groups.filter(name='Модератор').exists()


@login_required
@user_passes_test(is_admin_or_moderator)
def registration_requests_view(request):
    """Отображает список заявок на регистрацию с пагинацией"""
    all_pending_users = CustomUser.objects.filter(is_active=False).order_by('-date_joined')

    paginator = Paginator(all_pending_users, 10)
    page_number = request.GET.get('page')

    try:
        pending_users = paginator.page(page_number)
    except PageNotAnInteger:
        pending_users = paginator.page(1)
    except EmptyPage:
        pending_users = paginator.page(paginator.num_pages)

    context = {
        'pending_users': pending_users,
        'total_requests': all_pending_users.count(),
        'paginator': paginator,
    }
    return render(request, 'core/registration_requests/index.html', context)

@login_required
@user_passes_test(is_admin_or_moderator)
def approve_user(request, user_id):
    """Принимает заявку пользователя"""
    if request.method == 'POST':
        user = get_object_or_404(CustomUser, id=user_id, is_active=False)
        user.is_active = True
        user.save()
        messages.success(request, f'Пользователь {user.username} успешно активирован.')
        return redirect('core:registration_requests')
    return redirect('core:registration_requests')

@login_required
@user_passes_test(is_admin_or_moderator)
def reject_user(request, user_id):
    """Отклоняет заявку пользователя"""
    if request.method == 'POST':
        user = get_object_or_404(CustomUser, id=user_id, is_active=False)
        username = user.username
        user.delete()
        messages.warning(request, f'Заявка пользователя {username} отклонена и удалена.')
        return redirect('core:registration_requests')
    return redirect('core:registration_requests')


# books_containing_genre = Book.objects.filter(genre__name__icontains='fiction')
# ^ filter using name of a Foreign key field's name
# type__cover__name__exact - filtering using multiple levels of Foreign keys
# book -> FK type -> FK cover -> cover name

# Deprecated


#
# swap with a custom form actually, so I can actually save user info as well


class ProjectUpdate(UpdateView):
    model = Project
    fields = ['project_name', 'project_info', 'event_type', 'direction_type', 'project_skills', 'project_start',
              'project_end', ]
    labels = {'project_name': 'Название проекта', 'project_info': 'Информация о проекте',
              'event_type': 'Название направления', 'project_skills': 'Навыки мероприятия',
              'project_start': 'Начало проекта', 'project_end': 'Конец проекта'}


class ProjectDelete(DeleteView):
    model = Project
    success_url = reverse_lazy('NewsFeed:news')


# using custom form and view in order to implement user saving
@permission_required('core.can_create_projects')
def create_project_view(request):
    if request.method == 'POST':
        project_form = CreateProjectForm(request.POST)

        if project_form.is_valid():
            # Сохраняем проект
            project = project_form.save(commit=False)
            project.save()

            # Сохраняем теги (навыки)
            project_form.save_m2m()

            # Добавляем автора проекта
            project.project_authors.add(request.user)

            messages.success(request, 'Проект успешно создан!')
            return HttpResponseRedirect(reverse('core:project_detail', args=[int(project.id)]))
        else:
            # Выводим ошибки форм
            for form, form_name in [(project_form, 'Проект')]:
                for field, errors in form.errors.items():
                    for error in errors:
                        field_label = form.fields[field].label if field in form.fields else field
                        messages.error(request, f"{form_name} - {field_label}: {error}")
    else:
        project_form = CreateProjectForm()

    context = {
        'project_form': project_form,
    }
    return render(request, 'core/project_form/index.html', context)


@permission_required('core.can_moderate_projects')
def accept_new_projects_view(request):
    # Базовый запрос для проектов на модерации
    pending_projects = models.Project.objects.filter(project_status='pen').prefetch_related(
        'project_skills', 'project_authors'
    ).order_by('-pub_date')

    # Поиск и фильтрация
    search_query = request.GET.get('search')
    direction_filter = request.GET.get('direction')

    if search_query:
        pending_projects = pending_projects.filter(
            Q(project_name__icontains=search_query) |
            Q(project_info__icontains=search_query)
        )

    if direction_filter:
        pending_projects = pending_projects.filter(direction_type=direction_filter)

    # Пагинация
    paginator = Paginator(pending_projects, 10)  # 10 проектов на страницу
    page_number = request.GET.get('page')
    pending_projects = paginator.get_page(page_number)

    # Получаем уникальные направления для фильтра
    directions = models.Project.objects.filter(
        project_status='pen'
    ).values_list('direction_type', flat=True).distinct()

    context = {
        'object_list': pending_projects,
        'search_query': search_query,
        'direction_filter': direction_filter,
        'directions': directions,
        'total_pending': models.Project.objects.filter(project_status='pen').count()
    }

    return render(request, 'core/new_projects_mod/index.html', context)


@permission_required('core.can_moderate_projects')
def accept_project_view(request, pk):
    project = get_object_or_404(models.Project, pk=pk)

    if request.method == 'POST':
        project.project_status = 'acc'
        project.save()
        messages.success(request, f'Проект "{project.project_name}" успешно принят!')
        return redirect('core:new_pending_projects_mod')

    return render(request, 'core/confirm_accept_project.html', {'project': project})


@permission_required('core.can_moderate_projects')
def deny_project_view(request, pk):
    project = get_object_or_404(models.Project, pk=pk)

    if request.method == 'POST':
        deny_reason = request.POST.get('deny_reason', '')
        project.project_status = 'den'
        project.save()

        # Здесь можно добавить уведомление автору проекта с причиной отклонения
        messages.success(request, f'Проект "{project.project_name}" отклонен.')
        return redirect('core:new_pending_projects_mod')

    return render(request, 'core/confirm_deny_project.html', {'project': project})


#убрать
def start_project_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.project_authors.contains(request.user) or request.user.is_superuser:
        project.project_status = 'act'
        project.save()
    return redirect('core:project_detail', args=[pk])


def finish_project_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.project_authors.contains(request.user) or request.user.is_superuser:
        project.project_status = 'fin'
        project.save()
    return reverse('core:project_detail', args=[pk])

@check_project_editable
@permission_required('core.can_enter_projects')
def enter_the_project_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not project.project_authors.contains(request.user) and not models.ProjectEntry.objects.filter(user=request.user,
                                                                                                     project=project):
        project_entry = models.ProjectEntry(user=request.user, project=project)
        project_entry.save()
    return HttpResponseRedirect(reverse('core:project_detail', args=(pk,)))


# End of group


@login_required
def look_project_applicants_view(request, pk):
    project = get_object_or_404(models.Project, pk=pk)
    is_author = False
    project_entries = None

    if request.user.is_authenticated:
        if project.project_authors.contains(request.user):
            project_entries = models.ProjectEntry.objects.filter(project=project).order_by('-status', '-pub_date')
            is_author = True

            # Добавляем пагинацию
            paginator = Paginator(project_entries, 10)  # 10 заявок на страницу
            page_number = request.GET.get('page')
            project_entries = paginator.get_page(page_number)

    return render(request, 'core/project_entries/index.html',
                  {'project_entries': project_entries, 'is_author': is_author, 'project': project})


@login_required
def look_project_participants_view(request, pk):
    project = get_object_or_404(models.Project, pk=pk)
    is_author = False
    project_participants = None

    if request.user.is_authenticated:
        if project.project_authors.contains(request.user):
            project_participants = project.project_participants.all().order_by('first_name', 'last_name')
            is_author = True

            # Добавляем пагинацию
            paginator = Paginator(project_participants, 12)  # 12 участников на страницу
            page_number = request.GET.get('page')
            project_participants = paginator.get_page(page_number)
        else:
            project = None

    return render(request, 'core/project_participants/index.html',
                  {'project_participants': project_participants, 'is_author': is_author, 'project': project})


# could probably group these instead, using 1 case and getting #done using bool and if statement
# swap with more if statements if needed
@check_project_editable
def change_status_event_entry_view(request, project_pk, entry_pk, new_status):
    project_entry = get_object_or_404(ProjectEntry, pk=entry_pk)
    if new_status == 'accepted':
        project_entry.status = 'acc'
        project_entry.project.project_participants.add(project_entry.user)
    elif new_status == 'kicked':  # check if this causes any errors if it somehow gets called #UPD: apparenty, it does not
        project_entry.project.project_participants.remove(project_entry.user)
        project_entry.status = 'den'
    else:
        project_entry.status = 'den'
    project_entry.status_changed_date = timezone.now()
    project_entry.save()
    return HttpResponseRedirect(reverse('core:check_applicants_for_project', args=(project_pk,)))


@check_project_editable
def deny_event_entry_view(request, project_pk, entry_pk):
    project_entry = get_object_or_404(ProjectEntry, pk=entry_pk)
    project_entry.status = 'acc'
    project_entry.save()
    return HttpResponseRedirect(reverse('core:check_applicants_for_project', args=(project_pk,)))


@login_required
def my_projects_view(request):
    owned_projects = models.Project.objects.filter(project_authors=request.user)
    part_projects = models.Project.objects.filter(project_participants=request.user)

    # Получаем фильтры из GET параметров
    status_filter = request.GET.get('status')
    search_query = request.GET.get('search')

    if status_filter:
        owned_projects = owned_projects.filter(project_status=status_filter)
        part_projects = part_projects.filter(project_status=status_filter)

    if search_query:
        owned_projects = owned_projects.filter(project_name__icontains=search_query)
        part_projects = part_projects.filter(project_name__icontains=search_query)

    # Сортировка по дате публикации
    owned_projects = owned_projects.order_by('-pub_date')
    part_projects = part_projects.order_by('-pub_date')

    # Статусы проектов
    PROJECT_STATUS = [
        ('pen', 'На рассмотрении'),
        ('acc', 'Принято'),
        ('den', 'Отклонено'),
        ('recruitment', 'Набор участников'),
        ('team_formation', 'Формирование команд'),
        ('active_work', 'Активная работа'),
        ('evaluation', 'Подведение итогов'),
        ('fin', 'Завершено')
    ]

    context = {
        'owned_projects': owned_projects,
        'part_projects': part_projects,
        'current_status': status_filter,
        'current_search': search_query,
        'PROJECT_STATUS': PROJECT_STATUS
    }

    return render(request, 'core/my_project_list/index.html', context)


# should you really merge notice/comments views into one?
@check_project_editable
@login_required
def send_notice(request, project_pk):
    if request.user.is_authenticated:
        project = get_object_or_404(Project, pk=project_pk)
        q = models.ProjectNotice(project=project, user=request.user, pub_datetime=timezone.now(),
                                 notice_text=request.POST['notice_text'])
        q.save()
    return HttpResponseRedirect(reverse('core:project_detail', args=(project_pk,)))


# but you can really merge project/team into one, using 1 additional variable
@check_project_editable
@login_required
def send_message(request, project_pk, team_pk):
    if request.user.is_authenticated:
        project = get_object_or_404(Project, pk=project_pk)
        if team_pk == "general":
            q = models.ProjectChatMessage(project=project, user=request.user, pub_datetime=timezone.now(),
                                          message_text=request.POST['message_text'])
        else:
            team = get_object_or_404(Team, pk=team_pk)
            q = models.TeamChatMessage(team=team, user=request.user, pub_datetime=timezone.now(),
                                       message_text=request.POST['message_text'])
        q.save()
    return redirect(reverse('core:project_detail', args=(project_pk,)))


#Ajax way to get full message history temporarry solutions for proof of concept
#TODO: Will become bloated in the future, should be refactored into returning only finite array of messages
#e.x. pagination of messages?

from django.utils.html import escape
from django.http import JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View


class AjaxGetMessages(LoginRequiredMixin, View):
    def get(self, request, project_pk, channel_pk):
        if channel_pk == "general":
            project = models.Project.objects.filter(pk=project_pk).first()
            messages = models.ProjectChatMessage.objects.filter(project=project)
        else:
            team = models.Team.objects.filter(pk=channel_pk).first()
            messages = models.TeamChatMessage.objects.filter(team=team)

        results = []
        for message in messages:
            # Экранируем опасные символы в тексте сообщения
            safe_message_text = escape(message.message_text)
            result = [
                escape(message.user.get_name()),
                message.user.id,
                safe_message_text,
                naturaltime(message.pub_datetime)
            ]
            results.append(result)

        return JsonResponse(results, safe=False)


@login_required
def look_project_teams(request, pk):
    """Просмотр команд проекта с учетом прав доступа"""
    project = get_object_or_404(Project, pk=pk)

    # Проверяем права доступа
    is_author = request.user in project.project_authors.all()
    is_participant = request.user in project.project_participants.all()
    is_user_in_project = is_author or is_participant

    if not is_user_in_project:
        messages.error(request, 'У вас нет доступа к командам этого проекта')
        return redirect('core:project_detail', pk=project.id)

    # Получаем команды с дополнительной информацией
    teams = project.project_teams.annotate(
        members_count=Count('team_members')
    ).prefetch_related('team_members', 'team_captain')

    # Проверяем, в какой команде состоит пользователь
    user_team = None
    for team in teams:
        if request.user in team.team_members.all():
            user_team = team
            break

    # Определяем права на создание команд и вступление
    can_create_team = project.user_can_create_team(request.user)
    can_join_teams = project.user_can_join_team(request.user)

    context = {
        'project': project,
        'is_user_in_project': is_user_in_project,
        'is_author': is_author,
        'is_participant': is_participant,
        'project_teams': teams,
        'user_team': user_team,
        'can_create_team': can_create_team,
        'can_join_teams': can_join_teams,
        'max_team_size': project.maximum_members_in_team,
        'team_creation_mode': project.team_creation_mode
    }

    return render(request, 'core/project_teams/index.html', context)


@login_required
def look_project_team_applicants(request, team_pk):
    team = get_object_or_404(models.Team, pk=team_pk)
    is_author = False
    team_entries = None
    project = None

    if request.user.is_authenticated:
        if team.team_captain == request.user:
            # Находим проект, к которому принадлежит команда
            project = models.Project.objects.filter(project_teams=team).first()

            # Сортировка с приоритетом статусов (без полей дат)
            team_entries = models.TeamEntry.objects.filter(team=team).annotate(
                status_order=Case(
                    When(status='pen', then=1),  # Ожидающие первыми
                    When(status='acc', then=2),  # Принятые вторыми
                    When(status='den', then=3),  # Отклоненные третьими
                    default=4,
                    output_field=IntegerField()
                )
            ).order_by('status_order', 'id')  # Сортируем по статусу, затем по ID
            is_author = True

            # Добавляем пагинацию
            paginator = Paginator(team_entries, 10)  # 10 заявок на страницу
            page_number = request.GET.get('page')
            team_entries = paginator.get_page(page_number)

    return render(request, 'core/team_entries.html',
                  {'team_entries': team_entries, 'is_author': is_author, 'team': team, 'project': project})
@check_project_editable
@login_required
def team_change_status_event_entry_view(request, team_pk, entry_pk, new_status):
    team_entry = get_object_or_404(TeamEntry, pk=entry_pk)
    if new_status == 'accepted':
        team_entry.status = 'acc'
        team_entry.team.team_members.add(team_entry.user)
    elif new_status == 'kicked':  # check if this causes any errors if it somehow gets called #UPD: apparenty, it does not
        team_entry.team.team_members.remove(team_entry.user)
        team_entry.status = 'den'
    else:
        team_entry.status = 'den'
    team_entry.save()
    return HttpResponseRedirect(reverse('core:project_teams_applications', args=(team_pk,)))
@check_project_editable
@login_required
def create_team_view(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk)


    if not project.user_can_create_team(request.user):
        if request.user in project.project_authors.all():
            messages.error(request, 'Произошла ошибка при проверке прав')
        else:
            messages.error(request, 'Вы уже являетесь капитаном команды в этом проекте')
        return redirect('core:project_teams', pk=project_pk)


    if not project.user_can_join_team(request.user):
        messages.error(request, 'Вы уже участвуете в другой команде этого проекта')
        return redirect('core:project_teams', pk=project_pk)

    if request.method == 'POST':
        form = CreateTeamForm(request.POST)
        if form.is_valid():
            team = models.Team(
                team_name=form.cleaned_data['team_name'],
                team_info=form.cleaned_data['team_info'],
                team_lfg_message=form.cleaned_data['team_lfg_message'],
                is_looking_for_group=form.cleaned_data['is_looking_for_group'],
                team_captain=request.user
            )
            team.save()

            # Привязываем команду к проекту и добавляем создателя
            project.project_teams.add(team)
            team.team_members.add(request.user)

            messages.success(request, f'Команда "{team.team_name}" успешно создана!')
            return HttpResponseRedirect(reverse('core:project_teams', args=[project_pk]))
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме')
    else:
        form = CreateTeamForm()

    context = {
        'form': form,
        'project': project,
        'project_pk': project_pk
    }
    return render(request, 'core/team_form.html', context)


#view checking if user is in the team, so we can choose, if we should show team chat or additional info
@check_project_editable
@login_required
def team_detailed_view(request, pk, team_pk):
    """Детальная страница команды"""
    project = get_object_or_404(Project, pk=pk)
    team = get_object_or_404(Team, pk=team_pk)

    # Проверяем права доступа
    is_author = request.user in project.project_authors.all()
    is_participant = request.user in project.project_participants.all()
    is_user_in_project = is_author or is_participant

    if not is_user_in_project:
        messages.error(request, 'У вас нет доступа к этой команде')
        return redirect('core:project_detail', pk=project.id)
    print(request.user.id)
    # Статус пользователя в команде
    is_in_team = team.team_members.filter(id=request.user.id).exists()
    is_captain = request.user == team.team_captain
    team_application = models.TeamEntry.objects.filter(user=request.user, team=team).first()

    # Заявки на вступление (для капитана)
    pending_applications = []
    if is_captain:
        pending_applications = models.TeamEntry.objects.filter(
            team=team,
            status='pen'
        ).select_related('user')
    can_join_teams = models.Project.user_can_join_team(self=project, user=request.user, team=team)

    context = {
        'can_join_teams': can_join_teams,
        'project': project,
        'team': team,
        'is_in_team': is_in_team,
        'is_captain': is_captain,
        'is_author': is_author,
        'team_application': team_application,
        'pending_applications': pending_applications,
        'max_team_size': project.maximum_members_in_team,
    }

    return render(request, 'core/team_detail/index.html', context)

@check_project_editable
@login_required
def edit_team_view(request, project_pk, team_pk):
    """Редактирование команды"""
    team = get_object_or_404(Team, pk=team_pk)
    project = get_object_or_404(Project, pk=project_pk)

    # Проверка прав: только капитан или автор проекта
    if request.user != team.team_captain and request.user not in project.project_authors.all():
        messages.error(request, 'У вас нет прав для редактирования этой команды')
        return redirect('core:team_detailed', pk=project_pk, team_pk=team_pk)

    if request.method == 'POST':
        form = CreateTeamForm(request.POST, instance=team)
        if form.is_valid():
            form.save()
            messages.success(request, 'Команда успешно обновлена')
            return redirect('core:team_detailed', pk=project_pk, team_pk=team_pk)
    else:
        form = CreateTeamForm(instance=team)

    context = {
        'form': form,
        'project': project,
        'team': team,
        'project_pk': project_pk,
        'is_editing': True
    }
    return render(request, 'core/team_form.html', context)

@check_project_editable
@login_required
@require_POST
def delete_team_view(request, project_pk, team_pk):
    """Удаление команды"""
    team = get_object_or_404(Team, pk=team_pk)
    project = get_object_or_404(Project, pk=project_pk)

    # Проверка прав: только капитан или автор проекта
    if request.user != team.team_captain and request.user not in project.project_authors.all():
        messages.error(request, 'У вас нет прав для удаления этой команды')
        return redirect('core:team_detailed', pk=project_pk, team_pk=team_pk)

    team_name = team.team_name

    # Удаляем все заявки в команду
    models.TeamEntry.objects.filter(team=team).delete()

    # Удаляем команду
    team.delete()

    messages.success(request, f'Команда "{team_name}" была удалена')
    return redirect('core:project_teams', pk=project_pk)

@check_project_editable
@login_required
def manage_team_members_view(request, project_pk, team_pk):
    """Управление участниками команды"""
    team = get_object_or_404(models.Team, pk=team_pk)
    project = get_object_or_404(models.Project, pk=project_pk)

    # Проверка прав: только капитан или автор проекта
    if request.user != team.team_captain and request.user not in project.project_authors.all():
        messages.error(request, 'У вас нет прав для управления участниками этой команды')
        return redirect('core:team_detailed', pk=project_pk, team_pk=team_pk)

    # Получаем всех участников кроме капитана
    team_members = team.team_members.exclude(id=team.team_captain.id).order_by('first_name', 'last_name')

    # Добавляем пагинацию
    paginator = Paginator(team_members, 15)  # 15 участников на страницу
    page_number = request.GET.get('page')
    team_members = paginator.get_page(page_number)

    context = {
        'team': team,
        'project': project,
        'team_members': team_members,
        'is_captain': request.user == team.team_captain,
        'is_author': request.user in project.project_authors.all()
    }

    return render(request, 'core/manage_team_members.html', context)

@check_project_editable
@login_required
@require_POST
def remove_team_member_view(request, project_pk, team_pk, user_id):
    """Исключение участника из команды"""
    team = get_object_or_404(Team, pk=team_pk)
    project = get_object_or_404(Project, pk=project_pk)
    member = get_object_or_404(CustomUser, pk=user_id)

    # Проверка прав: только капитан или автор проекта
    if request.user != team.team_captain and request.user not in project.project_authors.all():
        messages.error(request, 'У вас нет прав для исключения участников')
        return redirect('core:team_detailed', pk=project_pk, team_pk=team_pk)

    # Нельзя исключить капитана
    if member == team.team_captain:
        messages.error(request, 'Нельзя исключить капитана команды')
        return redirect('core:manage_team_members', project_pk=project_pk, team_pk=team_pk)

    # Проверяем, что пользователь действительно в команде
    if member not in team.team_members.all():
        messages.error(request, 'Пользователь не состоит в этой команде')
        return redirect('core:manage_team_members', project_pk=project_pk, team_pk=team_pk)

    # Исключаем участника
    team.team_members.remove(member)

    # Удаляем связанные заявки
    models.TeamEntry.objects.filter(team=team, user=member).delete()

    messages.success(request, f'Участник {member.get_full_name() or member.username} исключен из команды')
    return redirect('core:manage_team_members', project_pk=project_pk, team_pk=team_pk)


@check_project_editable
@login_required
def join_team_view(request):
    if request.method == 'POST' and request.user.is_authenticated:
        team = get_object_or_404(Team, pk=request.POST['team_pk'])

        # Находим проект команды
        project = Project.objects.filter(project_teams=team).first()
        if not project:
            messages.error(request, 'Команда не привязана к проекту')
            return redirect('core:project_list')

        # Проверяем, может ли пользователь вступить в команду
        if not project.user_can_join_team(request.user, team):
            if request.user in project.project_authors.all():
                messages.error(request, 'Произошла ошибка при проверке прав')
            else:
                messages.error(request, 'Вы уже участвуете в другой команде этого проекта')
            return redirect('core:project_teams', pk=project.id)

        # Проверяем, что пользователь еще не подавал заявку
        if not models.TeamEntry.objects.filter(team=team, user=request.user).exists():
            team_entry = models.TeamEntry(team=team, user=request.user)
            team_entry.save()
            messages.success(request, f'Заявка на вступление в команду "{team.team_name}" отправлена!')
        else:
            messages.info(request, 'Вы уже подавали заявку на вступление в эту команду')

    # Редирект обратно к командам проекта
    team_pk = request.POST.get('team_pk')
    if team_pk:
        team = get_object_or_404(Team, pk=team_pk)
        project = Project.objects.filter(project_teams=team).first()
        if project:
            return redirect('core:project_teams', pk=project.id)

    return redirect('core:project_list')


def my_profile_view(request):
    user = models.CustomUser.objects.filter(username=request.user)
    
    last_name ="jh"
    first_name="lkj"
    if request.user.is_authenticated:
        
        username =user.username
        last_name = user.last_name
        first_name = user.first_name
    else:
        raise PermissionDenied()

    return render(request, 'core/my_profile/index.html')
def my_profile_change_view(request):
    return render(request,'core/my_profile_change.html')

def finish_project_view(request, pk):
    is_user_in_project = None
    teams = None
    project = get_object_or_404(Project, pk=pk)
    if project.project_authors.contains(request.user) or project.project_participants.contains(request.user):
        is_user_in_project = True  # TODO: prorably better to just fill the variable
        teams = project.project_teams.all()

    return render(request, 'core/project_finish.html',
                  {'project': project, 'is_user_in_project': is_user_in_project, 'project_teams': teams})

def load_skills(request):
    direction_id = request.GET.get('direction_id')
    direction = Direction.objects.filter(pk=direction_id).first()
    skills = Skill.objects.filter(direction=direction)
    skills_dict = {skill.pk: skill.skill_name for skill in skills}
    print(skills_dict)
    return JsonResponse(skills_dict)

@check_project_editable
@login_required
def my_work_card_view(request, project_pk, team_pk):
    """Создание/редактирование карточки работы участника"""
    project = get_object_or_404(Project, pk=project_pk)
    team = get_object_or_404(Team, pk=team_pk)

    if not project.project_participants.filter(pk=request.user.pk).exists():
        messages.error(request, 'Вы не являетесь участником этого проекта')
        return redirect('core:project_detail', pk=project_pk)

    if request.user not in team.team_members.all():
        messages.error(request, 'Вы не являетесь участником этой команды')
        return redirect('core:project_detail', pk=project_pk)

    if project.project_status not in ['active_work', 'evaluation']:
        messages.error(request,
                       'Карточки работы можно создавать только в статусе "Активная работа" или "Подведение итогов"')
        return redirect('core:project_detail', pk=project_pk)

    # Получаем или создаем карточку
    work_card, created = ProjectWorkCard.objects.get_or_create(
        project=project,
        team=team,
        user=request.user
    )

    if request.method == 'POST':
        form = ProjectWorkCardForm(request.POST, request.FILES, instance=work_card)
        if form.is_valid():
            form.save()
            messages.success(request, 'Карточка работы успешно сохранена!')
            return redirect('core:my_work_card', project_pk=project.pk, team_pk=team.pk)
    else:
        form = ProjectWorkCardForm(instance=work_card)

    context = {
        'form': form,
        'project': project,
        'team': team,
        'work_card': work_card,
        'is_new': created
    }

    return render(request, 'core/my_work_card.html', context)

@check_project_editable
@login_required
def delete_work_card_view(request, project_pk, team_pk):
    """Удаление карточки работы"""
    project = get_object_or_404(Project, pk=project_pk)
    team = get_object_or_404(Team, pk=team_pk)
    work_card = get_object_or_404(ProjectWorkCard, project=project, team=team, user=request.user)

    if request.method == 'POST':
        work_card.delete()
        messages.success(request, 'Карточка работы удалена')
        return redirect('core:project_detail', pk=project_pk)

    context = {
        'work_card': work_card,
        'project': project,
        'team': team
    }

    return render(request, 'core/confirm_delete_work_card.html', context)

@check_project_editable
@login_required
def project_work_cards_list(request, project_pk):
    """Просмотр всех карточек работ для авторов проекта"""
    project = get_object_or_404(Project, pk=project_pk)

    # Проверяем права доступа
    if not project.project_authors.filter(pk=request.user.pk).exists():
        messages.error(request, 'Только авторы проекта могут просматривать работы участников')
        return redirect('core:project_detail', pk=project_pk)

    # Получаем все карточки работ
    work_cards = ProjectWorkCard.objects.filter(project=project).select_related(
        'user', 'team', 'result'
    ).order_by('team__team_name', 'user__first_name', 'user__last_name')

    # Поиск и фильтрация
    search_query = request.GET.get('search')
    team_filter = request.GET.get('team')
    status_filter = request.GET.get('status')

    if search_query:
        work_cards = work_cards.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(short_description__icontains=search_query)
        )

    if team_filter:
        work_cards = work_cards.filter(team_id=team_filter)

    if status_filter == 'evaluated':
        work_cards = work_cards.filter(result__isnull=False)
    elif status_filter == 'not_evaluated':
        work_cards = work_cards.filter(result__isnull=True)

    # Пагинация
    paginator = Paginator(work_cards, 15)
    page_number = request.GET.get('page')
    work_cards = paginator.get_page(page_number)

    # Получаем команды для фильтра
    teams = project.project_teams.all()

    context = {
        'project': project,
        'work_cards': work_cards,
        'teams': teams,
        'search_query': search_query,
        'team_filter': team_filter,
        'status_filter': status_filter
    }

    return render(request, 'core/project_work_cards_list.html', context)

@check_project_editable
@login_required
def work_card_detail_view(request, card_id):
    """Детальный просмотр карточки работы"""
    work_card = get_object_or_404(ProjectWorkCard, pk=card_id)
    project = work_card.project

    if not (work_card.user == request.user or
            project.project_authors.filter(pk=request.user.pk).exists()):
        messages.error(request, 'У вас нет прав для просмотра этой карточки')
        return redirect('core:project_detail', pk=project.pk)

    context = {
        'work_card': work_card,
        'project': project,
        'can_edit': work_card.user == request.user,
        'can_evaluate': project.project_authors.filter(pk=request.user.pk).exists()
    }

    return render(request, 'core/work_card_detail.html', context)

@check_project_editable
@login_required
def evaluate_work_card(request, card_id):
    """Оценка карточки работы участника"""
    work_card = get_object_or_404(ProjectWorkCard, pk=card_id)
    project = work_card.project

    if not project.project_authors.filter(pk=request.user.pk).exists():
        messages.error(request, 'Только авторы проекта могут выставлять оценки')
        return redirect('core:project_detail', pk=project.pk)

    if project.project_status not in ['active_work', 'evaluation']:
        messages.error(request, 'Оценки можно выставлять только в статусе "Активная работа" или "Подведение итогов"')
        return redirect('core:project_detail', pk=project.pk)

    try:
        evaluation_settings = project.evaluation_settings
    except ProjectEvaluationSettings.DoesNotExist:
        messages.error(request, 'Настройки оценивания для проекта не настроены')
        return redirect('core:project_work_cards_list', project_pk=project.pk)

    # Получаем или создаем результат
    result, created = ProjectResult.objects.get_or_create(
        project=project,
        user=work_card.user,
        defaults={
            'work_card': work_card,
            'users_team': work_card.team.team_name if work_card.team else '',
            'created_by': request.user
        }
    )

    if request.method == 'POST':
        form = ProjectEvaluationForm(request.POST, instance=result, evaluation_settings=evaluation_settings)
        if form.is_valid():
            result = form.save(commit=False)
            result.created_by = request.user
            result.save()
            messages.success(request, f'Оценка для {work_card.user.get_name()} успешно сохранена!')
            return redirect('core:project_work_cards_list', project_pk=project.pk)
    else:
        form = ProjectEvaluationForm(instance=result, evaluation_settings=evaluation_settings)

    context = {
        'work_card': work_card,
        'project': project,
        'form': form,
        'evaluation_settings': evaluation_settings,
        'result': result,
        'is_new': created
    }

    return render(request, 'core/evaluate_work_card.html', context)

@check_project_editable
@login_required
def submit_project_for_verification(request, project_pk):
    """Отправка всех результатов проекта на верификацию"""
    project = get_object_or_404(Project, pk=project_pk)

    if not project.project_authors.filter(pk=request.user.pk).exists():
        messages.error(request, 'Только авторы проекта могут отправлять результаты на верификацию')
        return redirect('core:project_detail', pk=project_pk)

    if project.project_status != 'evaluation':
        messages.error(request, 'Отправить можно только в статусе "Подведение итогов"')
        return redirect('core:project_detail', pk=project_pk)

    if hasattr(project, 'verification_request'):
        messages.warning(request, 'Заявка уже подана')
        return redirect('core:project_detail', pk=project_pk)

    results = ProjectResult.objects.filter(project=project)
    if not results.exists():
        messages.error(request, 'Нет результатов для отправки')
        return redirect('core:project_detail', pk=project_pk)

    if request.method == 'POST':
        # Создаем заявку
        ProjectVerificationRequest.objects.create(
            project=project,
            requested_by=request.user
        )

        # Меняем статус всех результатов на "На рассмотрении"
        results.update(verification_status='submitted')

        messages.success(request, 'Результаты отправлены на верификацию!')
        return redirect('core:project_detail', pk=project_pk)

    context = {
        'project': project,
        'results': results,
        'results_count': results.count()
    }

    return render(request, 'core/submit_verification.html', context)


@user_passes_test(lambda u: u.groups.filter(name='Модератор').exists())
def moderator_verification_panel(request):
    """Простая панель верификации для модераторов"""

    # Получаем заявки на рассмотрении
    pending_requests = ProjectVerificationRequest.objects.filter(
        status='pending'
    ).select_related('project', 'requested_by').order_by('-created_at')

    context = {
        'pending_requests': pending_requests
    }

    return render(request, 'core/moderator_panel.html', context)


@user_passes_test(lambda u: u.is_staff)
def verify_project_results(request, verification_id):
    """Верификация результатов проекта"""
    verification_request = get_object_or_404(ProjectVerificationRequest, pk=verification_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        moderator_comment = request.POST.get('moderator_comment', '')

        if action == 'approve':
            # Одобряем все результаты
            ProjectResult.objects.filter(project=verification_request.project).update(
                verification_status='verified',
                is_visible_to_user=True,
                verified_by=request.user,
                verified_at=timezone.now()
            )

            verification_request.status = 'approved'
            verification_request.moderator = request.user
            verification_request.reviewed_at = timezone.now()
            verification_request.moderator_comment = moderator_comment
            verification_request.save()

            # Меняем статус проекта на завершенный
            verification_request.project.project_status = 'fin'
            verification_request.project.save()

            messages.success(request, f'Проект "{verification_request.project.project_name}" верифицирован и завершен!')

        elif action == 'reject':
            # Отклоняем заявку
            ProjectResult.objects.filter(project=verification_request.project).update(
                verification_status='rejected'
            )

            verification_request.status = 'rejected'
            verification_request.moderator = request.user
            verification_request.reviewed_at = timezone.now()
            verification_request.moderator_comment = moderator_comment
            verification_request.save()

            messages.success(request,
                             f'Заявка на верификацию проекта "{verification_request.project.project_name}" отклонена')

        return redirect('core:moderator_verification_panel')

    # Получаем результаты проекта
    results = ProjectResult.objects.filter(
        project=verification_request.project
    ).select_related('user', 'work_card')

    context = {
        'verification_request': verification_request,
        'results': results
    }

    return render(request, 'core/verify_project.html', context)


@login_required
def my_project_results(request):
    """Страница результатов пользователя в проектах"""
    # Получаем только верифицированные и видимые результаты
    results = ProjectResult.objects.filter(
        user=request.user,
        verification_status='verified',
        is_visible_to_user=True
    ).select_related('project', 'work_card', 'verified_by').order_by('-verified_at')

    context = {
        'results': results,
        'total_projects': results.count()
    }

    return render(request, 'core/my_project_results.html', context)


def is_moderator(user):
    """Проверка, является ли пользователь модератором"""
    return user.groups.filter(permissions="Модератор").exists()


@user_passes_test(lambda u: u.is_staff)
def moderator_verification_panel(request):
    """Панель верификации для модераторов с фильтрацией и поиском"""

    verification_requests = ProjectVerificationRequest.objects.select_related(
        'project', 'requested_by', 'moderator'
    ).order_by('-created_at')

    status_filter = request.GET.get('status', 'pending')
    if status_filter and status_filter != 'all':
        verification_requests = verification_requests.filter(status=status_filter)

    search_query = request.GET.get('search')
    if search_query:
        verification_requests = verification_requests.filter(
            Q(project__project_name__icontains=search_query) |
            Q(requested_by__first_name__icontains=search_query) |
            Q(requested_by__last_name__icontains=search_query) |
            Q(requested_by__username__icontains=search_query)
        )

    # Аннотации для статистики
    verification_requests = verification_requests.annotate(
        total_results=Count('project__projectresult'),
        verified_results=Count('project__projectresult',
        filter=Q(project__projectresult__verification_status='verified'))
    )

    # Пагинация
    paginator = Paginator(verification_requests, 10)
    page_number = request.GET.get('page')
    verification_requests = paginator.get_page(page_number)

    # Статистика для дашборда
    stats = {
        'pending_count': ProjectVerificationRequest.objects.filter(status='pending').count(),
        'approved_count': ProjectVerificationRequest.objects.filter(status='approved').count(),
        'rejected_count': ProjectVerificationRequest.objects.filter(status='rejected').count(),
        'total_count': ProjectVerificationRequest.objects.count(),
    }

    context = {
        'verification_requests': verification_requests,
        'status_filter': status_filter,
        'search_query': search_query,
        'stats': stats
    }

    return render(request, 'core/moderator_verification_panel/index.html', context)


@user_passes_test(is_moderator)
def verification_detail_view(request, verification_id):
    """Детальный просмотр заявки на верификацию"""

    verification_request = get_object_or_404(
        ProjectVerificationRequest.objects.select_related(
            'project', 'requested_by', 'moderator'
        ),
        pk=verification_id
    )

    results = ProjectResult.objects.filter(
        project=verification_request.project
    ).select_related('user', 'work_card', 'created_by', 'verified_by').order_by(
        'user__first_name', 'user__last_name'
    )

    results_stats = {
        'total': results.count(),
        'draft': results.filter(verification_status='draft').count(),
        'submitted': results.filter(verification_status='submitted').count(),
        'verified': results.filter(verification_status='verified').count(),
        'rejected': results.filter(verification_status='rejected').count(),
    }

    context = {
        'verification_request': verification_request,
        'results': results,
        'results_stats': results_stats,
        'project': verification_request.project
    }

    return render(request, 'core/verification_detail.html', context)


@user_passes_test(is_moderator)
def process_verification_request(request, verification_id):
    """Обработка заявки на верификацию (одобрение/отклонение)"""

    verification_request = get_object_or_404(ProjectVerificationRequest, pk=verification_id)

    if verification_request.status != 'pending':
        messages.error(request, 'Эта заявка уже была рассмотрена')
        return redirect('core:verification_detail', verification_id=verification_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        moderator_comment = request.POST.get('moderator_comment', '')

        if action == 'approve':
            ProjectResult.objects.filter(
                project=verification_request.project
            ).update(
                verification_status='verified',
                is_visible_to_user=True,
                verified_by=request.user,
                verified_at=timezone.now()
            )

            verification_request.status = 'approved'
            verification_request.moderator = request.user
            verification_request.reviewed_at = timezone.now()
            verification_request.moderator_comment = moderator_comment
            verification_request.save()

            # Меняем статус проекта на завершенный
            verification_request.project.project_status = 'fin'
            verification_request.project.save()

            messages.success(
                request,
                f'Проект "{verification_request.project.project_name}" успешно верифицирован и завершен!'
            )

        elif action == 'reject':
            # Отклоняем все результаты
            ProjectResult.objects.filter(
                project=verification_request.project
            ).update(
                verification_status='rejected'
            )

            # Обновляем заявку
            verification_request.status = 'rejected'
            verification_request.moderator = request.user
            verification_request.reviewed_at = timezone.now()
            verification_request.moderator_comment = moderator_comment
            verification_request.save()

            messages.success(
                request,
                f'Заявка на верификацию проекта "{verification_request.project.project_name}" отклонена'
            )

        return redirect('core:moderator_verification_panel')

    context = {
        'verification_request': verification_request
    }

    return render(request, 'core/process_verification.html', context)


@user_passes_test(is_moderator)
def verify_individual_result(request, verification_id, result_id):
    """Верификация отдельного результата участника"""

    verification_request = get_object_or_404(ProjectVerificationRequest, pk=verification_id)
    result = get_object_or_404(
        ProjectResult,
        pk=result_id,
        project=verification_request.project
    )

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'verify':
            result.verification_status = 'verified'
            result.is_visible_to_user = True
            result.verified_by = request.user
            result.verified_at = timezone.now()
            result.save()

            messages.success(
                request,
                f'Результат участника {result.user.get_name()} верифицирован'
            )

        elif action == 'reject':
            result.verification_status = 'rejected'
            result.is_visible_to_user = False
            result.verified_by = None
            result.verified_at = None
            result.save()

            messages.success(
                request,
                f'Результат участника {result.user.get_name()} отклонен'
            )

        return redirect('core:verification_detail', verification_id=verification_id)

    context = {
        'verification_request': verification_request,
        'result': result
    }

    return render(request, 'core/verify_individual_result.html', context)


def public_project_results(request, project_pk):
    """Публичный просмотр результатов завершенного проекта"""
    project = get_object_or_404(Project, pk=project_pk)

    # Проверяем, что проект завершен
    if project.project_status != 'fin':
        messages.error(request, 'Результаты доступны только для завершенных проектов')
        return redirect('core:project_detail', pk=project_pk)

    # Получаем только верифицированные и видимые результаты
    results = ProjectResult.objects.filter(
        project=project,
        verification_status='verified',
        is_visible_to_user=True
    ).select_related('user', 'work_card', 'verified_by').order_by(
        'user__first_name', 'user__last_name'
    )

    # Поиск и фильтрация
    search_query = request.GET.get('search')
    team_filter = request.GET.get('team')

    if search_query:
        results = results.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(users_team__icontains=search_query)
        )

    if team_filter:
        results = results.filter(users_team=team_filter)

    # Получаем команды для фильтра
    teams = results.values_list('users_team', flat=True).distinct().exclude(users_team='')

    # Пагинация
    paginator = Paginator(results, 20)
    page_number = request.GET.get('page')
    results = paginator.get_page(page_number)

    # Простая статистика
    stats = {
        'total_participants': ProjectResult.objects.filter(
            project=project,
            verification_status='verified',
            is_visible_to_user=True
        ).count(),
    }

    context = {
        'project': project,
        'results': results,
        'teams': teams,
        'search_query': search_query,
        'team_filter': team_filter,
        'stats': stats
    }

    return render(request, 'core/public_project_results.html', context)


