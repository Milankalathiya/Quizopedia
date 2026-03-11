from django.urls import path
from . import views

urlpatterns = [
    path('create/', views.assessment_create, name='assessment_create'),
    path('list/', views.assessment_list, name='assessment_list'),
    path('<int:pk>/', views.assessment_detail, name='assessment_detail'),
    path('<int:pk>/add-question/', views.add_question, name='add_question'),
    path('<int:pk>/bulk-questions/', views.bulk_add_questions, name='bulk_add_questions'),
    path('<int:pk>/question/<int:qpk>/delete/', views.delete_question, name='delete_question'),
    path('<int:pk>/toggle/', views.toggle_assessment_active, name='toggle_assessment_active'),
    path('<int:pk>/results/', views.assessment_results, name='assessment_results'),
]

