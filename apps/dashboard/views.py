from django.shortcuts import render, redirect, get_object_or_404
from django.db import models
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from apps.accounts.models import User
from .decorators import role_required
from apps.assessments.models import Assessment


@login_required
def dashboard_router(request):
    """Redirects user to their specific dashboard based on role."""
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
    return render(request, 'landing.html')


@login_required
@role_required(allowed_roles=[User.Role.ADMIN])
def admin_dashboard(request):
    from apps.assessments.models import StudentAssessment
    from apps.students.models import Student
    from apps.organizations.models import Company, College

    total_students = User.objects.filter(role=User.Role.STUDENT).count()
    total_recruiters = User.objects.filter(role=User.Role.RECRUITER).count()
    total_colleges = User.objects.filter(role=User.Role.COLLEGE).count()
    total_assessments = Assessment.objects.count()
    total_attempts = StudentAssessment.objects.count()
    
    # Platform pass rate
    passed_count = StudentAssessment.objects.filter(passed=True).count()
    pass_rate = round((passed_count / total_attempts) * 100, 1) if total_attempts > 0 else 0

    # Recent attempts
    recent_attempts = StudentAssessment.objects.select_related(
        'student', 'assessment'
    ).order_by('-completed_at')[:10]

    # Recent users
    recent_users = User.objects.order_by('-date_joined')[:8]

    return render(request, 'dashboard/admin_dashboard.html', {
        'total_students': total_students,
        'total_recruiters': total_recruiters,
        'total_colleges': total_colleges,
        'total_assessments': total_assessments,
        'total_attempts': total_attempts,
        'pass_rate': pass_rate,
        'recent_attempts': recent_attempts,
        'recent_users': recent_users,
    })


@login_required
@role_required(allowed_roles=[User.Role.RECRUITER])
def recruiter_dashboard(request):
    from apps.assessments.models import Assessment, StudentAssessment, ShortlistedCandidate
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

    candidates_tested = StudentAssessment.objects.filter(
        assessment__company=request.user.company
    ).values('student').distinct().count()

    completed_tests = StudentAssessment.objects.filter(
        assessment__company=request.user.company
    ).count()

    shortlisted_count = ShortlistedCandidate.objects.filter(recruiter=request.user).count()

    return render(request, 'dashboard/recruiter_dashboard.html', {
        'assessments_count': assessments_count,
        'assessments': assessments,
        'candidates_tested': candidates_tested,
        'completed_tests': completed_tests,
        'shortlisted_count': shortlisted_count,
    })


@login_required
@role_required(allowed_roles=[User.Role.COLLEGE])
def college_dashboard(request):
    from apps.students.models import Student
    from apps.assessments.models import StudentAssessment, Assessment

    college = request.user.college
    students_count = Student.objects.filter(user__college=college).count() if college else 0
    active_exams = Assessment.objects.filter(is_active=True).count()

    performance = StudentAssessment.objects.filter(
        student__college=college
    ).aggregate(avg_score=models.Avg('percentage'))

    avg_perf = round(performance['avg_score'], 1) if performance['avg_score'] else 0

    # Top students in this college
    top_students = StudentAssessment.objects.filter(
        student__college=college
    ).values('student__username').annotate(
        avg_pct=models.Avg('percentage')
    ).order_by('-avg_pct')[:5]

    return render(request, 'dashboard/college_dashboard.html', {
        'students_count': students_count,
        'active_exams_count': active_exams,
        'avg_performance': avg_perf,
        'top_students': top_students,
    })


@login_required
@role_required(allowed_roles=[User.Role.STUDENT])
def student_dashboard(request):
    from apps.assessments.models import StudentAssessment
    available_tests = Assessment.objects.filter(is_active=True).order_by('-created_at')

    taken_ids = StudentAssessment.objects.filter(
        student=request.user
    ).values_list('assessment_id', flat=True)

    # Stats for the student
    recent_results = StudentAssessment.objects.filter(
        student=request.user
    ).select_related('assessment').order_by('-completed_at')[:3]

    try:
        career_score = request.user.student_profile.career_score
    except Exception:
        career_score = 0.0

    return render(request, 'dashboard/student_dashboard.html', {
        'assessments': available_tests,
        'taken_ids': taken_ids,
        'recent_results': recent_results,
        'career_score': career_score,
    })


# ─── RECRUITER: Candidate Search ───────────────────────────────────────────────

@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def candidate_search(request):
    """Search and filter all student assessment attempts."""
    from apps.assessments.models import Assessment, StudentAssessment, ShortlistedCandidate

    assessments = Assessment.objects.filter(company=request.user.company)

    # Filter params
    selected_assessment = request.GET.get('assessment', '')
    min_score = request.GET.get('min_score', 0)
    passed_only = request.GET.get('passed', '') == '1'

    attempts_qs = StudentAssessment.objects.filter(
        assessment__company=request.user.company
    ).select_related('student', 'assessment', 'student__student_profile').order_by('-percentage')

    if selected_assessment:
        attempts_qs = attempts_qs.filter(assessment_id=selected_assessment)
    if min_score:
        attempts_qs = attempts_qs.filter(percentage__gte=float(min_score))
    if passed_only:
        attempts_qs = attempts_qs.filter(passed=True)

    # Annotate which ones current recruiter has shortlisted
    shortlisted_ids = set(
        ShortlistedCandidate.objects.filter(recruiter=request.user).values_list('attempt_id', flat=True)
    )

    return render(request, 'dashboard/candidate_search.html', {
        'attempts': attempts_qs,
        'assessments': assessments,
        'shortlisted_ids': shortlisted_ids,
        'selected_assessment': selected_assessment,
        'min_score': min_score,
        'passed_only': passed_only,
    })


@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def shortlist_toggle(request, attempt_id):
    """Toggle shortlist status for a candidate attempt."""
    from apps.assessments.models import StudentAssessment, ShortlistedCandidate

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    attempt = get_object_or_404(StudentAssessment, pk=attempt_id)

    existing = ShortlistedCandidate.objects.filter(recruiter=request.user, attempt=attempt).first()
    if existing:
        existing.delete()
        shortlisted = False
        msg = f"{attempt.student.username} removed from shortlist."
    else:
        ShortlistedCandidate.objects.create(recruiter=request.user, attempt=attempt)
        shortlisted = True
        msg = f"{attempt.student.username} added to shortlist!"

    messages.success(request, msg)
    # Support both AJAX and regular form POST
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'shortlisted': shortlisted})
    return redirect(request.META.get('HTTP_REFERER', 'candidate_search'))


@login_required
@role_required(allowed_roles=[User.Role.RECRUITER, User.Role.ADMIN])
def shortlist_view(request):
    """Recruiter's shortlisted candidates page."""
    from apps.assessments.models import ShortlistedCandidate
    
    shortlisted = ShortlistedCandidate.objects.filter(
        recruiter=request.user
    ).select_related(
        'attempt__student', 'attempt__assessment', 'attempt__student__student_profile'
    ).order_by('-shortlisted_at')

    return render(request, 'dashboard/shortlist.html', {
        'shortlisted': shortlisted,
    })

@login_required
def help_support(request):
    """Help & Support page."""
    return render(request, 'dashboard/support.html')
