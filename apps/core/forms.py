import datetime
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from django import forms
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
# Create your forms here.
from django.core.exceptions import ValidationError
from django.forms import ModelForm, DateInput, Textarea

from apps.UserSystem.models import CustomUser
from apps.core.models import Project, Team, Direction, EventType, Skill, ProjectEvaluationSettings, ProjectResult, \
    ProjectWorkCard
from taggit.forms import TagWidget
import datetime

class NewUserForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = CustomUser
        fields = ("username", "email", "password1", "password2")


    def clean_username(self):
        username = self.cleaned_data['username']

        if CustomUser.objects.filter(username=username).exists():
            raise forms.ValidationError("Это имя пользователя уже занято.")

        return username

    def clean_email(self):
        email = self.cleaned_data['email']

        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError("Аккаунт с данной почтой уже существует.")

        return email

    def clean_password1(self):
        password1 = self.cleaned_data['password1']
        if password1:
            try:
                validate_password(password1)
            except ValidationError as e:
                raise forms.ValidationError(e.messages)
        return password1


    def save(self, commit=True):
        user = super(NewUserForm, self).save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user


class CustomAuthenticationForm(AuthenticationForm):
    error_messages = {
        'invalid_login': (
            "Пожалуйста, введите правильные имя пользователя и пароль. "
            "Оба поля могут быть чувствительны к регистру."
        ),
        'inactive': ("Ваш аккаунт ожидает подтверждения модератором. Пожалуйста, ожидайте активации."),
    }

    def clean(self):
        print("Кастомная форма вызвана!")
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')

        if username is not None and password:
            try:
                user = CustomUser.objects.get(username=username)
                if user.check_password(password):
                    if not user.is_active:
                        raise forms.ValidationError(
                            self.error_messages['inactive'],
                            code='inactive',
                        )
                    self.user_cache = user
                else:
                    raise forms.ValidationError(
                        self.error_messages['invalid_login'],
                        code='invalid_login',
                        params={'username': self.username_field.verbose_name},
                    )
            except CustomUser.DoesNotExist:
                raise forms.ValidationError(
                    self.error_messages['invalid_login'],
                    code='invalid_login',
                    params={'username': self.username_field.verbose_name},
                )

        return self.cleaned_data


class ProjectEvaluationForm(forms.Form):
    """Форма для настройки оценивания проекта"""

    # Типы оценивания
    use_score_evaluation = forms.BooleanField(
        required=False,
        label="Балльная оценка",
        help_text="Участники будут оцениваться баллами"
    )
    use_text_evaluation = forms.BooleanField(
        required=False,
        label="Текстовая оценка",
        help_text="Участники будут получать текстовые достижения"
    )
    use_comment_evaluation = forms.BooleanField(
        required=False,
        label="Оценка комментарием",
        help_text="Участники будут получать развернутые комментарии/рецензии"
    )

    # Настройки балльной оценки
    score_type = forms.ChoiceField(
        choices=[
            ('range', 'Диапазон чисел (например: от 0 до 100)'),
            ('list', 'Список чисел (например: 2,3,4,5)')
        ],
        required=False,
        label="Тип балльной оценки",
        widget=forms.RadioSelect
    )
    score_min = forms.IntegerField(
        required=False,
        label="Минимальный балл",
        widget=forms.NumberInput(attrs={'placeholder': 'Например: 0'})
    )
    score_max = forms.IntegerField(
        required=False,
        label="Максимальный балл",
        widget=forms.NumberInput(attrs={'placeholder': 'Например: 100'})
    )
    score_list = forms.CharField(
        required=False,
        label="Список баллов",
        widget=forms.TextInput(attrs={'placeholder': 'Например: 2,3,4,5'}),
        help_text="Введите числа через запятую"
    )

    # Настройки текстовой оценки
    text_options = forms.CharField(
        required=False,
        label="Варианты достижений",
        widget=forms.TextInput(attrs={'placeholder': 'Например: Участник,Призер,Победитель'}),
        help_text="Введите варианты через запятую"
    )

    def clean(self):
        cleaned_data = super().clean()

        use_score = cleaned_data.get('use_score_evaluation')
        use_text = cleaned_data.get('use_text_evaluation')
        use_comment = cleaned_data.get('use_comment_evaluation')

        # Проверяем, что выбран хотя бы один тип оценивания
        if not any([use_score, use_text, use_comment]):
            raise ValidationError('Необходимо выбрать хотя бы один тип оценивания')

        # Валидация балльной оценки
        if use_score:
            score_type = cleaned_data.get('score_type')
            if not score_type:
                raise ValidationError('Необходимо выбрать тип балльной оценки')

            if score_type == 'range':
                score_min = cleaned_data.get('score_min')
                score_max = cleaned_data.get('score_max')
                if score_min is None or score_max is None:
                    raise ValidationError('Для диапазона необходимо указать минимальный и максимальный балл')
                if score_min >= score_max:
                    raise ValidationError('Минимальный балл должен быть меньше максимального')

            elif score_type == 'list':
                score_list = cleaned_data.get('score_list')
                if not score_list:
                    raise ValidationError('Необходимо указать список баллов')
                try:
                    scores = [int(x.strip()) for x in score_list.split(',') if x.strip()]
                    if len(scores) < 2:
                        raise ValidationError('Список должен содержать минимум 2 балла')
                    cleaned_data['score_list'] = ','.join(map(str, sorted(set(scores))))
                except ValueError:
                    raise ValidationError('Список баллов должен содержать только числа через запятую')

        # Валидация текстовой оценки
        if use_text:
            text_options = cleaned_data.get('text_options')
            if not text_options:
                raise ValidationError('Необходимо указать варианты текстовой оценки')
            options = [opt.strip() for opt in text_options.split(',') if opt.strip()]
            if len(options) < 2:
                raise ValidationError('Необходимо указать минимум 2 варианта текстовой оценки')
            cleaned_data['text_options'] = ','.join(options)

        return cleaned_data


class CreateProjectForm(ModelForm):
    """Основная форма создания проекта"""

    project_start = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local',
            'class': 'form-control'
        }),
        label="Начало проекта"
    )
    project_end = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local',
            'class': 'form-control'
        }),
        label="Конец проекта"
    )

    class Meta:
        model = Project
        fields = [
            'project_name',
            'project_info',
            'event_type',
            'direction_type',
            'project_skills',
            'project_start',
            'project_end',
            'team_creation_mode',
            'maximum_members_in_team'
        ]
        labels = {
            'project_name': 'Название проекта',
            'project_info': 'Информация о проекте',
            'event_type': 'Тип проекта',
            'direction_type': 'Название направления',
            'project_skills': 'Навыки мероприятия',
            'project_start': 'Начало проекта',
            'project_end': 'Конец проекта',
            'team_creation_mode': 'Режим создания команд',
            'maximum_members_in_team': 'Максимальное количество участников в команде'
        }
        widgets = {
            'project_info': forms.Textarea(attrs={'rows': 10, 'cols': 40}),
            'project_skills': TagWidget(attrs={
                'class': 'form-control',
                'placeholder': 'Введите навыки через запятую (например: Python, Django, JavaScript)'
            }),
            'team_creation_mode': forms.RadioSelect(),
        }
        help_texts = {
            'project_skills': 'Введите навыки через запятую. Например: Python, Django, JavaScript, HTML, CSS',
            'team_creation_mode': 'Выберите, кто будет создавать команды в вашем проекте'
        }

    def __init__(self, *args, **kwargs):
        super(CreateProjectForm, self).__init__(*args, **kwargs)
        self.fields['direction_type'].queryset = Direction.objects.all()

    def clean_project_end(self):
        data = self.cleaned_data['project_end']

        if data.date() < datetime.date.today():
            raise ValidationError('Время конца не может быть в прошлом')

        project_start = self.cleaned_data.get('project_start')
        if project_start:
            if project_start >= data:
                raise ValidationError(
                    'Время конца проекта должно быть позже времени начала'
                )

        return data

    def clean_project_start(self):
        data = self.cleaned_data['project_start']
        if data.date() < datetime.date.today():
            raise ValidationError('Время начала не может быть в прошлом')
        return data


class ProjectResultForm(forms.ModelForm):
    """Форма для выставления результата участнику проекта"""

    class Meta:
        model = ProjectResult
        fields = ['user', 'score_value', 'text_value', 'comment_value', 'users_team']
        labels = {
            'user': 'Участник',
            'score_value': 'Балл',
            'text_value': 'Достижение',
            'comment_value': 'Комментарий',
            'users_team': 'Команда'
        }
        widgets = {
            'comment_value': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        self.project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)

        if self.project:
            # Ограничиваем участников только участниками проекта
            self.fields['user'].queryset = self.project.project_participants.all()

            # Получаем настройки оценивания для этого проекта
            try:
                eval_settings = self.project.evaluation_settings

                # Настраиваем поля в зависимости от настроек проекта
                if not eval_settings.use_score_evaluation:
                    self.fields['score_value'].widget = forms.HiddenInput()
                else:
                    # Настраиваем балльную оценку
                    if eval_settings.score_type == 'range':
                        self.fields['score_value'].widget.attrs.update({
                            'min': eval_settings.score_min,
                            'max': eval_settings.score_max,
                            'placeholder': f'От {eval_settings.score_min} до {eval_settings.score_max}'
                        })
                    elif eval_settings.score_type == 'list':
                        scores = eval_settings.get_score_list()
                        self.fields['score_value'] = forms.ChoiceField(
                            choices=[(score, score) for score in scores],
                            label='Балл'
                        )

                if not eval_settings.use_text_evaluation:
                    self.fields['text_value'].widget = forms.HiddenInput()
                else:
                    # Настраиваем текстовые достижения
                    text_options = eval_settings.get_text_options_list()
                    self.fields['text_value'] = forms.ChoiceField(
                        choices=[('', 'Выберите достижение')] + [(opt, opt) for opt in text_options],
                        required=False,
                        label='Достижение'
                    )

                if not eval_settings.use_comment_evaluation:
                    self.fields['comment_value'].widget = forms.HiddenInput()

            except ProjectEvaluationSettings.DoesNotExist:
                pass

    def clean(self):
        cleaned_data = super().clean()

        if self.project:
            try:
                eval_settings = self.project.evaluation_settings

                # Проверяем, что заполнено хотя бы одно активное поле
                has_score = eval_settings.use_score_evaluation and cleaned_data.get('score_value') is not None
                has_text = eval_settings.use_text_evaluation and cleaned_data.get('text_value')
                has_comment = eval_settings.use_comment_evaluation and cleaned_data.get('comment_value')

                if not any([has_score, has_text, has_comment]):
                    raise ValidationError('Необходимо заполнить хотя бы одно поле оценки')

            except ProjectEvaluationSettings.DoesNotExist:
                pass

        return cleaned_data

class CreateTeamForm(ModelForm):
    class Meta:
        model = Team
        fields = ['team_name', 'team_info', 'team_lfg_message', 'is_looking_for_group']
        labels = {
            'team_name': 'Название команды',
            'team_info': 'Информация о команде',
            'team_lfg_message': 'Сообщение в канал поиска участников',
            'is_looking_for_group': 'Открывать ли команду для поиска участников'
        }
        widgets = {
            'team_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите название команды'
            }),
            'team_info': Textarea(attrs={
                'rows': 6,
                'class': 'form-control',
                'placeholder': 'Расскажите о вашей команде: цели, подход к работе, опыт участников, сильные стороны, атмосфера в команде'
            }),
            'team_lfg_message': Textarea(attrs={
                'rows': 5,
                'class': 'form-control',
                'placeholder': 'Кого ищем: Frontend-разработчик (React), UX/UI дизайнер. Уровень: middle+. Требования: 15-20 часов в неделю, готовность к активному общению. Предлагаем: дружную команду, менторство, современный стек технологий.'
            }),
            'is_looking_for_group': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }


class ProjectWorkCardForm(forms.ModelForm):
    class Meta:
        model = ProjectWorkCard
        fields = ['short_description', 'work_link', 'work_files']
        widgets = {
            'short_description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Опишите проделанную работу...'
            }),
            'work_link': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://github.com/username/repo или https://drive.google.com/...'
            }),
            'work_files': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.doc,.docx,.zip,.rar'
            }),
        }
        labels = {
            'short_description': 'Описание проделанной работы',
            'work_link': 'Ссылка на работу (GitHub, Google Drive, Яндекс.Диск)',
            'work_files': 'Документы и файлы'
        }

    def clean_work_link(self):
        work_link = self.cleaned_data.get('work_link')
        if work_link and not any(domain in work_link for domain in ['github.com', 'drive.google.com', 'disk.yandex.ru', 'gitlab.com', 'bitbucket.org']):
            raise forms.ValidationError('Пожалуйста, используйте ссылки на GitHub, Google Drive, Яндекс.Диск или другие популярные платформы')
        return work_link


class ProjectEvaluationForm(forms.ModelForm):
    class Meta:
        model = ProjectResult
        fields = ['score_value', 'text_value', 'comment_value']
        widgets = {
            'score_value': forms.Select(attrs={'class': 'form-select'}),
            'text_value': forms.Select(attrs={'class': 'form-select'}),
            'comment_value': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Напишите комментарий или рецензию...'
            }),
        }
        labels = {
            'score_value': 'Балльная оценка',
            'text_value': 'Текстовая оценка',
            'comment_value': 'Комментарий/Рецензия'
        }

    def __init__(self, *args, **kwargs):
        evaluation_settings = kwargs.pop('evaluation_settings', None)
        super().__init__(*args, **kwargs)
        print(evaluation_settings)
        if evaluation_settings:
            # Настройка балльной оценки
            if evaluation_settings.use_score_evaluation:
                score_choices = [('', 'Выберите балл')]
                for score in evaluation_settings.get_score_list():
                    score_choices.append((score, str(score)))
                self.fields['score_value'].widget = forms.Select(
                    choices=score_choices,
                    attrs={'class': 'form-select'}
                )
            else:
                self.fields['score_value'].widget = forms.HiddenInput()

            # Настройка текстовой оценки
            if evaluation_settings.use_text_evaluation:
                text_choices = [('', 'Выберите достижение')]
                for option in evaluation_settings.get_text_options_list():
                    text_choices.append((option, option))
                self.fields['text_value'].widget = forms.Select(
                    choices=text_choices,
                    attrs={'class': 'form-select'}
                )
            else:
                self.fields['text_value'].widget = forms.HiddenInput()

            # Настройка комментария
            if not evaluation_settings.use_comment_evaluation:
                self.fields['comment_value'].widget = forms.HiddenInput()

    def clean(self):
        cleaned_data = super().clean()
        evaluation_settings = getattr(self, 'evaluation_settings', None)

        if evaluation_settings:
            # Проверяем, что хотя бы одно поле заполнено
            score = cleaned_data.get('score_value')
            text = cleaned_data.get('text_value')
            comment = cleaned_data.get('comment_value')

            has_evaluation = False

            if evaluation_settings.use_score_evaluation and score is not None:
                has_evaluation = True
            if evaluation_settings.use_text_evaluation and text:
                has_evaluation = True
            if evaluation_settings.use_comment_evaluation and comment:
                has_evaluation = True

            if not has_evaluation:
                raise forms.ValidationError('Необходимо заполнить хотя бы одно поле оценки')

        return cleaned_data