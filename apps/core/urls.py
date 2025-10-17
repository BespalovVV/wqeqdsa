from django.urls import path, reverse_lazy
from django.views.generic import RedirectView
from django.views.i18n import JavaScriptCatalog
from django.contrib.auth import views as auth_views
from .forms import CustomAuthenticationForm
from . import views

app_name = 'core'
urlpatterns = [
    #path('', views.index, name='index'),
    path('register', views.register_request, name='register'),
    path('login', auth_views.LoginView.as_view(
        authentication_form=CustomAuthenticationForm,
        template_name='core/login/index.html'
    ), name='login'),
    path('logout', views.logout_view, name='logout'),
    path('registration_requests/', views.registration_requests_view, name='registration_requests'),
    path('registration_requests/approve-user/<int:user_id>/', views.approve_user, name='approve_user'),
    path('registration_requests/reject-user/<int:user_id>/', views.reject_user, name='reject_user'),
    path('projects/<int:pk>/', views.project_detail_view, name='project_detail'),
    path('projects/<int:project_id>/change-status/', views.change_project_status_view, name='change_project_status'),
]

#team urls
urlpatterns += [
    path('projects/<int:pk>/teams', views.look_project_teams, name='project_teams'),
    path('projects/<int:pk>/teams/team/<int:team_pk>', views.team_detailed_view, name='team_detailed'),
    path('projects/<int:project_pk>/teams/create', views.create_team_view, name='project_teams_create'),
    path('projects/<int:project_pk>/teams/<int:team_pk>/edit/', views.edit_team_view, name='edit_team'),
    path('projects/<int:project_pk>/teams/<int:team_pk>/delete/', views.delete_team_view, name='delete_team'),
    path('projects/<int:project_pk>/teams/<int:team_pk>/members/', views.manage_team_members_view, name='manage_team_members'),
    path('projects/<int:project_pk>/teams/<int:team_pk>/members/<int:user_id>/remove/', views.remove_team_member_view, name='remove_team_member'),
    path('projects/teams/join', views.join_team_view, name='join_team'),
    path('projects/team/<int:team_pk>/applications', views.look_project_team_applicants,
         name='project_teams_applications'),
    path('projects/team/<int:team_pk>/applications/<int:entry_pk>/<str:new_status>',
         views.team_change_status_event_entry_view, name='team_accept_or_deny_applicant'),
]

#project urls
urlpatterns += [
    path('projects/<int:project_pk>/send_notice', views.send_notice, name='project_send_notice'),
    path('projects/<int:project_pk>/send_message/<str:team_pk>', views.send_message, name='project_send_message'),
    path('projects/<int:project_pk>/get_messages_ajax/<str:channel_pk>', views.AjaxGetMessages.as_view(),
         name='ajax_get_messages'),
    path('projects/<int:pk>/applicants', views.look_project_applicants_view, name='check_applicants_for_project'),
    path('projects/<int:project_pk>/applicants/<int:entry_pk>/<str:new_status>', views.change_status_event_entry_view,
         name='accept_or_deny_applicant'),
    path('projects/<int:pk>/participants', views.look_project_participants_view, name='look_participants_of_project'),
    # path('e/<int:pk>/', views.ProjectDetailedView.as_view(), name='project_detail'),
    path('projects/', views.ProjectListView.as_view(), name='project_list'),
    ##TODO: RENAME ALL EVENTS TO PROJECTS IN THIS MODULE
    path('projects/my_projects', views.my_projects_view, name='my_projects_list'),
    path('projects/<int:pk>/enter', views.enter_the_project_view, name='enter_the_project_view'),
    # path('projects/create/', views.ProjectCreate.as_view(), name='project_create'),
    path('projects/create/', views.create_project_view, name='project_create'),
    path('projects/pending', views.accept_new_projects_view, name='new_pending_projects_mod'),
    path('projects/pending/<int:pk>/accept', views.accept_project_view, name='accept_project_mod'),
    path('projects/pending/<int:pk>/deny', views.deny_project_view, name='deny_project_mod'),
    path('projects/<int:pk>/update', views.ProjectUpdate.as_view(), name='project_update'),
    path('projects/<int:pk>/delete', views.ProjectDelete.as_view(), name='project_delete'),
    path('jsi18n/', JavaScriptCatalog.as_view(), name='javascript-catalog'),
    path('load_skills/', views.load_skills, name='load_skills'),
]

urlpatterns+=[
    #path('myprofile/', views.my_profile, name='my_profile'), #eto zaglushka
    path('myprofile/change', views.my_profile_change_view, name='my_profile_change'),
    path('projects/<int:pk>/finish', views.finish_project_view, name='finish_project'),
    path('projects/<int:pk>/authors/', views.manage_project_authors, name='manage_project_authors'),
    path('projects/<int:pk>/authors/add/<int:user_id>/', views.add_project_author, name='add_project_author'),
    path('projects/<int:pk>/authors/remove/<int:user_id>/', views.remove_project_author, name='remove_project_author'),
    path('projects/<int:project_pk>/teams/<int:team_pk>/my-work/', views.my_work_card_view, name='my_work_card'),
    path('projects/<int:project_pk>/teams/<int:team_pk>/my-work/delete/', views.delete_work_card_view, name='delete_work_card'),
    path('projects/<int:project_pk>/work-cards/', views.project_work_cards_list, name='project_work_cards_list'),
    path('work-cards/<int:card_id>/', views.work_card_detail_view, name='work_card_detail'),
    path('work-cards/<int:card_id>/evaluate/', views.evaluate_work_card, name='evaluate_work_card'),
    path('projects/<int:project_pk>/submit-verification/', views.submit_project_for_verification, name='submit_verification'),
    path('moderation/verification/', views.moderator_verification_panel, name='moderator_verification_panel'),
    path('moderation/verify/<int:verification_id>/', views.verify_project_results, name='verify_project'),
    path('profile/results/', views.my_project_results, name='my_project_results'),
    path('moderation/verification/', views.moderator_verification_panel, name='moderator_verification_panel'),
    path('moderation/verification/<int:verification_id>/', views.verification_detail_view, name='verification_detail'),
    path('moderation/verification/<int:verification_id>/process/', views.process_verification_request, name='process_verification_request'),
    path('moderation/verification/<int:verification_id>/result/<int:result_id>/', views.verify_individual_result, name='verify_individual_result'),
    path('projects/<int:project_pk>/results/', views.public_project_results, name='public_project_results'),
]


