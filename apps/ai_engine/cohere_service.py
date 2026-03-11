"""
Cohere AI Service for Quizopedia ReportHub USP.

Provides three key capabilities:
1. analyze_descriptive_with_cohere() - Rich NLP trait analysis of student answers
2. generate_career_recommendation() - Personalized career narrative for student profile
3. generate_candidate_summary() - Short summary for recruiter shortlist view

Uses Cohere's free tier (co.chat or co.generate). Falls back gracefully if API key
is missing or call fails, so the system always works even without internet.
"""
import os
import json
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


def _get_client():
    """Returns a Cohere client if API key is configured, else None."""
    api_key = getattr(settings, 'COHERE_API_KEY', '') or os.getenv('COHERE_API_KEY', '')
    if not api_key:
        return None
    try:
        import cohere
        return cohere.ClientV2(api_key)
    except ImportError:
        logger.warning("[Cohere] cohere package not installed. Run: pip install cohere")
        return None
    except Exception as e:
        logger.error(f"[Cohere] Failed to init client: {e}")
        return None


def analyze_descriptive_with_cohere(text: str, trait_focus: str = '') -> dict:
    """
    Analyzes a student's descriptive answer and returns behavioral trait scores (0-10).
    Output format is identical to the local ML model so it's drop-in compatible.
    """
    co = _get_client()
    if not co or not text or not text.strip():
        return None  # Signal caller to fall through to next tier

    prompt = f"""You are an expert behavioral psychologist analyzing a student's written answer.
Score the following text on EXACTLY these 5 traits. Return ONLY a JSON object, no extra text.

Trait Definitions:
- Creativity: Novel ideas, unique vocabulary, lateral thinking (0-10)
- Discipline: Grammar, structure, logical flow, capitalization (0-10)
- Teamwork: References to collaboration, sharing, group work (0-10)
- Confidence: Assertive language, positive sentiment, certainty (0-10)
- Calmness: Low stress language, measured tone, objectivity (0-10)

{"Trait Focus: " + trait_focus if trait_focus else ""}

Student Answer:
\"\"\"{text[:2000]}\"\"\"

Respond ONLY with this JSON (no markdown, no explanation):
{{"Creativity": <number>, "Discipline": <number>, "Teamwork": <number>, "Confidence": <number>, "Calmness": <number>, "feedback": "<one sentence feedback>"}}"""

    try:
        response = co.chat(
            model="command-r-plus-08-2024",
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.message.content[0].text.strip()
        # Strip markdown code blocks if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw)

        traits = {
            'Creativity': round(max(0.0, min(10.0, float(data.get('Creativity', 5)))), 1),
            'Discipline': round(max(0.0, min(10.0, float(data.get('Discipline', 5)))), 1),
            'Teamwork':   round(max(0.0, min(10.0, float(data.get('Teamwork', 5)))), 1),
            'Confidence': round(max(0.0, min(10.0, float(data.get('Confidence', 5)))), 1),
            'Calmness':   round(max(0.0, min(10.0, float(data.get('Calmness', 5)))), 1),
        }
        return {
            'traits': traits,
            'word_count': len(text.split()),
            'grammar_score': traits['Discipline'],
            'feedback': data.get('feedback', 'Good response.'),
            'source': 'cohere'
        }
    except Exception as e:
        logger.error(f"[Cohere analyze] Error: {e}. Will fall back to local ML.")
        return None  # Signal caller to fall through


def generate_career_recommendation(student_username: str, traits_avg: dict,
                                   score_pct: float, branch: str = '',
                                   attendance_pct: float = 100.0,
                                   review_notes: str = '') -> str:
    """
    Generates a personalized career recommendation paragraph for a student.
    Returns a string. Falls back to a rule-based string if Cohere is unavailable.
    """
    co = _get_client()

    # Always produce a fallback first
    fallback = _rule_based_recommendation(student_username, traits_avg, score_pct, branch)

    if not co:
        return fallback

    # Build a structured summary of the student's data for the prompt
    trait_lines = "\n".join([f"  - {t}: {v}/10" for t, v in traits_avg.items()])
    prompt = f"""You are a career counselor at a prestigious university. Write a 2-3 sentence personalized career recommendation for a student based on their assessment data. Be specific, positive, and professional.

Student Profile:
- Name: {student_username}
- Branch: {branch or 'Engineering'}
- Attendance: {attendance_pct:.0f}%
- Average Assessment Score: {score_pct:.1f}%
- Behavioral Trait Scores (out of 10):
{trait_lines}
{"- College Review: " + review_notes[:200] if review_notes else ""}

Write the recommendation in second person (e.g., "Your high Teamwork score..."). Do NOT use markdown. Just plain text, 2-3 sentences."""

    try:
        response = co.chat(
            model="command-r-plus-08-2024",
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.message.content[0].text.strip()
        return text if text else fallback
    except Exception as e:
        logger.error(f"[Cohere career rec] Error: {e}")
        return fallback


def generate_candidate_summary(student_username: str, trait_scores: dict,
                               assessment_title: str, score_pct: float) -> str:
    """
    Generates a short 1-2 sentence candidate summary for the recruiter's shortlist view.
    """
    co = _get_client()

    top_traits = sorted(trait_scores.items(), key=lambda x: x[1], reverse=True)[:2]
    top_str = " and ".join([f"{t} ({v}/10)" for t, v in top_traits])

    fallback = (
        f"{student_username} scored {score_pct:.1f}% on {assessment_title}. "
        f"Strongest traits: {top_str}."
    )

    if not co:
        return fallback

    prompt = f"""Write a 1-2 sentence recruiter summary for a job candidate. Be concise and professional.

Candidate: {student_username}
Assessment: {assessment_title}
Score: {score_pct:.1f}%
Top Traits: {top_str}

Plain text only, no markdown."""

    try:
        response = co.chat(
            model="command-r-plus-08-2024",
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.message.content[0].text.strip()
        return text if text else fallback
    except Exception as e:
        logger.error(f"[Cohere candidate summary] Error: {e}")
        return fallback


def _rule_based_recommendation(username: str, traits: dict, score_pct: float, branch: str) -> str:
    """Simple rule-based fallback when Cohere is unavailable."""
    high = [t for t, v in traits.items() if v >= 7]
    low = [t for t, v in traits.items() if v < 4]

    rec = f"Based on your assessment performance of {score_pct:.1f}%"
    if high:
        rec += f", you demonstrate strong {' and '.join(high)} skills"
    if branch:
        rec += f" — well suited for roles in {branch}"
    rec += "."
    if low:
        rec += f" Consider developing your {' and '.join(low)} skills further."
    return rec
