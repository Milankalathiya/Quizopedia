from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from apps.dashboard.decorators import role_required
from apps.accounts.models import User
from .forms import AssessmentForm, QuestionForm, OptionFormSet
from .models import Assessment, Question, Option, StudentAssessment
import json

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

import csv
import io

@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def bulk_add_questions(request, pk):
    """
    Accepts a POST with a CSV file and bulk-creates all
    Question + Option objects in one shot.
    """
    assessment = get_object_or_404(Assessment, pk=pk)
    if assessment.company != request.user.company and not request.user.is_superuser:
        return redirect('recruiter_dashboard')

    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        
        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'Please upload a valid CSV file.')
            return redirect('assessment_detail', pk=pk)

        try:
            data_set = csv_file.read().decode('utf-8-sig') # Fixes Excel BOM issue (\ufeff)
            io_string = io.StringIO(data_set)
            reader = csv.DictReader(io_string)

            created_count = 0
            for row in reader:
                # Handle possible varying case in headers if user typed them manually
                row_lower = {k.strip().lower(): v for k, v in row.items() if k}
                
                text = row_lower.get('questiontext', '').strip()
                if not text:
                    continue
                
                q_type = row_lower.get('questiontype', 'MCQ').strip().upper()
                if q_type not in ['MCQ', 'DESCRIPTIVE']:
                    q_type = 'MCQ'
                    
                matches_trait = row_lower.get('traitfocus', '').strip()
                
                try:
                    marks_val = int(row_lower.get('marks', 1))
                except (ValueError, TypeError):
                    marks_val = 1
                
                marks = max(1, marks_val)

                question = Question.objects.create(
                    assessment=assessment,
                    text=text,
                    question_type=q_type,
                    marks=marks,
                    trait_focus=matches_trait or None,
                    order=assessment.questions.count()
                )

                if question.question_type == Question.QuestionType.MCQ:
                    opt1 = row_lower.get('option1', '').strip()
                    opt2 = row_lower.get('option2', '').strip()
                    opt3 = row_lower.get('option3', '').strip()
                    opt4 = row_lower.get('option4', '').strip()
                    
                    correct_opt = str(row_lower.get('correctoption', '1')).strip()
                    
                    options_data = [
                        (opt1, correct_opt == '1' or correct_opt.lower() == opt1.lower()),
                        (opt2, correct_opt == '2' or correct_opt.lower() == opt2.lower()),
                        (opt3, correct_opt == '3' or correct_opt.lower() == opt3.lower()),
                        (opt4, correct_opt == '4' or correct_opt.lower() == opt4.lower()),
                    ]
                    
                    for opt_text, is_correct in options_data:
                        if opt_text:
                            Option.objects.create(
                                question=question,
                                text=opt_text,
                                is_correct=is_correct
                            )

                created_count += 1
                
            messages.success(request, f'Successfully added {created_count} question(s) to "{assessment.title}".')
            
        except Exception as e:
            messages.error(request, f'Error parsing CSV file: {str(e)}. Please check the format.')
            
        return redirect('assessment_detail', pk=pk)

    return redirect('assessment_detail', pk=pk)


@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def delete_question(request, pk, qpk):
    """Deletes a single question from an assessment."""
    assessment = get_object_or_404(Assessment, pk=pk)
    question = get_object_or_404(Question, pk=qpk, assessment=assessment)

    if assessment.company != request.user.company and not request.user.is_superuser:
        return redirect('recruiter_dashboard')

    if request.method == 'POST':
        question.delete()
        messages.success(request, 'Question deleted.')

    return redirect('assessment_detail', pk=pk)


@login_required  
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def toggle_assessment_active(request, pk):
    """Toggles is_active flag on an assessment."""
    assessment = get_object_or_404(Assessment, pk=pk)
    if assessment.company != request.user.company and not request.user.is_superuser:
        return redirect('recruiter_dashboard')
    if request.method == 'POST':
        assessment.is_active = not assessment.is_active
        assessment.save(update_fields=['is_active'])
        status = "activated" if assessment.is_active else "deactivated"
        messages.success(request, f'Assessment "{assessment.title}" {status}.')
    return redirect('assessment_detail', pk=pk)
