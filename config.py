import os
from pathlib import Path

BASE_DIR = Path(__file__).parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "skin-cancer-app-secret-2024")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'app.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Uploads
    UPLOAD_FOLDER = BASE_DIR / "dermapp" / "static" / "uploads"
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # ML Model config
    # Active model: 'inceptionv3_finetuned' | 'inceptionv3_best' | 'mobilenetv2_finetuned'
    ACTIVE_MODEL = os.environ.get("ACTIVE_MODEL", "inceptionv3_finetuned")
    ENABLE_TTA = os.environ.get("ENABLE_TTA", "True") == "True"
    ENABLE_ENSEMBLE = os.environ.get("ENABLE_ENSEMBLE", "True") == "True"

    MODEL_PATHS = {
        "inceptionv3_finetuned": BASE_DIR / "skin_cancer_inceptionv3_finetuned.keras",
        "inceptionv3_best": BASE_DIR / "inceptionv3_best.keras",
        "mobilenetv2_finetuned": BASE_DIR / "skin_cancer_mobilenetv2_finetuned_best.keras",
    }

    # Doctor registration secret code
    DOCTOR_SECRET_CODE = os.environ.get("DOCTOR_SECRET_CODE", "DERM2024")
