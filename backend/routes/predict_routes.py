import numpy as np
import tensorflow as tf
from flask import Blueprint, current_app, jsonify, request

# Import profit service for enhanced recommendations
from services.profit_service import rank_crops_by_profit, is_district_supported
# Import crop override service for realistic recommendations
from services.crop_override_service import get_realistic_crops, is_district_supported as is_override_supported

predict_blueprint = Blueprint("predict", __name__)

# Feature keys including humidity for the 7-feature requirement
FEATURE_KEYS = ("n", "p", "k", "temperature", "humidity", "ph", "rainfall")

# --- MAHARASHTRA SPECIFIC MAPPING ---
DISEASE_LABELS = {
    0: "Cotton - Bacterial Blight (Karpa)",
    1: "Cotton - Wilt (Ubhalne)",
    2: "Cotton - Healthy",
    3: "Rice - Brown Spot",
    4: "Rice - Healthy",
    5: "Rice - Blast (Tudtude)",
    6: "Sugarcane - Healthy",
    7: "Sugarcane - Mosaic Virus",
    8: "Sugarcane - Red Rot (Kanyal)",
    9: "Sugarcane - Rust (Tambera)",
    10: "Wheat - Healthy",
    11: "Wheat - Septoria",
    12: "Wheat - Rust (Tambera)"
}

DISEASE_ANALYSIS = {
    "Cotton - Bacterial Blight (Karpa)": {
        "cause": "High humidity and continuous rain in Vidarbha region.",
        "measures": "Spray Streptocycline (0.01%) + Copper Oxychloride (0.25%).",
        "why": "Bacterial pathogens spreading through water splashes."
    },
    "Sugarcane - Red Rot (Kanyal)": {
        "cause": "Infected seed material or water-logged fields in Western MH.",
        "measures": "Remove infected canes. Use certified healthy seed setts.",
        "why": "Fungal infection thriving in moist soil conditions."
    },
    "Rice - Blast (Tudtude)": {
        "cause": "Low night temperatures and high nitrogen use in Konkan/Pune.",
        "measures": "Spray Tricyclazole (0.6g/L) or Carbendazim (1g/L).",
        "why": "Spore germination favored by cool morning dew."
    }
}

def preprocess_uploaded_image(image_bytes: bytes) -> np.ndarray:
    img = tf.io.decode_image(image_bytes, channels=3, expand_animations=False)
    img.set_shape([None, None, 3])
    img = tf.image.resize(img, [224, 224])
    img = tf.cast(img, tf.float32) / 255.0
    return np.expand_dims(img.numpy(), axis=0)

def _apply_district_climate(payload: dict) -> dict:
    merged = {**payload}
    district = merged.get("district")
    if not district or not isinstance(district, str):
        return merged
    name = district.strip()
    climate = current_app.config.get("MAHARASHTRA_DISTRICT_CLIMATE", {}).get(name)
    if climate is not None:
        merged["rainfall"] = float(climate["rainfall"])
        merged["temperature"] = float(climate["temperature"])
    if merged.get("humidity") is None:
        merged["humidity"] = 80.0
    return merged

def _features_from_payload(payload: dict):
    payload = _apply_district_climate(payload)
    try:
        row = [
            float(payload.get("n", 0)),
            float(payload.get("p", 0)),
            float(payload.get("k", 0)),
            float(payload.get("temperature", 25.0)),
            float(payload.get("humidity", 80.0)),
            float(payload.get("ph", 6.5)),
            float(payload.get("rainfall", 800.0))
        ]
    except (TypeError, ValueError):
        return None, "All soil parameters must be numeric."
    return np.asarray([row], dtype=np.float32), None

def _predict_crop_impl():
    crop_model = current_app.config.get("CROP_MODEL")
    if crop_model is None:
        return jsonify({"error": "Crop model not loaded"}), 503

    payload = request.get_json(silent=True) or {}
    x, err = _features_from_payload(payload)
    if err: return jsonify({"error": err}), 400

    try:
        # Fetching Top 5 Recommendations from ML model
        probs = crop_model.predict_proba(x)[0]
        classes = crop_model.classes_
        top_5_idx = np.argsort(probs)[-5:][::-1]

        # Extract crop names from ML predictions
        ml_crop_names = [str(classes[i]).capitalize() for i in top_5_idx]
        
        # Get district information for realistic crop filtering
        district = payload.get("district", "").strip()
        
        # Apply realistic crop override if district is supported
        if district and is_override_supported(district):
            try:
                realistic_crops = get_realistic_crops(district, ml_crop_names)
                # Update crop names to realistic ones
                ml_crop_names = realistic_crops
            except Exception as e:
                print(f"Error in crop override: {e}")
                # Continue with original ML predictions if override fails
        
        # Check if profit data is available for the district
        if district and is_district_supported(district):
            # Enhance recommendations with profit ranking
            enhanced_recommendations = rank_crops_by_profit(ml_crop_names, district)
            
            # Add confidence and suitability from original ML predictions
            for i, enhanced_rec in enumerate(enhanced_recommendations):
                if i < len(top_5_idx):
                    idx = top_5_idx[i]
                    enhanced_rec["confidence"] = f"{probs[idx]*100:.1f}%"
                    enhanced_rec["suitability"] = "High" if probs[idx] > 0.4 else "Moderate"
            
            return jsonify({
                "recommendations": enhanced_recommendations,
                "best_fit": enhanced_recommendations[0]["crop"] if enhanced_recommendations else ml_crop_names[0],
                "enhanced_with_profit": True,
                "district": district,
                "realistic_crops": True
            })
        else:
            # Fallback to original ML recommendations if no profit data
            recommendations = []
            for i, crop_name in enumerate(ml_crop_names):
                recommendations.append({
                    "crop": crop_name,
                    "confidence": f"{probs[top_5_idx[i]]*100:.1f}%" if i < len(top_5_idx) else "N/A",
                    "suitability": "High" if (i < len(top_5_idx) and probs[top_5_idx[i]] > 0.4) else "Moderate",
                    "expected_profit": 0,
                    "tips": ["Profitability data not available for this district"],
                    "reason": "ML recommendation based on soil and climate suitability"
                })

            return jsonify({
                "recommendations": recommendations,
                "best_fit": recommendations[0]["crop"],
                "enhanced_with_profit": False,
                "district": district or "Unknown",
                "realistic_crops": bool(district and is_override_supported(district))
            })
            
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

def _predict_disease_impl():
    disease_model = current_app.config.get("DISEASE_MODEL")
    if disease_model is None:
        return jsonify({"error": "Disease model not loaded"}), 503

    file = request.files.get("image") or request.files.get("file")
    if not file: return jsonify({"error": "No image provided"}), 400

    try:
        batch = preprocess_uploaded_image(file.read())
        preds = disease_model.predict(batch, verbose=0)
        idx = int(np.argmax(preds))
        
        name = DISEASE_LABELS.get(idx, "Unknown")
        analysis = DISEASE_ANALYSIS.get(name, {
            "cause": "Information not available.",
            "measures": "Consult local agri-expert.",
            "why": "Generic stress detected."
        })

        if "Healthy" in name:
            analysis = {"cause": "Good care.", "measures": "None.", "why": "Healthy plant."}

        return jsonify({
            "disease": name,
            "why_occurred": analysis["why"],
            "measures": analysis["measures"],
            "cause_details": analysis["cause"],
            "confidence": f"{float(np.max(preds))*100:.1f}%"
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

# Endpoints
@predict_blueprint.post("/predict-crop")
def predict_crop(): return _predict_crop_impl()

@predict_blueprint.post("/predict-disease")
def predict_disease(): return _predict_disease_impl()
