from django.shortcuts import render, get_object_or_404
from django.template.loader import render_to_string
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from apps.assessments.models import StudentAssessment
from apps.students.models import Student
try:
    import weasyprint
except OSError:
    weasyprint = None

@login_required
def generate_pdf_report(request, assessment_id):
    # Fetch assessment attempt: ensure user is owner or college admin/recruiter
    # For simplicity, we stick to owner or minimal check
    attempt = get_object_or_404(StudentAssessment, pk=assessment_id)
    
    # Permission Check (can be extracted to decorator later)
    # Allow if: user is the student, or user is College/Recruiter/Admin
    if request.user != attempt.student and not request.user.is_staff and request.user.role == 'STUDENT':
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
        
        # Calculate Average
        ai_summary = {t: round(trait_totals[t] / trait_counts[t], 1) for t in trait_totals}
    else:
        ai_summary = {}

    html_string = render_to_string('reports/pdf_template.html', {
        'attempt': attempt,
        'student_profile': student_profile,
        'ai_summary': ai_summary
    })

    if not weasyprint:
        return HttpResponse("PDF Generation is unavailable. Server missing GTK libraries.", status=503)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Report_{attempt.student.username}_{assessment_id}.pdf"'

    weasyprint.HTML(string=html_string).write_pdf(response)
    
    return response
