"""
Seed command: python manage.py seed_data

Creates a full set of test data for all 4 panels covering all edge cases:
  - 1 Admin
  - 1 College (M.K. College) + College user
  - 1 Company (TechCorp) + Recruiter user
  - 6 Students (pass, fail, high performer, no data, partial data, fresh login)
  - 2 Assessments (MCQ-only, Mixed MCQ+Descriptive)
  - Full questions + options
  - Completed assessment attempts (various scenarios)
  - 2 Shortlisted candidates

Run: python manage.py seed_data
Run fresh: python manage.py seed_data --flush
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
import random


class Command(BaseCommand):
    help = 'Seeds the database with test data for all 4 panels'

    def add_arguments(self, parser):
        parser.add_argument(
            '--flush',
            action='store_true',
            help='Delete all existing seed data before re-seeding',
        )

    def handle(self, *args, **options):
        from apps.accounts.models import User
        from apps.organizations.models import Company, College
        from apps.students.models import Student
        from apps.assessments.models import (
            Assessment, Question, Option, StudentAssessment, StudentResponse, ShortlistedCandidate
        )

        if options['flush']:
            self.stdout.write(self.style.WARNING('Flushing existing seed data...'))
            User.objects.filter(username__startswith='seed_').delete()
            Company.objects.filter(name__startswith='[SEED]').delete()
            College.objects.filter(name__startswith='[SEED]').delete()
            Assessment.objects.filter(title__startswith='[SEED]').delete()
            self.stdout.write(self.style.SUCCESS('Flush complete.'))

        with transaction.atomic():
            self.stdout.write('Creating seed data...\n')

            # ─────────────────────────────────────────────────
            # 1. ADMIN
            # ─────────────────────────────────────────────────
            admin, _ = User.objects.get_or_create(
                username='seed_admin',
                defaults={
                    'email': 'kalthiyamilan@gmail.com',
                    'role': User.Role.ADMIN,
                    'first_name': 'Platform',
                    'last_name': 'Admin',
                    'is_staff': True,
                    'is_superuser': True,
                }
            )
            admin.set_password('Admin@123')
            admin.save()
            self.stdout.write(self.style.SUCCESS(f'  [ADMIN]     seed_admin / Admin@123'))

            # ─────────────────────────────────────────────────
            # 2. COLLEGE ─ M.K. College
            # ─────────────────────────────────────────────────
            college_user, _ = User.objects.get_or_create(
                username='seed_mkcollege',
                defaults={
                    'email': 'dhullyashl01@gmail.com',
                    'role': User.Role.COLLEGE,
                    'first_name': 'Placement',
                    'last_name': 'Officer',
                }
            )
            college_user.set_password('College@123')
            college_user.save()

            college, _ = College.objects.get_or_create(
                user=college_user,
                defaults={
                    'name': '[SEED] M.K. College of Engineering',
                    'address': 'Station Road, Pune - 411001',
                    'contact_email': 'dhullyashl01@gmail.com',
                    'website': 'https://mkcollege.test',
                }
            )
            college_user.college = college
            college_user.save()
            self.stdout.write(self.style.SUCCESS(f'  [COLLEGE]   seed_mkcollege / College@123'))

            # ─────────────────────────────────────────────────
            # 3. RECRUITER ─ TechCorp HR
            # ─────────────────────────────────────────────────
            recruiter_user, _ = User.objects.get_or_create(
                username='seed_recruiter',
                defaults={
                    'email': 'rajurastogijob@gmail.com',
                    'role': User.Role.RECRUITER,
                    'first_name': 'Anita',
                    'last_name': 'Shah',
                }
            )
            recruiter_user.set_password('Recruiter@123')
            recruiter_user.save()

            company, _ = Company.objects.get_or_create(
                user=recruiter_user,
                defaults={
                    'name': '[SEED] TechCorp Solutions Pvt. Ltd.',
                    'website': 'https://techcorp.test',
                    'description': 'Leading software development company.',
                }
            )
            recruiter_user.company = company
            recruiter_user.save()
            self.stdout.write(self.style.SUCCESS(f'  [RECRUITER] seed_recruiter / Recruiter@123'))

            # ─────────────────────────────────────────────────
            # 4. STUDENTS (6 profiles — varied edge cases)
            # ─────────────────────────────────────────────────
            student_data = [
                # (username, first, last, email, roll, branch, sem, section, attendance, review, note)
                ('seed_milan',    'Milan',   'Kalathiya', 'kalthiyamilan@gmail.com',   'MKC001', 'Computer Science', 6, 'A',
                 95.0, 'Punctual, proactive team player. Strong in coding assignments.', 'Top performer'),
                ('seed_priya',    'Priya',   'Sharma',    'milankalthiya01@gmail.com', 'MKC002', 'Information Tech',  6, 'A',
                 88.0, 'Creative thinker. Sometimes struggles with deadlines.', 'Average scorer'),
                ('seed_rahul',    'Rahul',   'Mehta',     'rajurastogijob@gmail.com',  'MKC003', 'Computer Science', 4, 'B',
                 72.0, 'Needs improvement in teamwork. Good analytical skills.', 'Low attendance'),
                ('seed_mansi',    'Mansi',   'Patel',     'dhullyashl01@gmail.com',    'MKC004', 'Electronics',       6, 'A',
                 91.0, 'Excellent communicator. Leadership qualities observed.', 'High achiever'),
                ('seed_newhire',  'New',     'Student',   'milankalthiya01@gmail.com', 'MKC005', 'Computer Science', 2, 'C',
                 100.0, '', 'Fresh student — no exam attempts yet'),
                ('seed_dropout',  'Karan',   'Verma',     'rajurastogijob@gmail.com',  'MKC006', 'Mechanical',        8, 'A',
                 55.0, 'Very low attendance. Risk of dropout.', 'Edge case — failing student'),
            ]

            student_objects = []
            for (uname, first, last, email, roll, branch, sem, section, att, review, _note) in student_data:
                u, created = User.objects.get_or_create(
                    username=uname,
                    defaults={
                        'email': email,
                        'role': User.Role.STUDENT,
                        'first_name': first,
                        'last_name': last,
                        'college': college,
                    }
                )
                if created or not u.has_usable_password():
                    u.set_password('Student@123')
                    u.college = college
                    u.save()

                profile, _ = Student.objects.get_or_create(
                    user=u,
                    defaults={
                        'roll_number': roll,
                        'degree': 'B.Tech',
                        'branch': branch,
                        'semester': sem,
                        'section': section,
                        'attendance_percent': att,
                        'review_notes': review,
                        'career_recommendation': '',
                    }
                )
                student_objects.append((u, profile))
                self.stdout.write(f'  [STUDENT]   {uname} / Student@123  ({_note})')

            # ─────────────────────────────────────────────────
            # 5. ASSESSMENTS
            # ─────────────────────────────────────────────────

            # Assessment 1: Pure MCQ — Aptitude Test
            apt, _ = Assessment.objects.get_or_create(
                title='[SEED] Aptitude Test – Batch 2024',
                defaults={
                    'company': company,
                    'created_by': recruiter_user,
                    'description': 'General aptitude test for fresher recruitment. Tests logical reasoning, numerical ability and verbal skills.',
                    'assessment_type': 'APTITUDE',
                    'duration_minutes': 30,
                    'total_marks': 20,
                    'passing_marks': 12,
                    'is_active': True,
                }
            )

            # Assessment 2: Mixed MCQ + Descriptive — Personality + Behavioral
            beh, _ = Assessment.objects.get_or_create(
                title='[SEED] Behavioral & Personality Assessment',
                defaults={
                    'company': company,
                    'created_by': recruiter_user,
                    'description': 'Tests behavioral traits and personality fit for collaborative tech roles. Combines MCQ and descriptive questions.',
                    'assessment_type': 'PERSONALITY',
                    'duration_minutes': 45,
                    'total_marks': 30,
                    'passing_marks': 18,
                    'is_active': True,
                }
            )

            self.stdout.write(self.style.SUCCESS(f'\n  [ASSESSMENT] {apt.title}'))
            self.stdout.write(self.style.SUCCESS(f'  [ASSESSMENT] {beh.title}'))

            # ─────────────────────────────────────────────────
            # 6. QUESTIONS + OPTIONS
            # ─────────────────────────────────────────────────

            # --- Aptitude MCQ questions ---
            apt_questions = [
                ("If a train travels 60 km in 40 minutes, what is its speed in km/h?", "MCQ", "LOGIC", 4, [
                    ("72 km/h", False), ("90 km/h", True), ("80 km/h", False), ("100 km/h", False)
                ]),
                ("Which of the following numbers is divisible by both 3 and 5?", "MCQ", "LOGIC", 4, [
                    ("22", False), ("35", False), ("45", True), ("52", False)
                ]),
                ("A shopkeeper buys goods at Rs. 400 and sells at Rs. 500. What is the profit %?", "MCQ", "LOGIC", 4, [
                    ("20%", False), ("25%", True), ("30%", False), ("15%", False)
                ]),
                ("Find the odd one out: Apple, Mango, Carrot, Banana", "MCQ", "VERBAL", 4, [
                    ("Apple", False), ("Mango", False), ("Carrot", True), ("Banana", False)
                ]),
                ("If all Roses are Flowers and some Flowers are Red, then:", "MCQ", "REASONING", 4, [
                    ("All roses are red", False), ("Some roses may be red", True),
                    ("No roses are red", False), ("All flowers are roses", False)
                ]),
            ]

            # --- Behavioral questions ---
            beh_questions = [
                ("Which statement best describes your work style?", "MCQ", "TEAMWORK", 4, [
                    ("I prefer working alone", False),
                    ("I enjoy collaboration and team discussions", True),
                    ("I work best under direct supervision", False),
                    ("I avoid group projects", False),
                ]),
                ("When facing a deadline you cannot meet, you:", "MCQ", "DISCIPLINE", 4, [
                    ("Ignore it and hope for the best", False),
                    ("Inform your manager early and propose a plan", True),
                    ("Rush through the work without checking quality", False),
                    ("Ask a colleague to do it for you", False),
                ]),
                ("Describe a situation where you showed teamwork and helped a colleague overcome a challenge. What did you do and what was the result?",
                 "DESCRIPTIVE", "TEAMWORK", 6, []),
                ("You receive critical feedback on your work. How do you respond and what steps do you take to improve?",
                 "DESCRIPTIVE", "CONFIDENCE", 8, []),
                ("Describe your approach when you need to learn a completely new skill for a project under tight time pressure.",
                 "DESCRIPTIVE", "CREATIVITY", 8, []),
            ]

            def seed_questions(assessment, q_list):
                for i, (text, qtype, trait, marks, options) in enumerate(q_list, 1):
                    q, _ = Question.objects.get_or_create(
                        assessment=assessment,
                        text=text,
                        defaults={
                            'question_type': qtype,
                            'trait_focus': trait,
                            'marks': marks,
                            'order': i,
                        }
                    )
                    for opt_text, is_correct in options:
                        Option.objects.get_or_create(
                            question=q,
                            text=opt_text,
                            defaults={'is_correct': is_correct}
                        )

            seed_questions(apt, apt_questions)
            seed_questions(beh, beh_questions)
            self.stdout.write(f'  [QUESTIONS] Seeded {len(apt_questions)} aptitude + {len(beh_questions)} behavioral questions')

            # ─────────────────────────────────────────────────
            # 7. STUDENT ASSESSMENT ATTEMPTS (varied outcomes)
            # ─────────────────────────────────────────────────

            # Pre-fetch questions + options
            apt_qs = list(apt.questions.prefetch_related('options').all())
            beh_qs = list(beh.questions.prefetch_related('options').all())

            def get_correct_option(q):
                return q.options.filter(is_correct=True).first()

            def get_wrong_option(q):
                return q.options.filter(is_correct=False).first()

            sample_descriptive = {
                "TEAMWORK": "During my final year project, a teammate was struggling with the backend API. I paired with them every evening for three days, explaining concepts and reviewing their code. We completed the feature on time and it became the most praised part of our presentation. The experience strengthened both of us as developers.",
                "CONFIDENCE": "When my professor gave critical feedback on my research methodology, I initially felt discouraged. However, I took a step back, reviewed the feedback objectively, identified the weak points in my data collection approach, and redesigned the sampling strategy. The improved paper scored distinction.",
                "CREATIVITY": "I had 48 hours to learn React for a hackathon. I broke the learning into micro-modules: components in hour 1-4, state in hour 5-8, then built a prototype. I used official docs + YouTube for visualization. We submitted a working product and won second place despite none of us having prior React experience.",
            }

            attempt_scenarios = [
                # (student_idx, assessment, score_scenario)
                # score_scenario: 'perfect', 'pass', 'fail', 'borderline'
                (0, apt, 'perfect'),      # Milan — aptitude perfect
                (0, beh, 'perfect'),      # Milan — behavioral perfect
                (1, apt, 'pass'),         # Priya — aptitude pass
                (1, beh, 'pass'),         # Priya — behavioral pass
                (2, apt, 'fail'),         # Rahul — aptitude fail
                (2, beh, 'borderline'),   # Rahul — behavioral borderline
                (3, apt, 'pass'),         # Sneha — aptitude pass
                (3, beh, 'perfect'),      # Sneha — behavioral perfect
                (5, apt, 'fail'),         # Karan (edge case) — aptitude fail
                # seed_newhire (idx 4) has NO attempts — tests empty state
            ]

            created_attempts = []
            for student_idx, assessment, scenario in attempt_scenarios:
                student_user, student_profile = student_objects[student_idx]

                # Skip if attempt already exists
                if StudentAssessment.objects.filter(student=student_user, assessment=assessment).exists():
                    continue

                questions = apt_qs if assessment == apt else beh_qs
                total = assessment.total_marks
                passing = assessment.passing_marks

                # Determine target score based on scenario
                if scenario == 'perfect':
                    target_pct = 1.0
                elif scenario == 'pass':
                    target_pct = random.uniform(0.65, 0.85)
                elif scenario == 'borderline':
                    target_pct = passing / total  # exactly borderline (pass)
                else:  # fail
                    target_pct = random.uniform(0.2, 0.45)

                score = 0
                attempt = StudentAssessment.objects.create(
                    student=student_user,
                    assessment=assessment,
                    total_marks=total,
                )

                for q in questions:
                    resp = StudentResponse(student_assessment=attempt, question=q)

                    if q.question_type == 'MCQ':
                        if target_pct >= 0.6:
                            opt = get_correct_option(q)
                            if opt:
                                resp.selected_option = opt
                                resp.is_correct = True
                                resp.marks_awarded = q.marks
                                score += q.marks
                        else:
                            opt = get_wrong_option(q)
                            if opt:
                                resp.selected_option = opt
                                resp.is_correct = False
                                resp.marks_awarded = 0

                    elif q.question_type == 'DESCRIPTIVE':
                        trait = q.trait_focus
                        sample_text = sample_descriptive.get(trait, "I approach challenges methodically and always try to learn from them. I believe teamwork and communication are essential skills.")
                        resp.text_answer = sample_text

                        # Simulate AI trait scores based on scenario
                        if scenario == 'perfect':
                            trait_vals = {'Creativity': 9.0, 'Discipline': 9.5, 'Teamwork': 9.0, 'Confidence': 8.5, 'Calmness': 9.0}
                            grammar = 9.0
                        elif scenario == 'pass':
                            trait_vals = {'Creativity': 6.5, 'Discipline': 7.0, 'Teamwork': 7.5, 'Confidence': 6.0, 'Calmness': 6.5}
                            grammar = 7.0
                        elif scenario == 'borderline':
                            trait_vals = {'Creativity': 5.0, 'Discipline': 5.5, 'Teamwork': 5.0, 'Confidence': 4.5, 'Calmness': 5.0}
                            grammar = 5.5
                        else:  # fail
                            trait_vals = {'Creativity': 2.5, 'Discipline': 3.0, 'Teamwork': 2.0, 'Confidence': 2.5, 'Calmness': 3.0}
                            grammar = 3.0

                        avg_trait = sum(trait_vals.values()) / len(trait_vals)
                        resp.ai_analysis_data = {
                            'traits': trait_vals,
                            'grammar_score': grammar,
                            'sentiment': 'positive' if scenario in ('perfect', 'pass') else 'negative',
                            'source': 'seed_data',
                        }
                        awarded = round((avg_trait / 10.0) * q.marks)
                        resp.marks_awarded = awarded
                        score += awarded

                    resp.save()

                attempt.score = round(score, 1)
                attempt.percentage = round((score / total) * 100, 1) if total > 0 else 0
                attempt.passed = attempt.score >= passing
                attempt.save()

                status = '✅ PASS' if attempt.passed else '❌ FAIL'
                self.stdout.write(f'  [ATTEMPT]   {student_user.username} → {assessment.title[:35]}... {attempt.percentage}% {status}')
                created_attempts.append(attempt)

            # ─────────────────────────────────────────────────
            # 8. UPDATE CAREER SCORES for students who have attempts
            # ─────────────────────────────────────────────────
            for student_user, profile in student_objects[:4]:  # Skip newhire & dropout for now
                attempts = StudentAssessment.objects.filter(student=student_user)
                if attempts.exists():
                    vals = [a.percentage for a in attempts if a.percentage > 0]
                    avg = sum(vals) / len(vals) if vals else 0
                    profile.career_score = round(avg, 1)
                    profile.career_recommendation = (
                        f"Based on your assessment performance of {round(avg, 1)}% and your college review, "
                        f"you show strong potential for roles in software development and data analysis. "
                        f"Focus on building practical project experience and improving communication skills."
                    )
                    profile.save(update_fields=['career_score', 'career_recommendation'])

            # ─────────────────────────────────────────────────
            # 9. SHORTLIST — Recruiter shortlists Milan & Sneha
            # ─────────────────────────────────────────────────
            for student_user, _ in [student_objects[0], student_objects[3]]:  # Milan, Mansi
                apt_attempt = StudentAssessment.objects.filter(
                    student=student_user, assessment=apt
                ).first()
                if apt_attempt:
                    ShortlistedCandidate.objects.get_or_create(
                        recruiter=recruiter_user,
                        attempt=apt_attempt,
                        defaults={'notes': 'Strong aptitude score. Recommended for technical interview.'}
                    )
                    self.stdout.write(f'  [SHORTLIST] {student_user.username} shortlisted by {recruiter_user.username}')

            # ─────────────────────────────────────────────────
            # SUMMARY
            # ─────────────────────────────────────────────────
            self.stdout.write('\n' + '─' * 60)
            self.stdout.write(self.style.SUCCESS('✅ Seed data created successfully!\n'))
            self.stdout.write(self.style.HTTP_INFO('LOGIN CREDENTIALS:'))
            self.stdout.write('  Role        Username           Password')
            self.stdout.write('  ─────────── ──────────────── ───────────────')
            self.stdout.write('  Admin       seed_admin         Admin@123')
            self.stdout.write('  College     seed_mkcollege     College@123')
            self.stdout.write('  Recruiter   seed_recruiter     Recruiter@123')
            self.stdout.write('  Student ✅  seed_milan         Student@123  (has attempts, career score)')
            self.stdout.write('  Student ✅  seed_priya         Student@123  (has attempts, passing)')
            self.stdout.write('  Student ❌  seed_rahul         Student@123  (failing student)')
            self.stdout.write('  Student ✅  seed_mansi         Student@123  (high achiever, shortlisted)')
            self.stdout.write('  Student 🆕  seed_newhire       Student@123  (no exams yet — empty state test)')
            self.stdout.write('  Student ⚠️  seed_dropout       Student@123  (low attendance — edge case)')
            self.stdout.write('\n  WeasyPrint PDF note: HTML fallback used on Windows (GTK not available)')
            self.stdout.write('─' * 60 + '\n')
