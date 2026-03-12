from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_router, name='dashboard_router'),
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('recruiter/', views.recruiter_dashboard, name='recruiter_dashboard'),
    path('recruiter/candidates/', views.candidate_search, name='candidate_search'),
    path('recruiter/shortlist/', views.shortlist_view, name='shortlist_view'),
    path('recruiter/shortlist/<int:attempt_id>/toggle/', views.shortlist_toggle, name='shortlist_toggle'),
    path('college/', views.college_dashboard, name='college_dashboard'),
    path('student/', views.student_dashboard, name='student_dashboard'),
    path('support/', views.help_support, name='help_support'),
]

