"""
Quizopedia AI Engine — Core Analysis Utilities v2
Provides behavioral trait analysis with a 3-tier fallback pipeline,
plus advanced USP features:
  - Personality → Career Role mapping
  - Answer Quality Score
  - Plagiarism / Answer Similarity Detection
  - Peer Benchmarking (percentile ranking)
"""
import re
import math
import logging
from django.apps import apps
from textblob import TextBlob

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Trait keyword lexicons (must match training data)
# ─────────────────────────────────────────────────────────────────────────────
TRAIT_KEYWORDS = {
    'Creativity': ['innovative','design','imagine','unique','create','brainstorm','novel',
                   'vision','invent','original','explore','experiment','adapt','solution',
                   'creative','artistic','unconventional','idea','prototype','ideate'],
    'Discipline': ['organize','schedule','routine','punctual','deadline','focus','commit',
                   'structure','plan','prepare','consistent','detail','process','systematic',
                   'methodical','track','review','maintain','goal','milestone','checklist'],
    'Teamwork':   ['we','team','share','help','collaborate','together','group','partner',
                   'support','listen','discuss','cooperate','assist','communicate','collective',
                   'contribute','delegate','unity','consensus','inclusive','respect','peer'],
    'Confidence': ['will','can','definitely','sure','certain','achieve','success','lead',
                   'decide','overcome','proud','strong','capable','guarantee','excel',
                   'confident','believe','drive','ambitious','determined','assertive'],
    'Calmness':   ['calm','relax','patient','steady','breathe','peaceful','methodical',
                   'composed','manage','handle','analyze','observe','cool','collected',
                   'balanced','rational','thoughtful','measured','deliberate','controlled']
}

NEGATIVE_KEYWORDS = {
    'Creativity': ['copy','repeat','boring','standard','conventional','plain'],
    'Discipline': ['late','messy','forget','skip','ignore','procrastinate','delay','miss'],
    'Teamwork':   ['alone','myself','solo','argue','stubborn','disagree','conflict'],
    'Confidence': ['maybe','guess','afraid','fail','weak','unsure','doubt','hesitate'],
    'Calmness':   ['worry','hate','panic','stress','fear','nervous','angry','overwhelmed','rush']
}

HEDGING_WORDS = {'maybe','perhaps','might','could','possibly','probably','guess','hope','try'}
POSITIVE_WORDS = {'great','excellent','good','well','better','best','positive','success',
                  'achieve','wonderful','amazing','improve','efficient','effective'}

# ─────────────────────────────────────────────────────────────────────────────
# Personality → Career Role Mapping (USP Feature)
# ─────────────────────────────────────────────────────────────────────────────
ROLE_MAPPING = {
    'Innovation Leader':  {'Creativity': 7, 'Confidence': 7},
    'Operations Manager': {'Discipline': 7, 'Calmness': 7},
    'Team Lead / HR':     {'Teamwork': 7, 'Confidence': 6},
    'Creative Designer':  {'Creativity': 7, 'Teamwork': 6},
    'Data Analyst':       {'Discipline': 7, 'Calmness': 6},
    'Entrepreneur':       {'Creativity': 8, 'Confidence': 8},
    'Support Specialist': {'Teamwork': 8, 'Calmness': 7},
    'Product Manager':    {'Creativity': 6, 'Teamwork': 6, 'Discipline': 6},
}


def get_personality_role(traits_avg: dict) -> dict:
    """
    Maps a student's average trait scores to their best-fit career role(s).
    Returns top 2 matching roles with a match percentage.
    """
    role_scores = {}
    for role, requirements in ROLE_MAPPING.items():
        score = 0
        max_possible = sum(requirements.values())
        for trait, required in requirements.items():
            actual = traits_avg.get(trait, 0)
            score += min(actual, required)
        role_scores[role] = round((score / max_possible) * 100, 1)

    sorted_roles = sorted(role_scores.items(), key=lambda x: x[1], reverse=True)
    top2 = sorted_roles[:2]

    primary = top2[0] if top2 else ('General', 0)
    secondary = top2[1] if len(top2) > 1 else None

    return {
        'primary_role': primary[0],
        'primary_match': primary[1],
        'secondary_role': secondary[0] if secondary else None,
        'secondary_match': secondary[1] if secondary else None,
        'all_roles': dict(sorted_roles)
    }


# ─────────────────────────────────────────────────────────────────────────────
# Answer Quality Scorer (USP Feature)
# ─────────────────────────────────────────────────────────────────────────────
def score_answer_quality(text: str, question_text: str = '') -> dict:
    """
    Scores the overall quality of a written answer on multiple dimensions.
    Returns scores (0-10) and a letter grade.

    Dimensions:
      - Length Adequacy (0-2): Is the answer too short or too long?
      - Vocabulary Richness (0-2): Type-token ratio
      - Readability (0-2): Average sentence length optimization
      - Relevance (0-2): Keyword overlap with question
      - Fluency (0-2): No hedging, positive sentiment, proper capitalization
    """
    if not text or not text.strip():
        return {'quality_score': 0, 'grade': 'F', 'feedback': 'No answer provided.', 'dimensions': {}}

    words = re.findall(r'\b\w+\b', text.lower())
    total_words = max(1, len(words))
    unique_words = len(set(words))
    sentences = [s.strip() for s in text.split('.') if s.strip()]
    n_sent = max(1, len(sentences))
    avg_sent_len = total_words / n_sent

    # 1. Length Adequacy (ideal: 50-300 words)
    if total_words < 20:
        length_score = 0.5
    elif total_words < 50:
        length_score = 1.0
    elif total_words <= 300:
        length_score = 2.0
    elif total_words <= 500:
        length_score = 1.5
    else:
        length_score = 1.0

    # 2. Vocabulary Richness (type-token ratio)
    ttr = unique_words / total_words
    richness_score = min(2.0, ttr * 3.5)

    # 3. Readability (ideal sentence length: 10-20 words)
    if 10 <= avg_sent_len <= 20:
        readability_score = 2.0
    elif 7 <= avg_sent_len <= 25:
        readability_score = 1.5
    else:
        readability_score = 0.5

    # 4. Relevance to question (keyword overlap)
    if question_text:
        q_words = set(re.findall(r'\b\w+\b', question_text.lower())) - {'the','a','an','is','are','how','what','why','do','you'}
        a_words = set(words)
        overlap = len(q_words & a_words)
        relevance_score = min(2.0, (overlap / max(1, len(q_words))) * 4)
    else:
        relevance_score = 1.0  # Neutral if no question provided

    # 5. Fluency (capitalization + low hedging + positive sentiment)
    cap_rate = sum(1 for s in sentences if s and s[0].isupper()) / n_sent
    hedge_rate = sum(1 for w in words if w in HEDGING_WORDS) / total_words
    pos_count = sum(1 for w in words if w in POSITIVE_WORDS)
    fluency_score = min(2.0, (cap_rate * 1.0) + max(0, 1 - hedge_rate * 10) + min(0.5, pos_count * 0.1))

    total = length_score + richness_score + readability_score + relevance_score + fluency_score
    score_10 = round(total, 1)  # Already out of 10

    grade = 'A' if score_10 >= 8 else 'B' if score_10 >= 6 else 'C' if score_10 >= 4 else 'D' if score_10 >= 2 else 'F'

    feedback_parts = []
    if length_score < 1.5:
        feedback_parts.append("Try to write a more detailed answer (50-200 words ideal).")
    if richness_score < 1.0:
        feedback_parts.append("Use a wider variety of vocabulary.")
    if hedge_rate > 0.05:
        feedback_parts.append("Replace uncertain language ('maybe', 'I hope') with confident statements.")
    if relevance_score < 1.0:
        feedback_parts.append("Address the question more directly.")

    return {
        'quality_score': score_10,
        'grade': grade,
        'feedback': ' '.join(feedback_parts) if feedback_parts else 'Well-written, clear and relevant answer.',
        'dimensions': {
            'Length': round(length_score, 1),
            'Vocabulary': round(richness_score, 1),
            'Readability': round(readability_score, 1),
            'Relevance': round(relevance_score, 1),
            'Fluency': round(fluency_score, 1),
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# Plagiarism / Answer Similarity Detection (USP Feature)
# ─────────────────────────────────────────────────────────────────────────────
def _tfidf_vector(text: str, idf_dict: dict) -> dict:
    """Simple TF-IDF vector for cosine similarity without sklearn dependency at runtime."""
    words = re.findall(r'\b\w+\b', text.lower())
    total = max(1, len(words))
    tf = {}
    for w in words:
        tf[w] = tf.get(w, 0) + 1
    tfidf = {}
    for w, freq in tf.items():
        idf = idf_dict.get(w, math.log(100))  # Default IDF for unknown words
        tfidf[w] = (freq / total) * idf
    return tfidf


def cosine_similarity_texts(text1: str, text2: str) -> float:
    """
    Computes cosine similarity between two text responses.
    Returns 0.0 (completely different) to 1.0 (identical).
    """
    if not text1 or not text2:
        return 0.0

    words1 = set(re.findall(r'\b\w+\b', text1.lower()))
    words2 = set(re.findall(r'\b\w+\b', text2.lower()))

    # Jaccard similarity (faster alternative for our use case)
    intersection = words1 & words2
    union = words1 | words2
    if not union:
        return 0.0
    return round(len(intersection) / len(union), 3)


def check_plagiarism(new_answer: str, previous_answers: list) -> dict:
    """
    Checks a new answer against a list of previous answers for the same question.
    Returns similarity info and a flag if similarity exceeds threshold.

    Args:
        new_answer: The student's current answer text
        previous_answers: List of (student_username, answer_text) tuples from DB

    Returns:
        {
            'is_flagged': bool,
            'max_similarity': float (0-1),
            'similar_to': str or None (username of most similar)
            'all_scores': list of {username, similarity}
        }
    """
    if not new_answer or not previous_answers:
        return {'is_flagged': False, 'max_similarity': 0.0, 'similar_to': None, 'all_scores': []}

    scores = []
    for username, prev_text in previous_answers:
        sim = cosine_similarity_texts(new_answer, prev_text)
        scores.append({'username': username, 'similarity': sim})

    scores.sort(key=lambda x: x['similarity'], reverse=True)
    max_sim = scores[0]['similarity'] if scores else 0.0
    most_similar = scores[0]['username'] if scores and max_sim > 0.5 else None

    return {
        'is_flagged': max_sim >= 0.75,     # Flag if >75% similar
        'max_similarity': max_sim,
        'similar_to': most_similar,
        'all_scores': scores[:5]           # Top 5 most similar
    }


# ─────────────────────────────────────────────────────────────────────────────
# Peer Benchmarking (USP Feature)
# ─────────────────────────────────────────────────────────────────────────────
def compute_peer_percentiles(student_traits: dict, college_id: int = None) -> dict:
    """
    Computes where the student ranks on each trait vs peers in the same college.
    Uses saved ai_analysis_data from the database.

    Returns:
        {trait: {'percentile': float, 'label': str, 'college_avg': float}}
    """
    try:
        from apps.assessments.models import StudentResponse
        from apps.accounts.models import User

        # Get all descriptive responses in the same college
        qs = StudentResponse.objects.filter(
            question__question_type='DESCRIPTIVE',
            ai_analysis_data__isnull=False
        ).select_related('student_assessment__student')

        if college_id:
            qs = qs.filter(
                student_assessment__student__college_id=college_id
            )

        # Collect trait scores from all students
        college_traits = {t: [] for t in student_traits.keys()}
        for resp in qs:
            data = resp.ai_analysis_data or {}
            traits = data.get('traits', {})
            for t in college_traits:
                val = traits.get(t)
                if val is not None:
                    college_traits[t].append(float(val))

        result = {}
        for trait, my_score in student_traits.items():
            peer_scores = college_traits.get(trait, [])
            if not peer_scores:
                result[trait] = {'percentile': 50.0, 'label': 'Average', 'college_avg': my_score}
                continue

            below = sum(1 for s in peer_scores if s < my_score)
            percentile = round((below / len(peer_scores)) * 100, 1)
            college_avg = round(sum(peer_scores) / len(peer_scores), 1)

            if percentile >= 90:
                label = 'Top 10%'
            elif percentile >= 75:
                label = 'Top 25%'
            elif percentile >= 50:
                label = 'Above Average'
            elif percentile >= 25:
                label = 'Below Average'
            else:
                label = 'Needs Improvement'

            result[trait] = {'percentile': percentile, 'label': label, 'college_avg': college_avg}

        return result

    except Exception as e:
        logger.error(f"[Peer Benchmarking] Error: {e}")
        return {t: {'percentile': 50.0, 'label': 'N/A', 'college_avg': 0} for t in student_traits}


# ─────────────────────────────────────────────────────────────────────────────
# Extract NLP features (must match training feature extractor)
# ─────────────────────────────────────────────────────────────────────────────
def _extract_nlp_features_runtime(text: str):
    """Extracts the same hand-crafted NLP features used during training."""
    import numpy as np
    words = re.findall(r'\b\w+\b', text.lower())
    total = max(1, len(words))
    unique = len(set(words))
    sentences = [s.strip() for s in text.split('.') if s.strip()]
    n_sent = max(1, len(sentences))
    avg_sent_len = total / n_sent

    PLURAL_FIRST = {'we','our','us','ours','ourselves'}
    SINGULAR_FIRST = {'i','me','my','mine','myself'}

    f = []
    f.append(unique / total)
    f.append(avg_sent_len)
    f.append(min(n_sent, 10))
    f.append(min(total, 300))

    for trait in ['Creativity','Discipline','Teamwork','Confidence','Calmness']:
        pos = sum(1 for w in words if w in TRAIT_KEYWORDS[trait])
        neg = sum(1 for w in words if w in NEGATIVE_KEYWORDS.get(trait, []))
        f.append(pos / total)
        f.append(neg / total)

    cap_rate = sum(1 for s in sentences if s and s[0].isupper()) / n_sent
    f.append(cap_rate)
    plural_count = sum(1 for w in words if w in PLURAL_FIRST)
    singular_count = sum(1 for w in words if w in SINGULAR_FIRST)
    f.append(plural_count / total)
    f.append(singular_count / total)
    f.append(sum(1 for w in words if w in POSITIVE_WORDS) / total)
    f.append(sum(1 for w in words if w in HEDGING_WORDS) / total)

    return np.array([f], dtype=np.float32)


# ─────────────────────────────────────────────────────────────────────────────
# Core Analysis Function — 3-Tier Pipeline
# ─────────────────────────────────────────────────────────────────────────────
def analyze_text_response(text: str, trait_focus: str = '', question_text: str = '') -> dict:
    """
    Master analysis function. 3-tier AI pipeline:
      Tier 1: Cohere API         — most accurate NLP
      Tier 2: Custom ML Model    — hybrid TF-IDF + NLP features
      Tier 3: TextBlob Heuristic — always available

    Also runs:
      - Answer Quality Scoring
      - Personality → Role mapping (returned separately via traits)
    """
    default_traits = {'Creativity': 0, 'Discipline': 0, 'Teamwork': 0, 'Confidence': 0, 'Calmness': 0}

    if not text or not text.strip():
        return {
            'traits': default_traits,
            'feedback': 'No answer provided.',
            'word_count': 0,
            'grammar_score': 0,
            'quality': {'quality_score': 0, 'grade': 'F'},
            'source': 'none'
        }

    word_count = len(text.split())

    # Run answer quality scoring (always — no API needed)
    quality = score_answer_quality(text, question_text)

    # ── TIER 1: Cohere API ────────────────────────────────────────────────
    try:
        from apps.ai_engine.cohere_service import analyze_descriptive_with_cohere
        cohere_result = analyze_descriptive_with_cohere(text, trait_focus)
        if cohere_result:
            cohere_result['quality'] = quality
            cohere_result['source'] = 'cohere'
            return cohere_result
    except Exception as e:
        logger.warning(f"[AI Tier 1 - Cohere] {e}. Falling to Tier 2.")

    # ── TIER 2: Custom ML Model ───────────────────────────────────────────
    try:
        from scipy.sparse import hstack, csr_matrix
        ai_engine = apps.get_app_config('ai_engine')

        if ai_engine.ml_model and ai_engine.tfidf_vectorizer:
            # TF-IDF part
            X_tfidf = ai_engine.tfidf_vectorizer.transform([text])
            # NLP feature part
            X_nlp = csr_matrix(_extract_nlp_features_runtime(text))
            # Combine (must match training feature order)
            X_combined = hstack([X_tfidf, X_nlp])

            prediction = ai_engine.ml_model.predict(X_combined)[0]

            traits = {
                'Creativity': round(max(0.0, min(10.0, float(prediction[0]))), 1),
                'Discipline': round(max(0.0, min(10.0, float(prediction[1]))), 1),
                'Teamwork':   round(max(0.0, min(10.0, float(prediction[2]))), 1),
                'Confidence': round(max(0.0, min(10.0, float(prediction[3]))), 1),
                'Calmness':   round(max(0.0, min(10.0, float(prediction[4]))), 1),
            }

            return {
                'traits': traits,
                'word_count': word_count,
                'grammar_score': traits['Discipline'],
                'feedback': generate_trait_feedback(traits),
                'quality': quality,
                'source': 'ml_model'
            }
    except Exception as e:
        logger.warning(f"[AI Tier 2 - ML] {e}. Falling to Tier 3.")

    # ── TIER 3: TextBlob Heuristic ────────────────────────────────────────
    blob = TextBlob(text)
    words_list = [w.lower() for w in blob.words]
    total = max(1, len(words_list))
    unique = len(set(words_list))

    def kw_score(trait):
        pos = sum(1 for w in words_list if w in TRAIT_KEYWORDS[trait])
        neg = sum(1 for w in words_list if w in NEGATIVE_KEYWORDS.get(trait, []))
        return min(10, max(0, (pos / total) * 50 - neg * 1.5))

    # Vocabulary richness bonus
    richness = (unique / total) * 2

    creativity_score  = min(10, kw_score('Creativity') + richness)
    discipline_score  = min(10, kw_score('Discipline') + (1 if text[0].isupper() else 0))
    teamwork_score    = min(10, kw_score('Teamwork'))
    confidence_score  = min(10, kw_score('Confidence') + (blob.sentiment.polarity + 1) * 1.5)
    calmness_score    = min(10, kw_score('Calmness') + (1 - blob.sentiment.subjectivity) * 2)

    traits = {
        'Creativity': round(creativity_score, 1),
        'Discipline': round(discipline_score, 1),
        'Teamwork':   round(teamwork_score, 1),
        'Confidence': round(confidence_score, 1),
        'Calmness':   round(calmness_score, 1),
    }

    return {
        'traits': traits,
        'word_count': word_count,
        'grammar_score': round(discipline_score, 1),
        'feedback': generate_trait_feedback(traits),
        'quality': quality,
        'source': 'textblob'
    }


# ─────────────────────────────────────────────────────────────────────────────
# Trait-based feedback generator
# ─────────────────────────────────────────────────────────────────────────────
def generate_trait_feedback(traits: dict) -> str:
    """Generates a concise feedback string based on trait score pattern."""
    parts = []
    high = [t for t, v in traits.items() if v >= 7.5]
    low  = [t for t, v in traits.items() if v < 3.5]
    mid  = [t for t, v in traits.items() if 3.5 <= v < 7.5]

    if high:
        parts.append(f"Strong {', '.join(high[:2])}.")
    if low:
        parts.append(f"Consider developing {', '.join(low[:2])}.")
    if not parts:
        parts.append("Balanced behavioral profile.")

    return ' '.join(parts)
