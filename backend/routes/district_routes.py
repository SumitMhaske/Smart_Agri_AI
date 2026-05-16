import json
import os
from pathlib import Path

import requests
from flask import Blueprint, jsonify, request

district_blueprint = Blueprint("districts", __name__)

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
_DISTRICTS_PATH = _BACKEND_ROOT / "districts.json"


def _load_districts() -> dict:
    with open(_DISTRICTS_PATH, encoding="utf-8") as f:
        return json.load(f)


@district_blueprint.get("/districts")
def list_district_profiles():
    try:
        return jsonify(_load_districts())
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@district_blueprint.get("/weather")
def district_weather():
    name = request.args.get("district", "").strip()
    if not name:
        return jsonify({"error": "Query parameter 'district' is required."}), 400
    try:
        data = _load_districts()
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    profile = data.get(name)
    if profile is None:
        return jsonify({"error": f"Unknown district: {name}"}), 404

    lat = profile.get("lat")
    lon = profile.get("lon")
    api_key = os.environ.get("OPENWEATHER_API_KEY")

    if api_key and lat is not None and lon is not None:
        try:
            url = "https://api.openweathermap.org/data/2.5/weather"
            r = requests.get(
                url,
                params={
                    "lat": lat,
                    "lon": lon,
                    "appid": api_key,
                    "units": "metric",
                },
                timeout=15,
            )
            r.raise_for_status()
            w = r.json()
            return jsonify(
                {
                    "district": name,
                    "source": "openweathermap",
                    "description": w.get("weather", [{}])[0].get("description"),
                    "temp_c": w.get("main", {}).get("temp"),
                    "humidity": w.get("main", {}).get("humidity"),
                    "wind_m_s": w.get("wind", {}).get("speed"),
                }
            )
        except Exception as exc:
            return jsonify(
                {
                    "district": name,
                    "source": "fallback",
                    "note": f"OpenWeather failed ({exc}); using district averages.",
                    "temp_c": profile.get("temperature"),
                    "rainfall_mm_typical": profile.get("rainfall"),
                }
            )

    return jsonify(
        {
            "district": name,
            "source": "district_average",
            "temp_c": profile.get("temperature"),
            "rainfall_mm_typical": profile.get("rainfall"),
            "note": "Set OPENWEATHER_API_KEY for live weather.",
        }
    )
