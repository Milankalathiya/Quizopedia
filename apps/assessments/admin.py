from django.contrib import admin
from .models import Assessment, Question, Option, StudentAssessment, StudentResponse, ShortlistedCandidate

@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'assessment_type', 'duration_minutes', 'is_active', 'start_time', 'end_time', 'is_open')
    list_filter = ('assessment_type', 'is_active', 'company')
    search_fields = ('title', 'description')
    readonly_fields = ('is_open',)
    fieldsets = (
        (None, {
            'fields': ('title', 'description', 'company', 'created_by')
        }),
        ('Type & Scoring', {
            'fields': ('assessment_type', 'duration_minutes', 'total_marks', 'passing_marks', 'is_active')
        }),
        ('Scheduling & Limits', {
            'fields': ('start_time', 'end_time', 'max_attempts', 'is_open')
        }),
    )

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text', 'assessment', 'question_type', 'marks', 'order')
    list_filter = ('question_type', 'assessment')
    search_fields = ('text',)

admin.site.register(Option)
admin.site.register(StudentAssessment)
admin.site.register(StudentResponse)
admin.site.register(ShortlistedCandidate)
