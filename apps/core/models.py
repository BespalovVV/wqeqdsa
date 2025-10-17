from django.urls import reverse
from django.utils import timezone

from django.db import models
from taggit.managers import TaggableManager
from apps.UserSystem.models import CustomUser
from django.core.exceptions import ValidationError

class Direction(models.Model):
    direction_name = models.CharField(max_length=100)
    direction_info = models.CharField(max_length=800, blank=True)

    def __str__(self):
        return self.direction_name


class EventType(models.Model):
    event_type_name = models.CharField(max_length=50, unique=True)
    event_type_info = models.CharField(max_length=800, blank=True)

    def __str__(self):
        return self.event_type_name


class Skill(models.Model):
    skill_name = models.CharField(max_length=80, unique=True)
    skill_info = models.CharField(max_length=800, blank=True)
    direction = models.ForeignKey(Direction, on_delete=models.CASCADE, null=True,default=None)
    def __str__(self):
        return self.skill_name



#Deprecated?
class EntryStatus(models.Model):
    entry_name = models.CharField(max_length=80)

    def __str__(self):
        return self.entry_name


class Team(models.Model):
    team_name = models.CharField(max_length=80)
    team_members = models.ManyToManyField(CustomUser, related_name="team_members")
    team_captain = models.ForeignKey(CustomUser, null=True, on_delete=models.SET_NULL, related_name="team_captain")
    team_info = models.CharField(max_length=800, null=True, blank=True)
    team_lfg_message = models.CharField(max_length=800, null=True, blank=True)
    is_looking_for_group = models.BooleanField(default=False)

    def __str__(self):
        return self.team_name


class Project(models.Model):
    """Основная модель проекта"""

    # Основная информация
    project_name = models.CharField(max_length=150, verbose_name="Название проекта")
    project_info = models.CharField(max_length=1500, verbose_name="Информация о проекте")
    event_type = models.ForeignKey(
        'EventType',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Тип мероприятия"
    )
    direction_type = models.ForeignKey(
        'Direction',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Направление"
    )
    project_skills = TaggableManager(
        verbose_name="Навыки проекта",
        help_text="Список навыков через запятую"
    )

    # Участники и команды
    project_authors = models.ManyToManyField(
        CustomUser,
        related_name="project_authors",
        verbose_name="Авторы проекта"
    )
    project_participants = models.ManyToManyField(
        CustomUser,
        blank=True,
        related_name="project_participants",
        verbose_name="Участники проекта"
    )
    project_teams = models.ManyToManyField(
        'Team',
        blank=True,
        verbose_name="Команды проекта"
    )
    maximum_members_in_team = models.IntegerField(
        default=4,
        verbose_name="Максимальное количество участников в команде"
    )

    # Настройки создания команд
    TEAM_CREATION_CHOICES = [
        ('author_only', 'Только авторы проекта создают команды'),
        ('participants', 'Участники создают команды самостоятельно')
    ]

    team_creation_mode = models.CharField(
        max_length=20,
        choices=TEAM_CREATION_CHOICES,
        default='participants',
        verbose_name="Режим создания команд",
        help_text="Определяет, кто может создавать команды в проекте"
    )

    # Временные рамки
    pub_date = models.DateTimeField(
        'Дата публикации',
        default=timezone.now
    )
    project_start = models.DateTimeField('Начало проекта')
    project_end = models.DateTimeField('Окончание проекта')

    # Статусы проекта с фазами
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

    project_status = models.CharField(
        max_length=20,
        choices=PROJECT_STATUS,
        blank=True,
        default='pen',
        help_text="Текущий статус проекта",
        verbose_name="Статус проекта"
    )

    def __str__(self):
        return self.project_name

    def get_absolute_url(self):
        return reverse('core:project_detail', args=[int(self.id)])

    def get_status_display_with_icon(self):
        """Возвращает статус с иконкой"""
        status_icons = {
            'pen': '⏳',
            'acc': '✅',
            'den': '❌',
            'recruitment': '👥',
            'team_formation': '🤝',
            'active_work': '🚀',
            'evaluation': '📊',
            'fin': '🏁'
        }
        icon = status_icons.get(self.project_status, '📋')
        return f"{icon} {self.get_project_status_display()}"

    def can_change_status(self, user):
        """Проверяет, может ли пользователь менять статус проекта"""
        if user.has_perm('core.can_moderate_projects'):
            return True

        if user in self.project_authors.all():
            return self.project_status in ['acc', 'recruitment', 'team_formation', 'active_work', 'evaluation']

        return False

    def get_available_next_statuses(self, user):
        """Возвращает доступные статусы в зависимости от прав пользователя"""
        current = self.project_status

        # Для модераторов - все статусы
        if user.has_perm('core.can_moderate_projects'):
            if current == 'pen':
                return [('acc', 'Принято'), ('den', 'Отклонено')]
            else:
                # Модераторы могут установить любой статус кроме текущего
                all_statuses = [
                    ('acc', 'Принято'),
                    ('den', 'Отклонено'),
                    ('recruitment', 'Набор участников'),
                    ('team_formation', 'Формирование команд'),
                    ('active_work', 'Активная работа'),
                    ('evaluation', 'Подведение итогов'),
                    ('fin', 'Завершено')
                ]
                return [status for status in all_statuses if status[0] != current]

        # Для авторов проекта - все рабочие статусы
        elif user in self.project_authors.all():
            if current == 'acc':
                # После принятия можно выбрать любой рабочий статус
                return [
                    ('recruitment', 'Набор участников'),
                    ('team_formation', 'Формирование команд'),
                    ('active_work', 'Активная работа'),
                    ('evaluation', 'Подведение итогов')
                ]
            elif current in ['recruitment', 'team_formation', 'active_work', 'evaluation']:
                # Из любого рабочего статуса можно перейти в любой другой рабочий
                available_statuses = [
                    ('recruitment', 'Набор участников'),
                    ('team_formation', 'Формирование команд'),
                    ('active_work', 'Активная работа'),
                    ('evaluation', 'Подведение итогов')
                ]
                return [status for status in available_statuses if status[0] != current]
            else:
                return []  # Авторы не могут менять другие статусы

        return []

    def can_moderate(self, user):
        """Проверяет, может ли пользователь модерировать проект"""
        return user.has_perm('core.can_moderate_projects')

    def is_author(self, user):
        """Проверяет, является ли пользователь автором проекта"""
        return user in self.project_authors.all()

    def can_create_team(self, user):
        """Проверяет, может ли пользователь создать команду"""
        if self.team_creation_mode == 'author_only':
            return user in self.project_authors.all()
        elif self.team_creation_mode == 'participants':
            return user in self.project_participants.all()
        return False

    def can_manage_teams(self, user):
        """Проверяет, может ли пользователь управлять командами (распределять участников)"""
        # Авторы всегда могут управлять командами
        if user in self.project_authors.all():
            return True

        # В режиме участников - только лидеры команд могут управлять своими командами
        if self.team_creation_mode == 'participants':
            return user in self.project_participants.all()

        return False

    def user_can_join_team(self, user, team=None):
        """Проверяет, может ли пользователь вступить в команду"""
        # Авторы проекта могут участвовать в любых командах
        if user in self.project_authors.all():
            return True
        user_teams = Team.objects.filter(
            team_members=user,
            project__in=[self]
        )
        if team:
            user_teams = user_teams.exclude(id=team.id)

        return not user_teams.exists()

    def user_can_create_team(self, user):
        """Проверяет, может ли пользователь создать команду"""
        # Авторы проекта могут создавать любое количество команд
        if user in self.project_authors.all():
            return True
        user_teams_as_captain = Team.objects.filter(
            team_captain=user,
            project=self
            
        )

        return not user_teams_as_captain.exists()

    def get_participants_count(self):
        """Возвращает количество участников"""
        return self.project_participants.count()

    def get_teams_count(self):
        """Возвращает количество команд"""
        return self.project_teams.count()

    def is_active(self):
        """Проверяет, активен ли проект"""
        return self.project_status in ['recruitment', 'team_formation', 'active_work', 'evaluation']

    def is_finished(self):
        """Проверяет, завершен ли проект"""
        return self.project_status == 'fin'

    def can_join(self, user):
        """Проверяет, может ли пользователь подать заявку на участие"""
        if user in self.project_participants.all():
            return False
        if user in self.project_authors.all():
            return False
        return self.project_status == 'recruitment'

    def get_duration_days(self):
        """Возвращает продолжительность проекта в днях"""
        return (self.project_end - self.project_start).days

    def clean(self):
        """Валидация модели"""
        if self.project_start and self.project_end:
            if self.project_start >= self.project_end:
                raise ValidationError('Дата окончания должна быть позже даты начала')

        if self.maximum_members_in_team < 1:
            raise ValidationError('Максимальное количество участников в команде должно быть больше 0')
    def get_user_team(self, user):
        """Возвращает команду пользователя в текущем проекте"""
        return self.project_teams.filter(team_members=user).first()
    class Meta:
        permissions = [
            ("can_manage_projects", "Can manage projects"),
            ("can_moderate_projects", "Can moderate incoming projects"),
            ("can_create_projects", "Can create projects"),
            ("can_enter_projects", "Can enter projects"),
            ("can_view_project_details", "Can view project details"),
            ("can_change_project_status", "Can change project status as author"),
        ]
        ordering = ['-pub_date']
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        indexes = [
            models.Index(fields=['project_status']),
            models.Index(fields=['project_start']),
            models.Index(fields=['pub_date']),
        ]

class ProjectEntry(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    pub_date = models.DateTimeField('Время, когда заяка была отправлена',
                                    default=timezone.now()) #use timezone.now() to apply default state to the date field
    status_changed_date = models.DateTimeField('Время, когда статус заявки был изменен',
                                               default=timezone.now())

    ENTRY_STATUS = (('pen', 'На рассмотрении'), ('acc', 'Заявка одобрена'), ('den', 'Заявка отклонена'))
    status = models.CharField(max_length=3, choices=ENTRY_STATUS, blank=True, default='pen',
                              help_text="Current entry status")

    def __str__(self):
        return self.project.project_name

    #this type of ordering uses too many resources, so probably it's better to move it to the other place
    #class Meta:
    #    ordering = ['-status']


class ProjectEvaluationSettings(models.Model):
    """Настройки оценивания для проекта"""

    project = models.OneToOneField(
        Project,
        on_delete=models.CASCADE,
        related_name='evaluation_settings',
        verbose_name="Проект"
    )

    use_score_evaluation = models.BooleanField(default=False, verbose_name="Балльная оценка")
    use_text_evaluation = models.BooleanField(default=False, verbose_name="Текстовая оценка")
    use_comment_evaluation = models.BooleanField(default=False, verbose_name="Оценка комментарием")

    SCORE_TYPE_CHOICES = [
        ('range', 'Диапазон чисел'),
        ('list', 'Список чисел')
    ]
    score_type = models.CharField(
        max_length=10,
        choices=SCORE_TYPE_CHOICES,
        blank=True,
        verbose_name="Тип балльной оценки"
    )
    score_min = models.IntegerField(null=True, blank=True, verbose_name="Минимальный балл")
    score_max = models.IntegerField(null=True, blank=True, verbose_name="Максимальный балл")
    score_list = models.TextField(
        blank=True,
        verbose_name="Список баллов",
        help_text="Введите числа через запятую (например: 2,3,4,5)"
    )

    # Настройки текстовой оценки
    text_options = models.TextField(
        blank=True,
        verbose_name="Варианты текстовой оценки",
        help_text="Введите варианты через запятую (например: Участник,Призер,Победитель)"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Настройки оценивания для {self.project.project_name}"

    def get_score_list(self):
        """Возвращает список доступных баллов"""
        if self.score_type == 'range' and self.score_min is not None and self.score_max is not None:
            return list(range(self.score_min, self.score_max + 1))
        elif self.score_type == 'list' and self.score_list:
            try:
                return [int(x.strip()) for x in self.score_list.split(',') if x.strip()]
            except ValueError:
                return []
        return []

    def get_text_options_list(self):
        """Возвращает список текстовых вариантов"""
        if self.text_options:
            return [option.strip() for option in self.text_options.split(',') if option.strip()]
        return []

    def clean(self):
        """Валидация настроек"""
        if not any([self.use_score_evaluation, self.use_text_evaluation, self.use_comment_evaluation]):
            raise ValidationError('Необходимо выбрать хотя бы один тип оценивания')

        if self.use_score_evaluation:
            if not self.score_type:
                raise ValidationError('Необходимо выбрать тип балльной оценки')

            if self.score_type == 'range':
                if self.score_min is None or self.score_max is None:
                    raise ValidationError('Для диапазона необходимо указать минимальный и максимальный балл')
                if self.score_min >= self.score_max:
                    raise ValidationError('Минимальный балл должен быть меньше максимального')

            elif self.score_type == 'list':
                if not self.score_list:
                    raise ValidationError('Необходимо указать список баллов')
                try:
                    scores = [int(x.strip()) for x in self.score_list.split(',') if x.strip()]
                    if len(scores) < 2:
                        raise ValidationError('Список должен содержать минимум 2 балла')
                except ValueError:
                    raise ValidationError('Список баллов должен содержать только числа через запятую')

        if self.use_text_evaluation:
            if not self.text_options:
                raise ValidationError('Необходимо указать варианты текстовой оценки')
            options = self.get_text_options_list()
            if len(options) < 2:
                raise ValidationError('Необходимо указать минимум 2 варианта текстовой оценки')

    class Meta:
        verbose_name = "Настройки оценивания проекта"
        verbose_name_plural = "Настройки оценивания проектов"


class ProjectResult(models.Model):
    """Модель результата проекта"""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, verbose_name="Проект")
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, verbose_name="Участник")

    score_value = models.IntegerField(null=True, blank=True, verbose_name="Балл")
    text_value = models.CharField(max_length=100, blank=True, verbose_name="Текстовая оценка")
    comment_value = models.TextField(blank=True, verbose_name="Комментарий/Рецензия")

    users_team = models.CharField(max_length=80, blank=True, verbose_name="Команда")

    verification_status = models.CharField(
        max_length=20,
        choices=[
            ('draft', 'Черновик'),
            ('submitted', 'На рассмотрении'),
            ('verified', 'Верифицирован'),
            ('rejected', 'Отклонен')
        ],
        default='draft',
        verbose_name="Статус верификации"
    )

    is_visible_to_user = models.BooleanField(default=False, verbose_name="Видим пользователю")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    verified_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата верификации")

    created_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_results',
        verbose_name="Кто выставил оценку"
    )
    verified_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='verified_results',
        verbose_name="Кто верифицировал"
    )

    work_card = models.OneToOneField(
        'ProjectWorkCard',
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='result',
        verbose_name="Карточка работы"
    )

    def __str__(self):
        return f"{self.user.username} - {self.project.project_name}"

    def get_result_display(self):
        """Возвращает отформатированный результат"""
        parts = []

        if self.score_value is not None:
            parts.append(f"Балл: {self.score_value}")

        if self.text_value:
            parts.append(f"Достижение: {self.text_value}")

        if self.comment_value:
            comment_short = self.comment_value[:50] + "..." if len(self.comment_value) > 50 else self.comment_value
            parts.append(f'Комментарий: "{comment_short}"')

        return " | ".join(parts) if parts else "Не оценено"

    def get_status_badge_class(self):
        """Возвращает CSS класс для бейджа статуса"""
        status_classes = {
            'draft': 'bg-secondary',
            'submitted': 'bg-warning',
            'verified': 'bg-success',
            'rejected': 'bg-danger'
        }
        return status_classes.get(self.verification_status, 'bg-secondary')

    class Meta:
        verbose_name = "Результат проекта"
        verbose_name_plural = "Результаты проектов"
        unique_together = [['project', 'user']]
        ordering = ['-created_at']

class ProjectChatMessage(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    user = models.ForeignKey(CustomUser, null=True, on_delete=models.SET_NULL)
    message_text = models.CharField(max_length=800) #FOR FUTURE: Calling fields like this: MODEL_TEXT proved kinda inconvinient
    pub_datetime = models.DateTimeField('Date published')   #might as well do just "text" next time, so models are easier to swap between

    def __str__(self):
        return self.message_text


class TeamChatMessage(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    user = models.ForeignKey(CustomUser, null=True, on_delete=models.SET_NULL)
    message_text = models.CharField(max_length=800)
    pub_datetime = models.DateTimeField('Date published')

    def __str__(self):
        return self.message_text


class TeamEntry(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)

    ENTRY_STATUS = (('pen', 'Рассматривается'), ('acc', 'Принято'), ('den', 'Отклонено'))
    status = models.CharField(max_length=3, choices=ENTRY_STATUS, blank=True, default='pen',
                              help_text="Current entry status")

    def __str__(self):
        return self.user.username + " to " + self.team.team_name

# Create your models here.


class ProjectNotice(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    notice_text = models.CharField(max_length=800)
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, blank=True, null=True)
    pub_datetime = models.DateTimeField(default=timezone.now())


class ProjectWorkCard(models.Model):
    """Карточка работы участника в проекте и команде"""
    project = models.ForeignKey(Project, on_delete=models.CASCADE, verbose_name="Проект")
    team = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Команда")
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, verbose_name="Участник")

    short_description = models.CharField(max_length=255, verbose_name="Краткое описание работы")
    work_link = models.URLField(blank=True, verbose_name="Ссылка на работу (GitHub/Диск)")
    work_files = models.FileField(upload_to='work_files/', blank=True, null=True, verbose_name="Документы")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [['project', 'team', 'user']]
        verbose_name = "Карточка работы"
        verbose_name_plural = "Карточки работ"

    def __str__(self):
        return f"{self.user.get_name()} ({self.team.team_name if self.team else 'без команды'})"


class ProjectVerificationRequest(models.Model):
    """Заявка на верификацию результатов проекта"""

    project = models.OneToOneField(
        Project,
        on_delete=models.CASCADE,
        related_name='verification_request',
        verbose_name="Проект"
    )
    requested_by = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='verification_requests',
        verbose_name="Кто подал заявку"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'На рассмотрении'),
            ('approved', 'Одобрено'),
            ('rejected', 'Отклонено'),
        ],
        default='pending',
        verbose_name="Статус заявки"
    )
    moderator = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='moderated_verifications',
        verbose_name="Модератор"
    )
    moderator_comment = models.TextField(
        blank=True,
        verbose_name="Комментарий модератора"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Заявка на верификацию"
        verbose_name_plural = "Заявки на верификацию"
        ordering = ['-created_at']

    def __str__(self):
        return f"Верификация {self.project.project_name} - {self.get_status_display()}"

