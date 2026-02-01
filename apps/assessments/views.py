from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from apps.dashboard.decorators import role_required
from apps.accounts.models import User
from .forms import AssessmentForm, QuestionForm, OptionFormSet
from .models import Assessment, Question, StudentAssessment

@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def assessment_create(request):
    if request.method == 'POST':
        form = AssessmentForm(request.POST)
        if form.is_valid():
            assessment = form.save(commit=False)
            assessment.created_by = request.user
            # Ensure user has a company before assigning. 
            if request.user.company:
                assessment.company = request.user.company
                assessment.save()
                return redirect('assessment_detail', pk=assessment.pk) # Redirect to detail view
            else:
                form.add_error(None, "You must be linked to a Company to create an assessment.")
    else:
        form = AssessmentForm()
    
    return render(request, 'assessments/create_assessment.html', {'form': form})

@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def assessment_list(request):
    if request.user.company:
        assessments = Assessment.objects.filter(company=request.user.company)
    else:
        assessments = []
    return render(request, 'assessments/assessment_list.html', {'assessments': assessments})

@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def assessment_detail(request, pk):
    assessment = get_object_or_404(Assessment, pk=pk)
    # Security check: User must belong to the same company
    if assessment.company != request.user.company and not request.user.is_superuser:
        return redirect('recruiter_dashboard') # Or raise 403
        
    questions = assessment.questions.all()
    return render(request, 'assessments/assessment_detail.html', {'assessment': assessment, 'questions': questions})

@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def add_question(request, pk):
    assessment = get_object_or_404(Assessment, pk=pk)
    if assessment.company != request.user.company and not request.user.is_superuser:
        return redirect('recruiter_dashboard')

    if request.method == 'POST':
        form = QuestionForm(request.POST)
        formset = OptionFormSet(request.POST)
        
        if form.is_valid():
            question = form.save(commit=False)
            question.assessment = assessment
            question.save()
            
            # Save options only if it's an MCQ
            if question.question_type == Question.QuestionType.MCQ:
                if formset.is_valid():
                    formset.instance = question
                    formset.save()
            
            return redirect('assessment_detail', pk=assessment.pk)
    else:
        form = QuestionForm()
        formset = OptionFormSet()
    
    return render(request, 'assessments/add_question.html', {
        'form': form, 
        'formset': formset, 
        'assessment': assessment
    })
@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def assessment_results(request, pk):
    assessment = get_object_or_404(Assessment, pk=pk)
    # Check access permission
    if assessment.company != request.user.company and not request.user.is_superuser:
        return redirect('recruiter_dashboard')

    # Fetch all attempts for this assessment
    attempts = StudentAssessment.objects.filter(assessment=assessment).select_related('student').order_by('-completed_at')
    
    return render(request, 'assessments/results.html', {
        'assessment': assessment,
        'attempts': attempts
    })
