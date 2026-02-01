from django import forms
from .models import Student

class StudentUploadForm(forms.Form):
    file = forms.FileField(label="Select CSV or Excel File", help_text="Format: Username, Email, RollNo, Branch, Semester, Section")

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['roll_number', 'degree', 'branch', 'semester', 'section']
