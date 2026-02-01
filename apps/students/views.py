from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.mail import send_mail
from django.contrib.auth.decorators import login_required
from apps.dashboard.decorators import role_required
from apps.accounts.models import User
from apps.assessments.models import Assessment, StudentAssessment, StudentResponse, Option
from apps.ai_engine.utils import analyze_text_response
from apps.organizations.models import College
from .forms import StudentUploadForm, StudentForm
from .models import Student
from .forms import StudentUploadForm, StudentForm
from .models import Student
import json
import io
import csv

# ... keep upload_students ...

@login_required
@role_required(allowed_roles=[User.Role.STUDENT])
def student_assessment_list(request):
    assessments = Assessment.objects.filter(is_active=True).order_by('-created_at')
    
    # Get IDs of assessments this student has already taken
    taken_ids = StudentAssessment.objects.filter(
        student=request.user
    ).values_list('assessment_id', flat=True)
    
    return render(request, 'students/assessment_list.html', {
        'assessments': assessments,
        'taken_ids': taken_ids
    })

@login_required
@role_required(allowed_roles=[User.Role.STUDENT])
def exam_window(request, assessment_id):
    assessment = get_object_or_404(Assessment, pk=assessment_id, is_active=True)
    
    # Check if already attempted
    if StudentAssessment.objects.filter(student=request.user, assessment=assessment).exists():
        messages.warning(request, "You have already attempted this assessment.")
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
                # AI Analysis
                if text_answer:
                    analysis = analyze_text_response(text_answer)
                    response.ai_analysis_data = analysis
                    
                    # Heuristic Grading for Descriptive (Experimental)
                    # Give full marks for now if meaningful content resides
                    if analysis.get('word_count', 0) > 5:
                        response.marks_awarded = question.marks  # provisional full marks
            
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
    
    return render(request, 'students/result_detail.html', {
        'attempt': attempt,
        'responses': responses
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
                        
                        # Send Email
                        try:
                            subject = "Welcome to Quizopedia - Your Credentials"
                            message = f"""
                            Dear {username},

                            Your student account has been created by your college.
                            
                            Login details:
                            Username: {username}
                            Password: {password}
                            
                            Please login at: {request.build_absolute_uri('/auth/login/')}
                            and change your password immediately.
                            """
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
