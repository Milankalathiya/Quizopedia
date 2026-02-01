from django.contrib import admin
from django.urls import path, include
from apps.dashboard import views

urlpatterns = [
    path('admin/', admin.site.urls),


    path('', views.landing_page, name='landing'),
    path('auth/', include('apps.accounts.urls')),
    path('', include('apps.accounts.urls')), # For direct login link compatibility if needed
    path('dashboard/', include('apps.dashboard.urls')),
    path('students/', include('apps.students.urls')),
    path('reports/', include('apps.reports.urls')),
    path('assessments/', include('apps.assessments.urls')), # Ensure assessments are reachable
]
