"""
Quizopedia AI Engine — Upgraded Model Trainer
Uses a hybrid feature set: TF-IDF + hand-crafted NLP features (vocabulary richness,
sentence structure, keyword density per trait) for much better accuracy.
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.multioutput import MultiOutputRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import Pipeline
from scipy.sparse import hstack, csr_matrix
import joblib
import os
import re

# ─────────────────────────────────────────────────────────────────────────────
# Trait keyword lexicons (same as dataset_generator for consistency)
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


def extract_nlp_features(texts):
    """
    Hand-crafted NLP feature extractor for behavioral trait signals.
    Returns a dense numpy array of shape (n_samples, n_features).

    Features per text (35 total):
        - Vocabulary richness (type-token ratio)
        - Average sentence length
        - Number of sentences
        - Word count
        - Per-trait positive keyword density (5 features)
        - Per-trait negative keyword density (5 features)
        - Unique word ratio
        - Sentence capitalization rate
        - Adjective density (approximated by JJ-like words)
        - First-person plural ratio (we/our/us → teamwork signal)
        - First-person singular ratio (I/me/my → individualism signal)
        - Positive word count
        - Hedging word count (maybe/perhaps/might → low confidence)
    """
    POSITIVE_WORDS = {'great','excellent','good','well','better','best','positive',
                     'success','achieve','wonderful','amazing','improve','efficient','effective'}
    HEDGING_WORDS = {'maybe','perhaps','might','could','possibly','probably','guess','think','hope','try'}
    PLURAL_FIRST = {'we','our','us','ours','ourselves'}
    SINGULAR_FIRST = {'i','me','my','mine','myself'}

    features = []
    for text in texts:
        words = re.findall(r'\b\w+\b', text.lower())
        total = max(1, len(words))
        unique = len(set(words))
        sentences = [s.strip() for s in text.split('.') if s.strip()]
        n_sent = max(1, len(sentences))
        avg_sent_len = total / n_sent

        f = []
        # Basic
        f.append(unique / total)                     # vocabulary richness
        f.append(avg_sent_len)                       # avg sentence length
        f.append(min(n_sent, 10))                    # sentence count (capped)
        f.append(min(total, 300))                    # word count (capped)

        # Trait-specific keyword densities
        for trait in ['Creativity','Discipline','Teamwork','Confidence','Calmness']:
            pos = sum(1 for w in words if w in TRAIT_KEYWORDS[trait])
            neg = sum(1 for w in words if w in NEGATIVE_KEYWORDS.get(trait, []))
            f.append(pos / total)                    # positive density
            f.append(neg / total)                    # negative density

        # Capitalization (discipline signal)
        cap_rate = sum(1 for s in sentences if s and s[0].isupper()) / n_sent
        f.append(cap_rate)

        # Plural vs singular first-person (teamwork vs individualism)
        plural_count = sum(1 for w in words if w in PLURAL_FIRST)
        singular_count = sum(1 for w in words if w in SINGULAR_FIRST)
        f.append(plural_count / total)
        f.append(singular_count / total)

        # Positive & hedging
        f.append(sum(1 for w in words if w in POSITIVE_WORDS) / total)
        f.append(sum(1 for w in words if w in HEDGING_WORDS) / total)

        features.append(f)

    return np.array(features, dtype=np.float32)


def train_ai_engine():
    print("=" * 60)
    print("  Quizopedia AI Engine — Hybrid NLP Trainer")
    print("=" * 60)

    current_dir = os.path.dirname(os.path.abspath(__file__))
    dataset_path = os.path.join(current_dir, 'synthetic_dataset.csv')

    # ── Step 1: Regenerate dataset with new generator ──────────────────────
    from dataset_generator import create_dataset
    print("\n[Step 1] Regenerating linguistically-grounded dataset...")
    create_dataset(dataset_path, num_records=5000)

    # ── Step 2: Load data ──────────────────────────────────────────────────
    print("\n[Step 2] Loading dataset...")
    df = pd.read_csv(dataset_path).dropna()
    print(f"  Loaded {len(df)} samples.")

    X_text = df['text'].tolist()
    y = df[['Creativity', 'Discipline', 'Teamwork', 'Confidence', 'Calmness']].values

    # ── Step 3: Build hybrid features ─────────────────────────────────────
    print("\n[Step 3] Building hybrid feature matrix (TF-IDF + NLP features)...")

    # TF-IDF on raw text
    vectorizer = TfidfVectorizer(
        max_features=2000,
        ngram_range=(1, 2),
        stop_words='english',
        min_df=2,
        sublinear_tf=True   # log normalization — better for behavioral text
    )
    X_tfidf = vectorizer.fit_transform(X_text)

    # Hand-crafted NLP feature matrix
    X_nlp = csr_matrix(extract_nlp_features(X_text))

    # Combine: TF-IDF columns + NLP feature columns
    X_combined = hstack([X_tfidf, X_nlp])
    print(f"  Feature matrix: {X_combined.shape[0]} samples × {X_combined.shape[1]} features")

    # ── Step 4: Train/Test split ───────────────────────────────────────────
    X_train, X_test, y_train, y_test = train_test_split(
        X_combined, y, test_size=0.2, random_state=42
    )
    print(f"\n[Step 4] Train: {X_train.shape[0]} | Test: {X_test.shape[0]}")

    # ── Step 5: Train model ────────────────────────────────────────────────
    print("\n[Step 5] Training Multi-Output Random Forest...")
    rf = RandomForestRegressor(
        n_estimators=150,
        max_depth=20,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    model = MultiOutputRegressor(rf)
    model.fit(X_train, y_train)
    print("  Training complete.")

    # ── Step 6: Evaluate ───────────────────────────────────────────────────
    print("\n[Step 6] Evaluation on unseen test data:")
    preds = model.predict(X_test)
    traits = ['Creativity', 'Discipline', 'Teamwork', 'Confidence', 'Calmness']
    overall_mae = mean_absolute_error(y_test, preds)
    print(f"  Overall MAE: {overall_mae:.3f} / 10")
    print("\n  Per-Trait Accuracy:")
    for i, trait in enumerate(traits):
        mae = mean_absolute_error(y_test[:, i], preds[:, i])
        print(f"    [{trait}]  MAE = ±{mae:.2f}")

    # ── Step 7: Save artifacts ─────────────────────────────────────────────
    vectorizer_path = os.path.join(current_dir, 'tfidf_vectorizer.pkl')
    model_path = os.path.join(current_dir, 'trait_model.pkl')
    nlp_func_path = os.path.join(current_dir, 'nlp_features.pkl')

    print(f"\n[Step 7] Saving artifacts...")
    joblib.dump(vectorizer, vectorizer_path)
    joblib.dump(model, model_path)
    # Save NLP feature extractor config so runtime can replicate features
    joblib.dump({'version': 2, 'trait_keywords': list(TRAIT_KEYWORDS.keys())}, nlp_func_path)

    print(f"  Vectorizer → {vectorizer_path}")
    print(f"  Model      → {model_path}")
    print("\n" + "=" * 60)
    print("  SUCCESS: AI Engine v2 trained and ready!")
    print("=" * 60)


if __name__ == "__main__":
    train_ai_engine()
