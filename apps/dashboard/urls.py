from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_router, name='dashboard_router'),
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('recruiter/', views.recruiter_dashboard, name='recruiter_dashboard'),
    path('college/', views.college_dashboard, name='college_dashboard'),
    path('student/', views.student_dashboard, name='student_dashboard'),
]
