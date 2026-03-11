import os
import joblib
import logging
from django.apps import AppConfig

logger = logging.getLogger(__name__)

class AiEngineConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.ai_engine'
    
    # Store ML model instances in memory when the app loads (USP Feature)
    ml_model = None
    tfidf_vectorizer = None

    def ready(self):
        """
        Loads the pre-trained ML models on server startup.
        By loading it once here, we prevent server latency during high-traffic exams.
        """
        model_dir = os.path.join(os.path.dirname(__file__), 'ml')
        model_path = os.path.join(model_dir, 'trait_model.pkl')
        vectorizer_path = os.path.join(model_dir, 'tfidf_vectorizer.pkl')

        try:
            if os.path.exists(model_path) and os.path.exists(vectorizer_path):
                # Validate file sizes first (corrupt files are often 0 or tiny)
                model_size = os.path.getsize(model_path)
                vec_size = os.path.getsize(vectorizer_path)
                if model_size < 1000 or vec_size < 1000:
                    print("[Quizopedia AI] Warning: Model files appear corrupt (too small). Skipping load.")
                    return
                self.ml_model = joblib.load(model_path)
                self.tfidf_vectorizer = joblib.load(vectorizer_path)
                print("[Quizopedia AI] Custom ML Engine loaded successfully into memory.")
            else:
                print("[Quizopedia AI] Notice: ML models not found. Run: python apps/ai_engine/ml/train_model.py")
        except Exception as e:
            logger.error(f"[Quizopedia AI] Error loading ML models: {e}")
            print("[Quizopedia AI] ML model load failed — falling back to TextBlob heuristic. Retrain with train_model.py")
            self.ml_model = None
            self.tfidf_vectorizer = None

