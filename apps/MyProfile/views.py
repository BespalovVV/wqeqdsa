from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, Http404
from django.shortcuts import redirect
from django.contrib import messages
from django.conf import settings
import os
import mimetypes
from .models import Profile
from apps.UserSystem.models import CustomUser
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from apps.core.models import Project

from .forms import ProfileForm


@login_required
def create_profile(request):
    if Profile.objects.filter(user_id=request.user.id).exists():
        return redirect('MyProfile:get_profile')
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES)  # Добавили request.FILES
        print(request.POST)
        print(form.errors)
        if form.is_valid():
            profile = form.save()
            profile.user_id = request.user.id
            profile.save()
            return redirect('MyProfile:get_profile')
        else:
            errors = form.errors
            for field, error in errors.items():
                print(f"Ошибка в поле {field}: {error}")
    else:
        form = ProfileForm()

    return render(request, 'MyProfile/create_profile.html', {'form': form})


@login_required
def get_profile(request):
    try:
        user_profile = Profile.objects.get(user=request.user)
    except Profile.DoesNotExist:
        return redirect('MyProfile:create_profile')
    projects = Project.objects.filter(Q(project_authors=request.user.id) | Q(project_participants=request.user.id))

    ctx = {'first_name': user_profile.firstname,
           'last_name': user_profile.lastname,
           'sername': user_profile.sername,
           'birth_date': user_profile.birth_date,
           'email': user_profile.user.email,
           'resume_file': user_profile.resume_file,  # заменили skills на resume_file
           'extrainfo': user_profile.extrainfo,
           'contact_info': user_profile.contact_info,
           'direction': user_profile.direction,
           'graduate_date': user_profile.graduate_date,
           'status_id': str(user_profile.status_id),
           'photo': user_profile.photo,
           'job_title': user_profile.job_title,
           'department': user_profile.department,
           'company_title': user_profile.company_title,
           'company_info': user_profile.company_info,
           'company_links': user_profile.company_links,
           'links': user_profile.links,
           'profile_id': user_profile.id,  # добавили id профиля для ссылки на резюме
           'project_list': projects
           }
    print(ctx)
    if user_profile is None:
        raise PermissionDenied()
    return render(request, 'MyProfile/main_profile.html', context=ctx)

@login_required
def view_resume(request, profile_id):
    try:
        profile = Profile.objects.get(id=profile_id)
        if profile.resume_file:
            file_path = profile.resume_file.path
            if os.path.exists(file_path):
                with open(file_path, 'rb') as fh:
                    content_type, _ = mimetypes.guess_type(file_path)
                    response = HttpResponse(fh.read(), content_type=content_type)
                    response['Content-Disposition'] = f'inline; filename="{os.path.basename(file_path)}"'
                    return response
            else:
                raise Http404("Файл не найден")
        else:
            raise Http404("Резюме не загружено")
    except Profile.DoesNotExist:
        raise Http404("Профиль не найден")




@login_required
def delete_profile(request):
    user_profile = Profile.objects.get(user=request.user)
    user_profile.delete()
    return redirect('/news')


@login_required
def update_profile(request):
    profile = get_object_or_404(Profile, user=request.user)
    print(profile.birth_date)
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)  # Добавили request.FILES
        print(request.POST)
        print(form.errors)
        if form.is_valid():
            form.save()
            return redirect('MyProfile:get_profile')
        else:
            # Получаем ошибки валидации
            errors = form.errors
            for field, error in errors.items():
                print(f"Ошибка в поле {field}: {error}")
    else:
        form = ProfileForm(instance=profile)

    return render(request, 'MyProfile/update_profile.html', {'form': form, 'profile': profile})


@login_required
def view_user_profile(request, user_id):
    """Просмотр профиля другого пользователя"""
    user = get_object_or_404(CustomUser, id=user_id)

    if user == request.user:
        return redirect('MyProfile:get_profile')

    try:
        user_profile = Profile.objects.get(user=user)
    except Profile.DoesNotExist:
        return render(request, 'MyProfile/profile_not_found.html', {'username': user.username})

    projects = Project.objects.filter(Q(project_authors=user.id) | Q(project_participants=user.id))

    ctx = {
        'first_name': user_profile.firstname,
        'last_name': user_profile.lastname,
        'sername': user_profile.sername,
        'birth_date': user_profile.birth_date,
        'email': user_profile.user.email,
        'resume_file': user_profile.resume_file,
        'extrainfo': user_profile.extrainfo,
        'contact_info': user_profile.contact_info,
        'direction': user_profile.direction,
        'graduate_date': user_profile.graduate_date,
        'status_id': str(user_profile.status_id),
        'photo': user_profile.photo,
        'job_title': user_profile.job_title,
        'department': user_profile.department,
        'company_title': user_profile.company_title,
        'company_info': user_profile.company_info,
        'company_links': user_profile.company_links,
        'links': user_profile.links,
        'profile_id': user_profile.id,
        'project_list': projects,
        'is_own_profile': False,  # Флаг для определения чужого профиля
        'profile_owner': user  # Владелец профиля
    }

    return render(request, 'MyProfile/view_user_profile.html', context=ctx)