from flask import Blueprint, jsonify, request

from services.satellite_service import get_satellite_map_payload

satellite_blueprint = Blueprint("satellite", __name__)


@satellite_blueprint.get("/satellite-map")
def satellite_map():
    district = request.args.get("district", "Pune")
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    payload = get_satellite_map_payload(district, lat=lat, lon=lon)
    return jsonify(payload)
