from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        RECRUITER = "RECRUITER", "Recruiter"
        COLLEGE = "COLLEGE", "College Authority"
        STUDENT = "STUDENT", "Student"
    class SubRole(models.TextChoices):
        # Company Sub-roles
        HR = "HR", "HR Manager"
        INTERVIEWER = "INTERVIEWER", "Interviewer"
        
        # College Sub-roles
        DEPT_ADMIN = "DEPT_ADMIN", "Department Admin"
        TEACHER = "TEACHER", "Teacher"
        PLACEMENT_OFFICER = "PO", "Placement Officer"
        
        NONE = "NONE", "None"

    role = models.CharField(max_length=50, choices=Role.choices, default=Role.ADMIN)
    sub_role = models.CharField(max_length=50, choices=SubRole.choices, default=SubRole.NONE, help_text="Specific designation within the organization")
    
    # Organization Links
    company = models.ForeignKey('organizations.Company', on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
    college = models.ForeignKey('organizations.College', on_delete=models.SET_NULL, null=True, blank=True, related_name='staff')

    # Additional profile info
    designation = models.CharField(max_length=100, blank=True, null=True, help_text="Official Job Title")
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
