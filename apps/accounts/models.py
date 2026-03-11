from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        RECRUITER = "RECRUITER", "Recruiter"
        COLLEGE = "COLLEGE", "College Authority"
        STUDENT = "STUDENT", "Student"
    role = models.CharField(max_length=50, choices=Role.choices, default=Role.ADMIN)
    
    # Organization Links
    company = models.ForeignKey('organizations.Company', on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
    college = models.ForeignKey('organizations.College', on_delete=models.SET_NULL, null=True, blank=True, related_name='staff')


    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
