from django.db import models
from django.conf import settings

class Student(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_profile')
    roll_number = models.CharField(max_length=50, unique=True, help_text="Unique University Roll Number")
    
    # Academic Details
    degree = models.CharField(max_length=100, help_text="e.g. B.Tech, MCA")
    branch = models.CharField(max_length=100, help_text="e.g. Computer Science")
    semester = models.IntegerField(default=1)
    section = models.CharField(max_length=10, blank=True, null=True)
    
    # Performance Stats (Updated by AI Engine)
    career_score = models.FloatField(default=0.0, help_text="Overall Career Readiness Score (0-100)")
    
    # College-provided academic data
    attendance_percent = models.FloatField(default=100.0, help_text="Attendance percentage provided by college")
    review_notes = models.TextField(blank=True, help_text="Qualitative review by college authority (used by AI)")
    
    # AI-Generated outputs
    career_recommendation = models.TextField(blank=True, help_text="Cohere-generated career narrative")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.roll_number}"

