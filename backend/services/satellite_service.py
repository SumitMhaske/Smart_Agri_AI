"""
Sentinel-2 NDVI via Google Earth Engine with Farmer-Friendly Analysis.
"""

from __future__ import annotations

import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import ee
from dotenv import load_dotenv

load_dotenv()

_BACKEND_DIR = Path(__file__).resolve().parent.parent

# --- CONFIGURATION ---
# Replace with your actual service account email if not in .env
SERVICE_ACCOUNT = os.environ.get("GEE_SERVICE_ACCOUNT", "agri-ai-service@my-agri-project-492016.iam.gserviceaccount.com")
# Ensure the slash direction is consistent for Windows
KEY_FILE = os.environ.get("GEE_KEY_FILE", str(_BACKEND_DIR / "gee-key.json"))

SENTINEL2_COLLECTION = "COPERNICUS/S2_SR_HARMONIZED"
CLOUD_MAX_PERCENT = 15  # Increased slightly to ensure data availability in MH
LOOKBACK_DAYS = 45      # Increased lookback to find cloud-free scenes

_gee_initialized = False

def initialize_gee() -> None:
    global _gee_initialized
    if _gee_initialized:
        return

    key = Path(KEY_FILE).resolve()
    try:
        if SERVICE_ACCOUNT and key.is_file():
            credentials = ee.ServiceAccountCredentials(SERVICE_ACCOUNT, str(key))
            ee.Initialize(credentials)
            print("✅ Google Earth Engine Initialized Successfully")
        else:
            raise RuntimeError(f"JSON Key missing or Service Account not set. Path: {key}")
        _gee_initialized = True
    except Exception as exc:
        raise RuntimeError(f"Earth Engine initialization failed: {exc}")

def get_ndvi_analysis(score: float) -> Dict[str, str]:
    """Translates NDVI score into farmer-friendly status and advice."""
    if score > 0.7:
        return {
            "label": "Excellent Growth (Purnpane Hirve)",
            "description": "The crop is very healthy with high chlorophyll density.",
            "advice": "Maintain current irrigation. No immediate fertilizer needed."
        }
    elif score > 0.4:
        return {
            "label": "Moderate Growth (Madhyam)",
            "description": "Standard growth detected. Some minor stress or uneven canopy.",
            "advice": "Check for moisture stress or early signs of nutrient deficiency."
        }
    elif score > 0.2:
        return {
            "label": "Low / Stressed (Kami Vadh)",
            "description": "Vegetation is sparse. Plants may be suffering from pests or lack of water.",
            "advice": "Immediate field inspection recommended. Check for pest attacks."
        }
    else:
        return {
            "label": "Barren / Non-Vegetated",
            "description": "No significant green vegetation detected at this point.",
            "advice": "Check for seed germination or soil erosion issues."
        }

def get_ndvi_at_coordinates(lat: float, lon: float) -> Dict[str, Any]:
    try:
        initialize_gee()
        point = ee.Geometry.Point([lon, lat])
        
        # Filter for the latest clear image
        end = datetime.now(timezone.utc)
        start = ee.Date(end).advance(-LOOKBACK_DAYS, "day")
        
        collection = (
            ee.ImageCollection(SENTINEL2_COLLECTION)
            .filterBounds(point)
            .filterDate(start, end)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", CLOUD_MAX_PERCENT))
            .sort("CLOUDY_PIXEL_PERCENTAGE")
        )

        if int(collection.size().getInfo()) == 0:
            return {
                "status": "error",
                "message": f"No clear satellite images found in the last {LOOKBACK_DAYS} days."
            }

        image = ee.Image(collection.first())
        ndvi = image.normalizedDifference(["B8", "B4"]).rename("NDVI")
        
        stats = ndvi.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=point,
            scale=10,
            bestEffort=True
        ).getInfo()

        raw_val = stats.get("NDVI")
        if raw_val is None:
            return {"status": "error", "message": "NDVI masked due to clouds/water."}

        score = float(raw_val)
        analysis = get_ndvi_analysis(score)

        return {
            "status": "ok",
            "lat": lat,
            "lon": lon,
            "ndvi": round(score, 3),
            "health_label": analysis["label"],
            "description": analysis["description"],
            "advice": analysis["advice"],
            "date": image.date().format("YYYY-MM-DD").getInfo()
        }
    except Exception as exc:
        return {"status": "error", "message": str(exc)}

def get_satellite_map_payload(district: str, lat: Optional[float] = None, lon: Optional[float] = None) -> Dict[str, Any]:
    """Main wrapper used by the Flask route."""
    if lat is not None and lon is not None:
        payload = get_ndvi_at_coordinates(lat, lon)
        payload["district"] = district
        return payload

    return {
        "status": "placeholder",
        "district": district,
        "message": "Click the map to analyze field health in this district."
    }
