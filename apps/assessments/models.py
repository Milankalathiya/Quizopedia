from django.db import models
from django.conf import settings
from apps.organizations.models import Company

class Assessment(models.Model):
    class Type(models.TextChoices):
        APTITUDE = "APTITUDE", "Aptitude Test"
        PERSONALITY = "PERSONALITY", "Personality Test"
        CODING = "CODING", "Coding Challenge"
        HYBRID = "HYBRID", "Hybrid (Aptitude + Soft Skills)"

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    assessment_type = models.CharField(max_length=50, choices=Type.choices, default=Type.APTITUDE)
    
    # Ownership
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='assessments')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_assessments')
    
    # Configuration
    duration_minutes = models.PositiveIntegerField(default=60, help_text="Duration in minutes")
    total_marks = models.PositiveIntegerField(default=100)
    passing_marks = models.PositiveIntegerField(default=40)
    
    # Status
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Scheduling
    start_time = models.DateTimeField(
        null=True, blank=True,
        help_text="When the exam opens (leave blank = open always)"
    )
    end_time = models.DateTimeField(
        null=True, blank=True,
        help_text="When the exam closes (leave blank = never closes)"
    )
    max_attempts = models.PositiveIntegerField(
        default=1,
        help_text="Maximum number of attempts allowed per student"
    )

    @property
    def is_open(self):
        """Returns True if the exam is currently within its scheduled window."""
        from django.utils import timezone
        now = timezone.now()
        if not self.is_active:
            return False
        if self.start_time and now < self.start_time:
            return False
        if self.end_time and now > self.end_time:
            return False
        return True

    @property
    def status_display(self):
        from django.utils import timezone
        now = timezone.now()
        if not self.is_active:
            return 'Inactive'
        if self.start_time and now < self.start_time:
            return 'Upcoming'
        if self.end_time and now > self.end_time:
            return 'Closed'
        return 'Open'

    def __str__(self):
        return f"{self.title} - {self.company.name}"

class Question(models.Model):
    class QuestionType(models.TextChoices):
        MCQ = "MCQ", "Multiple Choice"
        DESCRIPTIVE = "DESCRIPTIVE", "Descriptive (Text Analysis)"
        
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    question_type = models.CharField(max_length=50, choices=QuestionType.choices, default=QuestionType.MCQ)
    marks = models.PositiveIntegerField(default=1)
    order = models.PositiveIntegerField(default=0, help_text="Display order within the assessment")
    
    # AI Factors (For Descriptive questions - which trait does this question test?)
    trait_focus = models.CharField(max_length=50, blank=True, null=True, help_text="e.g., 'Creativity', 'Leadership' (for AI Analysis)")

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.text[:50]}..."


class Option(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)
    
    def __str__(self):
        return self.text

class StudentAssessment(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='assessments_taken')
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name='student_attempts')
    score = models.FloatField(default=0.0)
    total_marks = models.PositiveIntegerField(default=0) # Derived from test
    percentage = models.FloatField(default=0.0)
    passed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(auto_now_add=True)
    
    # AI Analysis (To be filled later)
    ai_analysis_text = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.student.username} - {self.assessment.title}"

class StudentResponse(models.Model):
    student_assessment = models.ForeignKey(StudentAssessment, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(Option, on_delete=models.SET_NULL, null=True, blank=True)
    text_answer = models.TextField(blank=True, null=True)
    is_correct = models.BooleanField(default=False) # For MCQs
    marks_awarded = models.PositiveIntegerField(default=0)
    
    # Structured AI Data
    ai_analysis_data = models.JSONField(default=dict, blank=True, null=True, help_text="Stores Sentiment, Keywords, Grammar scores")

    def __str__(self):
        return f"Resp: {self.question.id} by {self.student_assessment.student.username}"


class ShortlistedCandidate(models.Model):
    """Allows recruiters to shortlist specific student assessment attempts."""
    recruiter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='shortlisted')
    attempt = models.ForeignKey(StudentAssessment, on_delete=models.CASCADE, related_name='shortlists')
    notes = models.TextField(blank=True, help_text="Recruiter notes on this candidate")
    shortlisted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('recruiter', 'attempt')

    def __str__(self):
        return f"{self.recruiter.username} → {self.attempt.student.username}"

