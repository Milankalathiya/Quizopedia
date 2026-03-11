"""
Enhanced Dataset Generator for Quizopedia AI Engine
Generates linguistically-grounded training data with real NLP features.
Each sample has rich ground-truth trait scores based on actual linguistic signals.
"""
import csv
import random
import os
import re

# ─────────────────────────────────────────────────────────────────────────────
# Trait keyword lexicons — carefully curated behavioral language signals
# ─────────────────────────────────────────────────────────────────────────────
TRAIT_KEYWORDS = {
    'Creativity': [
        'innovative', 'design', 'imagine', 'unique', 'create', 'brainstorm',
        'novel', 'vision', 'invent', 'original', 'explore', 'experiment',
        'adapt', 'solution', 'creative', 'artistic', 'unconventional', 'idea',
        'prototype', 'ideate', 'reimagine', 'craft', 'lateral', 'synthesize'
    ],
    'Discipline': [
        'organize', 'schedule', 'routine', 'punctual', 'deadline', 'focus',
        'commit', 'structure', 'plan', 'prepare', 'consistent', 'detail',
        'process', 'systematic', 'methodical', 'track', 'review', 'maintain',
        'goal', 'milestone', 'checklist', 'prioritize', 'efficient', 'strategy'
    ],
    'Teamwork': [
        'we', 'team', 'share', 'help', 'collaborate', 'together', 'group',
        'partner', 'support', 'listen', 'discuss', 'cooperate', 'assist',
        'communicate', 'collective', 'contribute', 'delegate', 'unity',
        'consensus', 'inclusive', 'respect', 'peer', 'coordinate', 'joint'
    ],
    'Confidence': [
        'will', 'can', 'definitely', 'sure', 'certain', 'achieve', 'success',
        'lead', 'decide', 'overcome', 'proud', 'strong', 'capable', 'guarantee',
        'excel', 'confident', 'believe', 'commit', 'drive', 'ambitious',
        'determined', 'assertive', 'persevere', 'accomplish', 'master'
    ],
    'Calmness': [
        'calm', 'relax', 'patient', 'steady', 'breathe', 'peaceful',
        'methodical', 'composed', 'manage', 'handle', 'analyze', 'observe',
        'cool', 'collected', 'balanced', 'rational', 'thoughtful', 'measured',
        'deliberate', 'controlled', 'resilient', 'grounded', 'stable', 'mindful'
    ]
}

NEGATIVE_KEYWORDS = {
    'Discipline': ['late', 'messy', 'forget', 'skip', 'ignore', 'procrastinate', 'delay', 'miss'],
    'Teamwork': ['alone', 'myself', 'solo', 'argue', 'stubborn', 'disagree', 'conflict', 'isolate'],
    'Confidence': ['maybe', 'guess', 'afraid', 'fail', 'weak', 'unsure', 'doubt', 'hesitate', 'scared'],
    'Calmness': ['worry', 'hate', 'panic', 'stress', 'fear', 'nervous', 'impossible', 'angry', 'overwhelmed', 'rush', 'frustrated'],
    'Creativity': ['copy', 'repeat', 'boring', 'standard', 'conventional', 'routine', 'plain']
}

# ─────────────────────────────────────────────────────────────────────────────
# Rich sentence templates — more realistic than old single-template approach
# ─────────────────────────────────────────────────────────────────────────────
SENTENCE_TEMPLATES = {
    'Creativity': [
        "I love to {verb} and {verb2} new ideas that challenge the conventional {noun}.",
        "My approach to problem-solving involves {adjective} thinking and {verb}ing new {noun}.",
        "I believe in exploring {adjective} {noun} and brainstorming unconventional approaches.",
        "When I face a challenge, I try to {verb} with creativity and design {adjective} {noun}.",
    ],
    'Discipline': [
        "I always maintain a detailed {noun} and follow my {noun2} consistently to meet deadlines.",
        "My work is organized around clear goals, structured {noun}, and punctual delivery.",
        "I prepare thoroughly, track my progress, and review my work systematically.",
        "I commit to my schedule and never miss a deadline because I prioritize planning.",
    ],
    'Teamwork': [
        "We worked together as a team to {verb} the project successfully.",
        "I always support my teammates and collaborate closely to achieve our shared goals.",
        "In our group, I listen carefully, share my ideas, and help my peers when needed.",
        "Together with my colleagues, I contributed to our collective success by communicating clearly.",
    ],
    'Confidence': [
        "I am confident I can achieve this goal because I have the skills and determination.",
        "I will definitely succeed in this role — I am certain of my capabilities.",
        "I believe in myself and my ability to lead and overcome any challenge.",
        "I can accomplish this and I am proud of the strong results I have delivered.",
    ],
    'Calmness': [
        "I remain calm and composed even under pressure, analyzing each situation carefully.",
        "I handle stress by breathing, staying methodical, and observing before acting.",
        "I stay balanced and patient, taking a rational approach to every problem.",
        "My collected and steady mindset helps me manage difficult situations effectively.",
    ],
    'neutral': [
        "I approach my work with dedication and try to do my best every day.",
        "In my experience, focusing on the task helps me achieve satisfactory results.",
        "I generally follow the instructions provided and complete my assignments on time.",
        "Hard work and perseverance are important values I try to demonstrate.",
    ]
}

VERBS = ['create', 'develop', 'explore', 'design', 'build', 'solve', 'innovate', 'improve', 'implement']
VERBS2 = ['refine', 'test', 'prototype', 'iterate', 'enhance', 'adapt', 'craft']
ADJECTIVES = ['creative', 'innovative', 'unique', 'original', 'novel', 'thoughtful', 'strategic']
NOUNS = ['solution', 'approach', 'framework', 'concept', 'system', 'design', 'model']
NOUNS2 = ['schedule', 'checklist', 'plan', 'strategy', 'template', 'workflow']


def _fill_template(template):
    return (template
        .replace('{verb}', random.choice(VERBS))
        .replace('{verb2}', random.choice(VERBS2))
        .replace('{adjective}', random.choice(ADJECTIVES))
        .replace('{noun}', random.choice(NOUNS))
        .replace('{noun2}', random.choice(NOUNS2)))


def generate_paragraph(primary_trait, secondary_trait=None, intensity='high', length='medium'):
    """Generate a realistic multi-sentence paragraph with trait-oriented language."""
    sentences = []
    num_sentences = {'short': 2, 'medium': 3, 'long': 4}.get(length, 3)

    # Primary trait sentences
    primary_templates = SENTENCE_TEMPLATES.get(primary_trait, SENTENCE_TEMPLATES['neutral'])
    for _ in range(num_sentences - 1):
        t = random.choice(primary_templates)
        sentences.append(_fill_template(t))

    # Secondary trait or neutral
    if secondary_trait and secondary_trait in SENTENCE_TEMPLATES:
        t = random.choice(SENTENCE_TEMPLATES[secondary_trait])
        sentences.append(_fill_template(t))
    else:
        sentences.append(_fill_template(random.choice(SENTENCE_TEMPLATES['neutral'])))

    # Inject negative keywords for low intensity
    if intensity == 'low':
        neg_words = NEGATIVE_KEYWORDS.get(primary_trait, [])
        if neg_words:
            neg = random.choice(neg_words)
            sentences[0] = f"I {neg} sometimes and struggle to maintain focus."

    # Randomize sentence order
    random.shuffle(sentences)
    return ' '.join(sentences)


def score_text(text, profile_type):
    """
    Compute ground-truth trait scores using linguistic signals.
    More accurate than the old keyword-count-only approach.
    """
    text_lower = text.lower()
    words = re.findall(r'\b\w+\b', text_lower)
    total_words = max(1, len(words))
    unique_words = len(set(words))

    scores = {}
    for trait, keywords in TRAIT_KEYWORDS.items():
        pos_count = sum(1 for w in words if w in keywords)
        neg_count = sum(1 for w in words if w in NEGATIVE_KEYWORDS.get(trait, []))

        # Keyword density score (0-7 range)
        density = (pos_count / total_words) * 100
        kw_score = min(7.0, density * 1.5)

        # Vocabulary richness bonus (0-2 range)
        richness_bonus = min(2.0, (unique_words / total_words) * 3)

        # Sentence structure bonus (0-1)
        sentences = [s.strip() for s in text.split('.') if s.strip()]
        avg_len = sum(len(s.split()) for s in sentences) / max(1, len(sentences))
        structure_bonus = 1.0 if 8 <= avg_len <= 25 else 0.0

        # Negative penalty
        neg_penalty = neg_count * 1.5

        raw = kw_score + richness_bonus + structure_bonus - neg_penalty

        # Profile-type boosts to create realistic variation
        boosts = {
            'leader':      {'Confidence': 2.5, 'Teamwork': 1.5},
            'creator':     {'Creativity': 2.5, 'Calmness': 1.0},
            'organizer':   {'Discipline': 2.5, 'Calmness': 1.5},
            'team_player': {'Teamwork': 2.5, 'Discipline': 1.0},
            'stressed':    {'Confidence': -2.0, 'Calmness': -3.0},
            'poor':        {'Discipline': -1.5, 'Teamwork': -1.5, 'Creativity': -1.0},
            'balanced':    {}
        }
        boost = boosts.get(profile_type, {}).get(trait, 0)
        raw += boost

        # Add small Gaussian noise for dataset diversity
        noise = random.gauss(0, 0.4)
        final = max(0.0, min(10.0, raw + noise))
        scores[trait] = round(final, 1)

    return scores


PROFILES = {
    'leader':      ('Confidence', 'Teamwork',   'high', 'medium'),
    'creator':     ('Creativity', 'Calmness',   'high', 'long'),
    'organizer':   ('Discipline', 'Calmness',   'high', 'medium'),
    'team_player': ('Teamwork',   'Discipline', 'high', 'medium'),
    'stressed':    ('Calmness',   None,          'low',  'short'),
    'poor':        ('Teamwork',   'Discipline', 'low',  'short'),
    'balanced':    ('neutral',    None,          'high', 'medium'),
}


def generate_entry():
    profile = random.choice(list(PROFILES.keys()))
    primary, secondary, intensity, length = PROFILES[profile]
    text = generate_paragraph(primary, secondary, intensity, length)
    scores = score_text(text, profile)
    return text, scores


def create_dataset(filename, num_records=5000):
    print(f"[Dataset] Generating {num_records} linguistically-grounded training samples...")
    headers = ['text', 'Creativity', 'Discipline', 'Teamwork', 'Confidence', 'Calmness']

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for i in range(num_records):
            text, scores = generate_entry()
            writer.writerow([
                text,
                scores['Creativity'], scores['Discipline'], scores['Teamwork'],
                scores['Confidence'], scores['Calmness']
            ])
            if (i + 1) % 500 == 0:
                print(f"  ...{i + 1}/{num_records} samples generated")

    print(f"[Dataset] Saved to {filename}")


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    output_file = os.path.join(current_dir, 'synthetic_dataset.csv')
    create_dataset(output_file, num_records=5000)
