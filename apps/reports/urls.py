from django.urls import path
from . import views

urlpatterns = [
    path('download/<int:assessment_id>/', views.generate_pdf_report, name='download_report'),
    path('student/<int:student_id>/pdf/', views.student_report, name='student_pdf_report'),
]

