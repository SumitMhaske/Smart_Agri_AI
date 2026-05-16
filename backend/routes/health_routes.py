from flask import Blueprint, current_app, jsonify

health_blueprint = Blueprint("health", __name__)


@health_blueprint.get("/health")
def health_check():
    crop_ok = current_app.config.get("CROP_MODEL") is not None
    disease_ok = current_app.config.get("DISEASE_MODEL") is not None
    return jsonify(
        {
            "status": "ok",
            "service": "adais-backend",
            "crop_model_loaded": crop_ok,
            "disease_model_loaded": disease_ok,
            "crop_model_error": current_app.config.get("CROP_MODEL_ERROR"),
            "disease_model_error": current_app.config.get("DISEASE_MODEL_ERROR"),
        }
    )
