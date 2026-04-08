"""
ML Predictor Module
===================
Handles model loading and inference for the Skin Cancer Detection app.

Preprocessing rules (from notebook):
  - InceptionV3 models: resize to (299, 299), apply preprocess_input (scales to [-1, 1])
  - MobileNetV2 models: resize to (224, 224), scale by /255.0

Class labels (HAM10000 with sklearn LabelEncoder alphabetical order):
  Index → Label
  0 → akiec  (Actinic Keratoses / Intraepithelial Carcinoma)
  1 → bcc    (Basal Cell Carcinoma)
  2 → bkl    (Benign Keratosis-like Lesions)
  3 → df     (Dermatofibroma)
  4 → mel    (Melanoma)
  5 → nv     (Melanocytic Nevi)
  6 → vasc   (Vascular Lesions)
"""

import json
import numpy as np
from PIL import Image
import tensorflow as tf
from flask import current_app

# ─── Class Metadata ────────────────────────────────────────────────────────────

CLASSES = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]

CLASS_INFO = {
    "akiec": {
        "label": "Actinic Keratoses",
        "risk": "Pre-cancerous",
        "color": "#f59e0b",
        "description": (
            "Actinic keratoses are rough, scaly patches caused by years of sun exposure. "
            "They are considered pre-cancerous and can develop into squamous cell carcinoma if untreated."
        ),
        "causes": ["Prolonged UV/sun exposure", "Fair skin tone", "History of sunburns", "Weakened immune system"],
        "recommendation": "Consult a dermatologist promptly. Treatment options include cryotherapy, topical creams, or laser therapy.",
    },
    "bcc": {
        "label": "Basal Cell Carcinoma",
        "risk": "Malignant",
        "color": "#ef4444",
        "description": (
            "Basal cell carcinoma is the most common type of skin cancer. It rarely spreads but can cause "
            "significant local tissue damage if not treated early."
        ),
        "causes": ["Cumulative UV exposure", "Fair skin", "Genetic predisposition", "Previous radiation therapy"],
        "recommendation": "Seek immediate dermatological evaluation. Surgical excision is the standard treatment.",
    },
    "bkl": {
        "label": "Benign Keratosis",
        "risk": "Benign",
        "color": "#22c55e",
        "description": (
            "Benign keratosis includes seborrheic keratoses and solar lentigines. "
            "These are harmless growths that appear with age and sun exposure."
        ),
        "causes": ["Age-related changes", "Sun exposure", "Genetic tendency", "Ethnicity"],
        "recommendation": "Usually no treatment needed. Monitor for changes in size, color, or texture.",
    },
    "df": {
        "label": "Dermatofibroma",
        "risk": "Benign",
        "color": "#22c55e",
        "description": (
            "Dermatofibromas are common, harmless fibrous nodules found mainly on the legs. "
            "They are non-cancerous and rarely require treatment."
        ),
        "causes": ["Minor skin injury or insect bite", "Unknown in most cases", "More common in women"],
        "recommendation": "No treatment required unless cosmetically bothersome. Surgical removal is an option.",
    },
    "mel": {
        "label": "Melanoma",
        "risk": "Highly Malignant",
        "color": "#dc2626",
        "description": (
            "Melanoma is the most dangerous form of skin cancer, arising from pigment-producing cells (melanocytes). "
            "Early detection is critical as it can spread to other organs rapidly."
        ),
        "causes": [
            "UV radiation exposure",
            "Family history of melanoma",
            "Multiple moles or atypical moles",
            "Weakened immune system",
            "Fair skin/light hair",
        ],
        "recommendation": "URGENT: Seek immediate medical attention. Early-stage melanoma is highly treatable with surgery.",
    },
    "nv": {
        "label": "Melanocytic Nevi (Mole)",
        "risk": "Benign",
        "color": "#22c55e",
        "description": (
            "Melanocytic nevi are common benign moles formed by clusters of pigmented cells. "
            "Most are completely harmless, though some may rarely develop into melanoma."
        ),
        "causes": ["Genetic factors", "Sun exposure during childhood", "Hormonal changes"],
        "recommendation": "Monitor using the ABCDE rule (Asymmetry, Border, Color, Diameter, Evolution). Annual skin checks recommended.",
    },
    "vasc": {
        "label": "Vascular Lesions",
        "risk": "Benign",
        "color": "#3b82f6",
        "description": (
            "Vascular lesions include angiomas, angiokeratomas, and pyogenic granulomas. "
            "They result from abnormal blood vessel formation and are usually benign."
        ),
        "causes": ["Abnormal blood vessel growth", "Injury or trauma", "Hormonal changes", "Genetic factors"],
        "recommendation": "Generally harmless. Laser therapy or surgical removal available if needed for cosmetic reasons.",
    },
}

# ─── Model Config ──────────────────────────────────────────────────────────────

MODEL_CONFIG = {
    "inceptionv3_finetuned": {"size": (299, 299), "preprocess": "inception"},
    "inceptionv3_best": {"size": (299, 299), "preprocess": "inception"},
    "mobilenetv2_finetuned": {"size": (224, 224), "preprocess": "rescale"},
}

# ─── Predictor Class ───────────────────────────────────────────────────────────

_predictor_instance = None


class SkinCancerPredictor:
    def __init__(self, model_configs: list, enable_tta: bool = False):
        self.model_configs = model_configs
        self.enable_tta = enable_tta
        self.models = []
        self._load_models()

    def _load_models(self):
        for config in self.model_configs:
            path = config["path"]
            try:
                print(f"[Predictor] Loading model: {path}")
                model = tf.keras.models.load_model(path)
                self.models.append({
                    "name": config["name"],
                    "model": model,
                    "preprocess_config": config["preprocess_config"]
                })
            except Exception as e:
                print(f"[Predictor] ERROR loading model {path}: {e}")

    def _preprocess(self, pil_image: Image.Image, config: dict) -> np.ndarray:
        target_size = config["size"]
        img = pil_image.convert("RGB").resize(target_size, Image.LANCZOS)
        img_array = np.array(img, dtype=np.float32)
        img_array = np.expand_dims(img_array, axis=0)

        # The notebook trained BOTH InceptionV3 and MobileNetV2 using ImageDataGenerator(rescale=1./255)
        # Therefore, we MUST scale to [0, 1] instead of [-1, 1] (which is what keras preprocess_input does)
        img_array = img_array / 255.0
        
        return img_array

    def _get_tta_images(self, pil_image: Image.Image) -> list:
        # Original, Flips, Rotations
        imgs = [
            pil_image,
            pil_image.transpose(Image.FLIP_LEFT_RIGHT),
            pil_image.transpose(Image.FLIP_TOP_BOTTOM),
            pil_image.rotate(90, expand=True),
            pil_image.rotate(-90, expand=True)
        ]
        return imgs

    def predict(self, pil_image: Image.Image, save_heatmap_path: str = None) -> dict:
        if not self.models:
            return {"error": "No models loaded"}

        try:
            images = self._get_tta_images(pil_image) if self.enable_tta else [pil_image]
            
            all_preds = []
            model_names = []
            
            for m in self.models:
                cfg = m["preprocess_config"]
                model_names.append(m["name"])
                for img in images:
                    arr = self._preprocess(img, cfg)
                    preds = m["model"].predict(arr, verbose=0)[0]
                    all_preds.append(preds)

            if save_heatmap_path:
                try:
                    from dermapp.ml.gradcam import generate_heatmap, save_gradcam_image
                    first_model = self.models[0]
                    arr_heatmap = self._preprocess(pil_image, first_model["preprocess_config"])
                    hm = generate_heatmap(first_model["model"], arr_heatmap)
                    save_gradcam_image(pil_image, hm, save_heatmap_path)
                except Exception as e:
                    print(f"[Predictor] Heatmap generation failed: {e}")

            # Average probabilities
            avg_preds = np.mean(all_preds, axis=0)
            
            pred_idx = int(np.argmax(avg_preds))
            pred_class = CLASSES[pred_idx]
            confidence = float(avg_preds[pred_idx])

            all_probs = {cls: float(prob) for cls, prob in zip(CLASSES, avg_preds)}
            info = CLASS_INFO[pred_class]

            suffix = []
            if self.enable_tta: suffix.append("TTA")
            if len(self.models) > 1: suffix.append("Ensemble")
            used_str = "+".join(model_names) + (f" ({', '.join(suffix)})" if suffix else "")

            return {
                "class": pred_class,
                "label": info["label"],
                "risk": info["risk"],
                "confidence": confidence,
                "confidence_pct": round(confidence * 100, 1),
                "color": info["color"],
                "description": info["description"],
                "causes": info["causes"],
                "recommendation": info["recommendation"],
                "all_probabilities": all_probs,
                "model_used": used_str,
            }
        except Exception as e:
            return {"error": str(e)}


def get_predictor() -> SkinCancerPredictor:
    global _predictor_instance
    if _predictor_instance is None:
        active_model = current_app.config["ACTIVE_MODEL"]
        enable_tta = current_app.config.get("ENABLE_TTA", False)
        enable_ensemble = current_app.config.get("ENABLE_ENSEMBLE", False)
        
        configs = []
        configs.append({
            "name": active_model,
            "path": str(current_app.config["MODEL_PATHS"][active_model]),
            "preprocess_config": MODEL_CONFIG.get(active_model, {"size": (299, 299), "preprocess": "inception"})
        })
        
        if enable_ensemble:
            # If inception is active, add mobilenet, else add inception
            sec_name = "mobilenetv2_finetuned" if "inception" in active_model else "inceptionv3_finetuned"
            configs.append({
                "name": sec_name,
                "path": str(current_app.config["MODEL_PATHS"][sec_name]),
                "preprocess_config": MODEL_CONFIG[sec_name]
            })
            
        _predictor_instance = SkinCancerPredictor(configs, enable_tta=enable_tta)
    return _predictor_instance
