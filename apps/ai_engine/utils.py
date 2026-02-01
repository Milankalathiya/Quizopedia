from textblob import TextBlob
import re

def analyze_text_response(text):
    """
    Analyzes student's text response using TextBlob to extract 5 Behavioral Traits.
    Returns a dictionary of scores (0-10 or percentage).
    """
    if not text or not text.strip():
        return {
            'traits': {
                'Creativity': 0,
                'Discipline': 0,
                'Teamwork': 0,
                'Confidence': 0,
                'Calmness': 0
            },
            'feedback': "No answer provided."
        }

    blob = TextBlob(text)
    lower_text = text.lower()
    words = blob.words
    word_count = len(words)
    
    # 1. CREATIVITY
    # Measure: Vocabulary richness, adjective usage
    unique_words = len(set(words))
    adjectives = [w for w, tag in blob.tags if tag.startswith('JJ')]
    # Ratio of unique words + adjective usage
    creativity_score = min(10, ((unique_words / max(1, word_count)) * 5) + (len(adjectives) / max(1, word_count) * 10))

    # 2. DISCIPLINE
    # Measure: Grammar (capitalization), no slang (heuristic)
    grammar_check_score = 10
    for sentence in blob.sentences:
        if not sentence[0].isupper():
            grammar_check_score -= 2 # Penalty for lowercase start
    discipline_score = max(0, grammar_check_score)

    # 3. TEAMWORK
    # Measure: Keywords scan
    team_keywords = ['we', 'team', 'share', 'help', 'collaborate', 'together', 'group', 'partner', 'support', 'listen']
    team_count = sum(1 for w in words if w.lower() in team_keywords)
    teamwork_score = min(10, team_count * 2.5) # 4 keywords = 10/10

    # 4. CONFIDENCE
    # Measure: Sentiment polarity + assertive keywords
    assertive_keywords = ['will', 'can', 'definitely', 'sure', 'certain', 'achieve', 'success']
    assertive_count = sum(1 for w in words if w.lower() in assertive_keywords)
    # Sentiment -1 to 1 -> map to 0-5. Assertive -> 0-5
    polarity_mapped = (blob.sentiment.polarity + 1) * 2.5 
    confidence_score = min(10, polarity_mapped + (assertive_count * 1.5))

    # 5. CALMNESS
    # Measure: Low subjectivity (objective), avoid stress words
    stress_keywords = ['worry', 'hate', 'panic', 'fail', 'bad', 'stress', 'fear', 'nervous', 'impossible']
    stress_count = sum(1 for w in words if w.lower() in stress_keywords)
    # Lower subjectivity = Higher calmness
    subjectivity_score = blob.sentiment.subjectivity # 0 (objective) to 1 (subjective)
    calm_base = (1 - subjectivity_score) * 10 
    calmness_score = max(0, calm_base - (stress_count * 2))

    return {
        'traits': {
            'Creativity': round(creativity_score, 1),
            'Discipline': round(discipline_score, 1),
            'Teamwork': round(teamwork_score, 1),
            'Confidence': round(confidence_score, 1),
            'Calmness': round(calmness_score, 1)
        },
        'word_count': word_count,
        'grammer_score': discipline_score, # Keeping for legacy template support if needed
        'feedback': generate_trait_feedback(creativity_score,  teamwork_score)
    }

def generate_trait_feedback(creativity, teamwork):
    feedback = []
    if creativity > 7:
        feedback.append("Shows creative thinking.")
    if teamwork > 7:
        feedback.append("Strong team player.")
    elif teamwork < 4:
        feedback.append("Could focus more on collaboration.")
        
    return " ".join(feedback) if feedback else "Balanced response."
