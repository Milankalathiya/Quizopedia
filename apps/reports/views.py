from django.shortcuts import render, get_object_or_404
from django.template.loader import render_to_string
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from apps.assessments.models import StudentAssessment
from apps.accounts.models import User
from apps.students.models import Student
from apps.dashboard.decorators import role_required
try:
    import weasyprint
except OSError:
    weasyprint = None

@login_required
def generate_pdf_report(request, assessment_id):
    # Fetch assessment attempt: ensure user is owner or college admin/recruiter
    attempt = get_object_or_404(StudentAssessment, pk=assessment_id)
    
    # Permission Check
    if request.user != attempt.student and not request.user.is_staff and request.user.role == User.Role.STUDENT:
         return HttpResponse("Unauthorized", status=403)

    student_profile = Student.objects.filter(user=attempt.student).first()
    
    # Aggregate AI Scores (Average of all responses)
    trait_totals = {}
    trait_counts = {}
    
    responses = attempt.responses.filter(question__question_type='DESCRIPTIVE')
    if responses.exists():
        for resp in responses:
            if resp.ai_analysis_data and 'traits' in resp.ai_analysis_data:
                for trait, score in resp.ai_analysis_data['traits'].items():
                    trait_totals[trait] = trait_totals.get(trait, 0) + score
                    trait_counts[trait] = trait_counts.get(trait, 0) + 1
        
        ai_summary = {t: round(trait_totals[t] / trait_counts[t], 1) for t in trait_totals}
    else:
        ai_summary = {}

    html_string = render_to_string('reports/pdf_template.html', {
        'attempt': attempt,
        'student_profile': student_profile,
        'ai_summary': ai_summary
    })

    if not weasyprint:
        # Windows fallback — render print-optimised page, user clicks Save as PDF
        return render(request, 'reports/pdf_template.html', {
            'attempt': attempt,
            'student_profile': student_profile,
            'ai_summary': ai_summary,
            'print_mode': True,
        })

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Report_{attempt.student.username}_{assessment_id}.pdf"'
    weasyprint.HTML(string=html_string).write_pdf(response)
    return response


@login_required
def student_report(request, student_id):
    """
    Holistic student PDF report: all assessments, average traits, Cohere recommendation.
    Accessible by: Student (own), College, Recruiter, Admin.
    """
    student_profile = get_object_or_404(Student, pk=student_id)
    student_user = student_profile.user

    # Access control
    current_role = request.user.role
    is_own = (request.user == student_user)
    is_college = (current_role == User.Role.COLLEGE and student_user.college == request.user.college)
    is_recruiter_or_admin = current_role in [User.Role.RECRUITER, User.Role.ADMIN]

    if not (is_own or is_college or is_recruiter_or_admin):
        return HttpResponse("Unauthorized", status=403)

    # All attempts
    attempts = StudentAssessment.objects.filter(student=student_user).select_related('assessment').order_by('-completed_at')

    # Aggregate traits across all exams
    trait_totals = {}
    trait_counts = {}
    for attempt in attempts:
        for resp in attempt.responses.filter(question__question_type='DESCRIPTIVE'):
            if resp.ai_analysis_data and 'traits' in resp.ai_analysis_data:
                for trait, score in resp.ai_analysis_data['traits'].items():
                    trait_totals[trait] = trait_totals.get(trait, 0) + score
                    trait_counts[trait] = trait_counts.get(trait, 0) + 1

    traits_avg = {t: round(trait_totals[t] / trait_counts[t], 1) for t in trait_totals} if trait_totals else {}

    # Compute avg score
    score_vals = [a.percentage for a in attempts if a.percentage > 0]
    avg_score_pct = round(sum(score_vals) / len(score_vals), 1) if score_vals else 0.0

    html_string = render_to_string('reports/student_report_template.html', {
        'student_profile': student_profile,
        'student_user': student_user,
        'attempts': attempts,
        'traits_avg': traits_avg,
        'avg_score_pct': avg_score_pct,
        'career_recommendation': student_profile.career_recommendation,
    })

    if not weasyprint:
        # Windows fallback: show print-optimised page with browser Print → Save as PDF
        return render(request, 'reports/student_report_template.html', {
            'student_profile': student_profile,
            'student_user': student_user,
            'attempts': attempts,
            'traits_avg': traits_avg,
            'avg_score_pct': avg_score_pct,
            'career_recommendation': student_profile.career_recommendation,
            'print_mode': True,
        })

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Career_Report_{student_user.username}.pdf"'
    weasyprint.HTML(string=html_string).write_pdf(response)
    return response

