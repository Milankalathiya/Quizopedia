from django.urls import path
from . import views

urlpatterns = [
    path('profile/', views.my_profile, name='student_profile'),
    path('profile/refresh-recommendation/', views.refresh_career_recommendation, name='refresh_career_recommendation'),
    path('upload/', views.upload_students, name='upload_students'),
    path('exams/', views.student_assessment_list, name='student_assessment_list'),
    path('exam/<int:assessment_id>/', views.exam_window, name='exam_window'),
    path('result/<int:assessment_id>/', views.result_detail, name='result_detail'),
    path('list/', views.student_list, name='student_list'),
    path('student/<int:student_id>/', views.student_detail, name='student_detail'),
    path('student/<int:student_id>/delete/', views.delete_student, name='delete_student'),
    path('bulk-delete/', views.bulk_delete_students, name='bulk_delete_students'),
]
