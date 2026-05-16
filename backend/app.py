"""
ADAIS Flask application — Localized for Maharashtra Districts.
Final Integration: Crops, Disease Detection, Satellite Health, AI Assistant.
"""

from __future__ import annotations

import pickle
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

# Blueprints
from routes.district_routes import district_blueprint
from routes.health_routes import health_blueprint
from routes.predict_routes import predict_blueprint
from routes.satellite_routes import satellite_blueprint
from routes.voice_routes import assistant_blueprint

# Services
from services.satellite_service import get_ndvi_at_coordinates
from utils.error_handlers import register_error_handlers
from utils.keras_load_compat import load_keras_h5


# ---------------- MODEL PATHS ----------------
_MODELS_DIR = Path(__file__).resolve().parent / "models"
_CROP_MODEL_PATH = _MODELS_DIR / "crop_model.pkl"
_DISEASE_MODEL_PATH = _MODELS_DIR / "disease_model.h5"


# ---------------- CLIMATE DATA ----------------
MAHARASHTRA_DISTRICT_CLIMATE = {
    "Pune": {"rainfall": 750.0, "temperature": 24.5},
    "Kolhapur": {"rainfall": 1100.0, "temperature": 26.0},
    "Nashik": {"rainfall": 1030.0, "temperature": 23.8},
    "Nagpur": {"rainfall": 1200.0, "temperature": 27.2},
}


# ---------------- LOAD MODELS ----------------
def load_crop_model():
    try:
        with open(_CROP_MODEL_PATH, "rb") as f:
            return pickle.load(f), None
    except Exception as e:
        return None, str(e)


def load_disease_model():
    try:
        model = load_keras_h5(_DISEASE_MODEL_PATH)
        return model, None
    except Exception as e:
        return None, str(e)


# ---------------- CREATE APP ----------------
def create_app() -> Flask:
    app = Flask(__name__)

    # ✅ FIX CORS (IMPORTANT)
    CORS(
        app,
        resources={r"/api/*": {"origins": "*"}},
        supports_credentials=True
    )

    # ---------------- LOAD MODELS ----------------
    crop_model, crop_err = load_crop_model()
    disease_model, disease_err = load_disease_model()

    app.config["CROP_MODEL"] = crop_model
    app.config["CROP_MODEL_ERROR"] = crop_err
    app.config["DISEASE_MODEL"] = disease_model
    app.config["DISEASE_MODEL_ERROR"] = disease_err
    app.config["MAHARASHTRA_DISTRICT_CLIMATE"] = MAHARASHTRA_DISTRICT_CLIMATE

    # ---------------- REGISTER BLUEPRINTS ----------------
    app.register_blueprint(health_blueprint, url_prefix="/api")
    app.register_blueprint(district_blueprint, url_prefix="/api")
    app.register_blueprint(predict_blueprint, url_prefix="/api")
    app.register_blueprint(satellite_blueprint, url_prefix="/api")

    # ✅ FIX: Ensure assistant also under /api
    app.register_blueprint(assistant_blueprint, url_prefix="/api")

    register_error_handlers(app)

    # ---------------- SATELLITE HEALTH ROUTE ----------------
    @app.route("/api/get-health", methods=["POST"])
    def get_health():
        data = request.get_json(silent=True) or {}

        lat = data.get("lat")
        lon = data.get("lon")

        if lat is None or lon is None:
            return jsonify({"error": "lat and lon required"}), 400

        try:
            lat = float(lat)
            lon = float(lon)

            result = get_ndvi_at_coordinates(lat, lon)

            if result.get("status") == "error":
                return jsonify({"error": result.get("message")}), 503

            return jsonify(result)

        except ValueError:
            return jsonify({"error": "Invalid coordinates"}), 400

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ---------------- HEALTH CHECK ----------------
    @app.route("/api/health-check", methods=["GET"])
    def health_check():
        return jsonify({"status": "OK", "message": "Server running"}), 200

    return app


# ---------------- RUN ----------------
if __name__ == "__main__":
    app = create_app()

    print("🚀 Server running at http://127.0.0.1:5001")
    print("📡 Assistant endpoint: http://127.0.0.1:5001/api/assistant")

    app.run(debug=True, port=5001)