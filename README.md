# Quizopedia ReportHub
**Intelligent Recruitment & Assessment System with AI Behavioral Analysis**

## 1. Project Overview
Quizopedia ReportHub is a comprehensive assessment platform designed to bridge the gap between academic institutions and hiring companies. It goes beyond traditional scoring by using an **AI Engine** to analyze student answers for behavioral traits, providing a holistic view of a candidate's employability.

### 🌟 Unique Selling Point (USP)
The system analyzes descriptive answers to forecast 5 key behavioral traits:
1.  **Creativity**: Innovation in language.
2.  **Discipline**: Structure and grammar.
3.  **Teamwork**: Collaboration-focused language.
4.  **Confidence**: Assertiveness and tone.
5.  **Calmness**: Objectivity and stress management.

## 2. System Architecture
The project follows a **Django MVT (Model-View-Template)** architecture with a strictly enforced **Role-Based Access Control (RBAC)** system.

### User Roles
1.  **Product Admin (Superuser)**: System oversight.
2.  **Recruiter**: Creates assessments, views verified candidates.
3.  **College Authority**: Uploads student data, manages profiles.
4.  **Student**: Takes secure exams, views AI-generated reports.

## 3. Key Features
*   **Unified Dashboard**: Dynamic interface based on user role.
*   **Secure Exam Window**:
    *   Auto-timer.
    *   **Proctoring Integration**: Detects tab switching, disables copy/paste/right-click.
*   **AI Engine**: Built with `TextBlob` for Natural Language Processing.
*   **Automated Reporting**: Generates professional PDF Report Cards using `WeasyPrint`.
*   **Bulk Data Management**: CSV upload support for student registration.

## 4. Technology Stack
*   **Backend**: Python, Django 5.0
*   **Database**: PostgreSQL
*   **Frontend**: HTML5, Modern CSS (Material Design), Bootstrap 5
*   **AI/ML**: TextBlob (Sentiment Analysis)
*   **Reporting**: WeasyPrint (PDF Generation)
*   **Security**: RBAC Decorators, JavaScript Visibility API

## 5. Installation & Setup
1.  **Clone the repository**.
2.  **Create Virtual Environment**: `python -m venv venv`
3.  **Install Dependencies**: `pip install -r requirements.txt`
4.  **Configure .env**: Set `DB_NAME`, `DB_USER`, `DB_PASSWORD`.
5.  **Run Migrations**: `python manage.py migrate`
6.  **Start Server**: `python manage.py runserver`

## 6. Project Stats
*   **Development Duration**: 8 Weeks
*   **Modules**: Accounts, Assessments, Students, Dashboard, AI Engine, Reports.

---
*Developed as a Major Project for MSCIT PU'2026*
