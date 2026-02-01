from django.shortcuts import render, redirect
from django.db import models
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.models import User
from .decorators import role_required
from apps.assessments.models import Assessment

@login_required
def dashboard_router(request):
    """
    Redirects user to their specific dashboard based on role.
    """
    if not request.user.is_authenticated:
        return redirect('login')
        
    user = request.user
    if user.role == User.Role.ADMIN:
        return redirect('admin_dashboard')
    elif user.role == User.Role.RECRUITER:
        return redirect('recruiter_dashboard')
    elif user.role == User.Role.COLLEGE:
        return redirect('college_dashboard')
    elif user.role == User.Role.STUDENT:
        return redirect('student_dashboard')
    return redirect('login')

def landing_page(request):
    # User requested: Landing page should accessible even if logged in.
    # Dashboard link will be shown in Navbar instead.
    return render(request, 'landing.html')

@login_required
@role_required(allowed_roles=[User.Role.ADMIN])
def admin_dashboard(request):
    return render(request, 'dashboard/admin_dashboard.html')

@login_required
@role_required(allowed_roles=[User.Role.RECRUITER])
def recruiter_dashboard(request):
    from apps.assessments.models import Assessment, StudentAssessment
    from apps.organizations.models import Company
    
    # Auto-Create Company Profile if missing
    if not request.user.company:
        company, _ = Company.objects.get_or_create(
            user=request.user,
            defaults={'name': f"{request.user.username}'s Company"}
        )
        request.user.company = company
        request.user.save()

    assessments = Assessment.objects.filter(company=request.user.company).order_by('-created_at')[:5]
    assessments_count = Assessment.objects.filter(company=request.user.company).count()
    
    # Stats logic
    candidates_tested = StudentAssessment.objects.filter(
        assessment__company=request.user.company
    ).values('student').distinct().count()
    
    completed_tests = StudentAssessment.objects.filter(
        assessment__company=request.user.company
    ).count()
        
    return render(request, 'dashboard/recruiter_dashboard.html', {
        'assessments_count': assessments_count,
        'assessments': assessments,
        'candidates_tested': candidates_tested,
        'completed_tests': completed_tests
    })

@login_required
@role_required(allowed_roles=[User.Role.COLLEGE])
def college_dashboard(request):
    # Fetch stats
    from apps.students.models import Student
    from apps.assessments.models import StudentAssessment, Assessment
    
    college = request.user.college
    students_count = Student.objects.filter(user__college=college).count() if college else 0
    
    # Real stats for college
    active_exams = Assessment.objects.filter(is_active=True).count()
    
    # Calculate average performance across all students for this college
    performance = StudentAssessment.objects.filter(
        student__college=college
    ).aggregate(avg_score=models.Avg('percentage'))
    
    avg_perf = round(performance['avg_score'], 1) if performance['avg_score'] else 0

    return render(request, 'dashboard/college_dashboard.html', {
        'students_count': students_count,
        'active_exams_count': active_exams,
        'avg_performance': avg_perf
    })

@login_required
@role_required(allowed_roles=[User.Role.STUDENT])
def student_dashboard(request):
    from apps.assessments.models import StudentAssessment
    # Fetch all active assessments
    available_tests = Assessment.objects.filter(is_active=True).order_by('-created_at')
    
    # Get IDs of assessments this student has already taken
    taken_ids = StudentAssessment.objects.filter(
        student=request.user
    ).values_list('assessment_id', flat=True)
    
    return render(request, 'dashboard/student_dashboard.html', {
        'assessments': available_tests,
        'taken_ids': taken_ids
    })
