from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.mail import send_mail
from django.contrib.auth.decorators import login_required
from apps.dashboard.decorators import role_required
from apps.accounts.models import User
from apps.assessments.models import Assessment, StudentAssessment, StudentResponse, Option
from apps.ai_engine.utils import analyze_text_response, get_personality_role, compute_peer_percentiles
from apps.organizations.models import College
from .forms import StudentUploadForm, StudentForm
from .models import Student
import json
import io
import csv


@login_required
@role_required(allowed_roles=[User.Role.STUDENT])
def my_profile(request):
    """Student's personal profile page with AI career analysis."""
    try:
        profile = request.user.student_profile
    except Student.DoesNotExist:
        messages.warning(request, "Please complete your profile.")
        return redirect('student_dashboard')

    # All assessment attempts
    attempts = StudentAssessment.objects.filter(
        student=request.user
    ).select_related('assessment').order_by('-completed_at')

    # Aggregate all AI trait scores across all descriptive responses
    trait_totals = {'Creativity': 0, 'Discipline': 0, 'Teamwork': 0, 'Confidence': 0, 'Calmness': 0}
    trait_counts = {t: 0 for t in trait_totals}

    for attempt in attempts:
        desc_responses = attempt.responses.filter(question__question_type='DESCRIPTIVE')
        for resp in desc_responses:
            if resp.ai_analysis_data and 'traits' in resp.ai_analysis_data:
                for trait, score in resp.ai_analysis_data['traits'].items():
                    if trait in trait_totals:
                        trait_totals[trait] += score
                        trait_counts[trait] += 1

    traits_avg = {
        t: round(trait_totals[t] / trait_counts[t], 1) if trait_counts[t] > 0 else 0.0
        for t in trait_totals
    }

    # Overall career score: average of avg score across attempts + trait avg
    score_vals = [a.percentage for a in attempts if a.percentage > 0]
    avg_score_pct = round(sum(score_vals) / len(score_vals), 1) if score_vals else 0.0
    overall_trait_avg = sum(traits_avg.values()) / len(traits_avg) * 10  # Scale to 100
    career_score = round((avg_score_pct + overall_trait_avg) / 2, 1)

    # Update career score in DB
    profile.career_score = career_score
    
    # Generate Cohere recommendation if not cached or needs refresh
    if not profile.career_recommendation or request.GET.get('refresh'):
        try:
            from apps.ai_engine.cohere_service import generate_career_recommendation
            rec = generate_career_recommendation(
                student_username=request.user.get_full_name() or request.user.username,
                traits_avg=traits_avg,
                score_pct=avg_score_pct,
                branch=profile.branch,
                attendance_pct=profile.attendance_percent,
                review_notes=profile.review_notes
            )
            profile.career_recommendation = rec
        except Exception as e:
            print(f"[Career Rec Error]: {e}")
    
    profile.save(update_fields=['career_score', 'career_recommendation'])

    # Personality → Career Role mapping (USP)
    personality = get_personality_role(traits_avg) if any(v > 0 for v in traits_avg.values()) else None

    # Peer Benchmarking (percentile vs college cohort)
    college_id = getattr(request.user.college, 'id', None)
    peer_percentiles = compute_peer_percentiles(traits_avg, college_id) if any(v > 0 for v in traits_avg.values()) else {}

    return render(request, 'students/student_profile.html', {
        'profile': profile,
        'attempts': attempts,
        'traits_avg': traits_avg,
        'avg_score_pct': avg_score_pct,
        'career_score': career_score,
        'personality': personality,
        'peer_percentiles': peer_percentiles,
        'traits_json': json.dumps(list(traits_avg.values())),
        'traits_labels_json': json.dumps(list(traits_avg.keys())),
    })


@login_required
@role_required(allowed_roles=[User.Role.STUDENT])
def student_assessment_list(request):
    assessments = Assessment.objects.filter(is_active=True).select_related('company').order_by('-created_at')

    # Get attempt counts per assessment for this student
    from django.db.models import Count
    attempts_qs = StudentAssessment.objects.filter(
        student=request.user
    ).values('assessment_id').annotate(count=Count('id'))
    attempt_counts = {row['assessment_id']: row['count'] for row in attempts_qs}

    # IDs where student has used ALL allowed attempts
    taken_ids = set(
        aid for aid, cnt in attempt_counts.items()
        if cnt >= (assessments.filter(pk=aid).values_list('max_attempts', flat=True).first() or 1)
    )

    return render(request, 'students/assessment_list.html', {
        'assessments': assessments,
        'taken_ids': taken_ids,
        'attempt_counts': attempt_counts,
    })

@login_required
@role_required(allowed_roles=[User.Role.STUDENT])
def exam_window(request, assessment_id):
    assessment = get_object_or_404(Assessment, pk=assessment_id, is_active=True)

    # ── Scheduling check ──────────────────────────────────────────────────
    if not assessment.is_open:
        status = assessment.status_display
        if status == 'Upcoming':
            from django.utils import timezone
            messages.warning(request, f"This exam opens on {assessment.start_time.strftime('%b %d, %Y at %I:%M %p')}.")
        elif status == 'Closed':
            messages.error(request, "This exam window has closed.")
        else:
            messages.error(request, "This exam is not available.")
        return redirect('student_assessment_list')

    # ── Max attempts check ────────────────────────────────────────────────
    attempt_count = StudentAssessment.objects.filter(student=request.user, assessment=assessment).count()
    if attempt_count >= assessment.max_attempts:
        messages.warning(request, f"You have used all {assessment.max_attempts} allowed attempt(s) for this exam.")
        return redirect('student_assessment_list')

    questions = assessment.questions.all().prefetch_related('options')
    
    if request.method == 'POST':
        # Create Assessment Attempt Record
        attempt = StudentAssessment.objects.create(
            student=request.user,
            assessment=assessment,
            total_marks=assessment.total_marks
        )

        score_obtained = 0
        
        for question in questions:
            # Check for selected option (MCQ)
            selected_option_id = request.POST.get(f'q_{question.id}')
            text_answer = request.POST.get(f't_{question.id}') # Assuming 't_' prefix for text

            response = StudentResponse(
                student_assessment=attempt,
                question=question
            )

            if question.question_type == 'MCQ' and selected_option_id:
                try:
                    option = Option.objects.get(id=selected_option_id)
                    response.selected_option = option
                    if option.is_correct:
                        score_obtained += question.marks
                        response.is_correct = True
                        response.marks_awarded = question.marks
                except Option.DoesNotExist:
                    pass
            
            elif question.question_type == 'DESCRIPTIVE':
                response.text_answer = text_answer
                # AI Analysis — pass question text for relevance scoring
                if text_answer:
                    analysis = analyze_text_response(
                        text_answer,
                        trait_focus=question.trait_focus or '',
                        question_text=question.text
                    )
                    response.ai_analysis_data = analysis
                    
                    # FULLY AI-DRIVEN GRADING (USP)
                    # The ML Engine's analysis physically affects the student's score
                    traits = analysis.get('traits', {})
                    if traits:
                        # Calculate the average performance across all 5 AI traits (each 0-10)
                        avg_trait_score = sum(traits.values()) / max(1, len(traits))
                        # Scale the marks awarded proportional to the AI's assessment
                        awarded = (float(avg_trait_score) / 10.0) * float(question.marks)
                        response.marks_awarded = round(awarded, 2)
                        
                        # Set to correct if they scored more than 40% according to AI
                        response.is_correct = avg_trait_score >= 4.0
                        score_obtained += response.marks_awarded
                    else:
                        response.marks_awarded = 0
            
            response.save()
        
        # Finalize Score
        attempt.score = score_obtained
        attempt.percentage = (score_obtained / assessment.total_marks) * 100 if assessment.total_marks > 0 else 0
        attempt.passed = attempt.score >= assessment.passing_marks
        attempt.save()

        messages.success(request, f"Assessment Submitted! Score: {score_obtained}/{assessment.total_marks}")
        return redirect('result_detail', assessment_id=attempt.id)

    return render(request, 'students/exam_window.html', {
        'assessment': assessment,
        'questions': questions
    })

@login_required
@role_required(allowed_roles=[User.Role.STUDENT, User.Role.COLLEGE, User.Role.RECRUITER, User.Role.ADMIN])
def result_detail(request, assessment_id):
    # assessment_id here refers to the StudentAssessment ID (Attempt ID)
    attempt = get_object_or_404(StudentAssessment, pk=assessment_id)
    
    # Performance Check: Students can only see their own results
    if request.user.role == User.Role.STUDENT and attempt.student != request.user:
        messages.error(request, "You do not have permission to view this result.")
        return redirect('student_assessment_list')
        
    responses = attempt.responses.select_related('question', 'selected_option').all()

    # Build per-response quality data for display
    response_details = []
    for resp in responses:
        detail = {'response': resp}
        if resp.ai_analysis_data:
            detail['traits'] = resp.ai_analysis_data.get('traits', {})
            detail['quality'] = resp.ai_analysis_data.get('quality', {})
            detail['source'] = resp.ai_analysis_data.get('source', '')
            detail['feedback'] = resp.ai_analysis_data.get('feedback', '')
        response_details.append(detail)

    return render(request, 'students/result_detail.html', {
        'attempt': attempt,
        'responses': responses,
        'response_details': response_details,
    })

@login_required
@role_required(allowed_roles=[User.Role.COLLEGE, User.Role.ADMIN])
def upload_students(request):
    if request.method == 'POST':
        form = StudentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = request.FILES['file']
            
            # Basic validation
            if not csv_file.name.endswith('.csv'):
                messages.error(request, 'Please upload a CSV file.')
                return render(request, 'students/upload_students.html', {'form': form})

            # Read CSV
            data_set = csv_file.read().decode('UTF-8')
            io_string = io.StringIO(data_set)
            next(io_string) # Skip header
            
            created_count = 0
            for column in csv.reader(io_string, delimiter=',', quotechar='"'):
                # Expected format: Username, Email, RollNo, Branch, Semester, Section
                try:
                    username = column[0].strip()
                    email = column[1].strip()
                    roll_number = column[2].strip()
                    branch = column[3].strip()
                    semester = int(column[4].strip())
                    section = column[5].strip() if len(column) > 5 else ''

                    # Create User (Role=Student)
                    # Use get_or_create to avoid duplicates crashing the script
                    user, created = User.objects.get_or_create(
                        username=username,
                        defaults={
                            'email': email,
                            'role': User.Role.STUDENT,
                            'college': request.user.college  # This might still be None if we don't fix it before this loop
                        }
                    )
                    
                    if created:
                        user.set_password('Student@123') # Default password
                        user.save()
                        created_count += 1
                        
                        # Create Profile
                        Student.objects.create(
                            user=user,
                            roll_number=roll_number,
                            degree="B.Tech", # Default or extract from CSV if needed
                            branch=branch,
                            semester=semester,
                            section=section
                        )
                        
                        # Send Email (default password is 'Student@123')
                        default_password = 'Student@123'
                        try:
                            subject = "Welcome to Quizopedia - Your Credentials"
                            message = f"""Dear {username},

Your student account has been created by your college.

Login details:
  Username: {username}
  Password: {default_password}

Please login at: {request.build_absolute_uri('/auth/login/')}
and change your password immediately."""
                            send_mail(subject, message, 'admin@quizopedia.com', [email], fail_silently=False)
                        except Exception as e:
                            print(f"Failed to send email to {email}: {e}")

                except Exception as e:
                    # Log error or skip row
                    print(f"Skipping row {column}: {e}")
                    continue

            messages.success(request, f'Successfully uploaded {created_count} students.')
            return redirect('college_dashboard')
    else:
        form = StudentUploadForm()

    return render(request, 'students/upload_students.html', {'form': form})
    
@login_required
@role_required(allowed_roles=[User.Role.COLLEGE, User.Role.ADMIN])
def student_list(request):
    """
    Lists all students belonging to the logged-in College Authority's college.
    """
    college = request.user.college
    
    # --- AUTO-FIX FOR VERIFICATION ---
    # Since we are self-registering, the user has no college linked.
    # We will auto-create one for this user if it doesn't exist.
    if not college and request.user.role == User.Role.COLLEGE:
        # Check if a College profile exists for this user (OneToOne logic in theory, but here it's ForeignKey)
        # Let's create a default college for this user.
        college, created = College.objects.get_or_create(
            user=request.user,
            defaults={
                'name': f"{request.user.username}'s College",
                'address': 'Default Address',
                'contact_email': request.user.email
            }
        )
        # Link back to user
        request.user.college = college
        request.user.save()
        messages.info(request, f"Created default college: {college.name}")

    if not college and not request.user.is_superuser:
        messages.error(request, "You are not associated with any college.")
        return redirect('dashboard_router')
        
    students = Student.objects.filter(user__college=college).select_related('user')
    
    return render(request, 'students/student_list.html', {'students': students, 'college': college})

@login_required
@role_required(allowed_roles=[User.Role.COLLEGE, User.Role.ADMIN])
def student_detail(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    # Ensure the college admin can only see their own students
    if request.user.role == User.Role.COLLEGE and student.user.college != request.user.college:
        messages.error(request, "Permission denied.")
        return redirect('student_list')
    
    # Fetch Exam History
    attempts = StudentAssessment.objects.filter(student=student.user).select_related('assessment').order_by('-completed_at')
        
    return render(request, 'students/student_detail.html', {'student': student, 'attempts': attempts})

@login_required
@role_required(allowed_roles=[User.Role.COLLEGE, User.Role.ADMIN])
def delete_student(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    
    # Ownership Check
    if request.user.role == User.Role.COLLEGE and student.user.college != request.user.college:
        messages.error(request, "Permission denied.")
        return redirect('student_list')
    
    if request.method == 'POST':
        user_to_delete = student.user
        username = user_to_delete.username
        user_to_delete.delete() # Cascades to Student profile
        messages.success(request, f"Student '{username}' has been removed successfully.")
        return redirect('student_list')
    
    # If GET, you might show a confirmation page, but we'll stick to POST from detail view generally.
    # Redirecting back to detail if someone tries GET access usually safe unless strict adherence to REST.
    return redirect('student_detail', student_id=student_id)

@login_required
@role_required(allowed_roles=[User.Role.COLLEGE, User.Role.ADMIN])
def bulk_delete_students(request):
    if request.method == 'POST':
        student_ids = request.POST.getlist('student_ids')
        if not student_ids:
            messages.warning(request, "No students selected.")
            return redirect('student_list')
        
        # Filter students belonging to this college to ensure permission
        # Deleting the User object will cascade delete the Student profile
        users_to_delete = User.objects.filter(
            student_profile__id__in=student_ids, 
            college=request.user.college
        )
        
        count = users_to_delete.count()
        if count > 0:
            users_to_delete.delete()
            messages.success(request, f"Successfully deleted {count} students.")
        else:
            messages.warning(request, "No valid students found to delete.")
            
    return redirect('student_list')


@login_required
@role_required(allowed_roles=[User.Role.STUDENT])
def refresh_career_recommendation(request):
    """AJAX POST — regenerates Cohere career recommendation and returns JSON."""
    from django.http import JsonResponse
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    try:
        profile = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Profile not found'}, status=404)

    attempts = StudentAssessment.objects.filter(student=request.user)
    trait_totals = {'Creativity': 0, 'Discipline': 0, 'Teamwork': 0, 'Confidence': 0, 'Calmness': 0}
    trait_counts = {t: 0 for t in trait_totals}
    for attempt in attempts:
        for resp in attempt.responses.filter(question__question_type='DESCRIPTIVE'):
            if resp.ai_analysis_data and 'traits' in resp.ai_analysis_data:
                for trait, score in resp.ai_analysis_data['traits'].items():
                    if trait in trait_totals:
                        trait_totals[trait] += score
                        trait_counts[trait] += 1

    traits_avg = {t: round(trait_totals[t] / trait_counts[t], 1) if trait_counts[t] > 0 else 0.0 for t in trait_totals}
    score_vals = [a.percentage for a in attempts if a.percentage > 0]
    avg_score_pct = round(sum(score_vals) / len(score_vals), 1) if score_vals else 0.0

    try:
        from apps.ai_engine.cohere_service import generate_career_recommendation
        rec = generate_career_recommendation(
            student_username=request.user.get_full_name() or request.user.username,
            traits_avg=traits_avg,
            score_pct=avg_score_pct,
            branch=profile.branch,
            attendance_pct=profile.attendance_percent,
            review_notes=profile.review_notes,
        )
        profile.career_recommendation = rec
        profile.save(update_fields=['career_recommendation'])
        return JsonResponse({'recommendation': rec})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
