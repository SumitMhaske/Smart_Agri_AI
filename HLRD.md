# High-Level Requirement Document (HLRD)

## Project Title: 
AI-Driven District Agriculture Intelligence System (ADAIS)

## Main Objective:
To develop a localized AIML system that helps farmers in specific Maharashtra districts make data-driven decisions regarding crop selection and plant health.

## Specific Modules:
1. **Crop Recommendation**: A Random Forest model to suggest crops based on NPK, pH, and district-specific rainfall/temperature.
2. **Disease Detection**: A CNN (MobileNetV2) model to identify plant diseases from uploaded leaf images.
3. **Satellite Insights (Novelty)**: Integration with Sentinel-2 via Google Earth Engine to provide real-time NDVI (Vegetation Health) maps for a given GPS coordinate.
4. **District-Specific Logic**: A mapping system that fetches real-time weather for districts like Pune, Kolhapur, and Nagpur using OpenWeatherMap API.

## Target User:
Farmers and Agricultural Extension Officers with a preference for a simple, mobile-responsive web interface.

## Success Metrics:
- Crop Recommendation Accuracy > 90%.
- Disease Detection Accuracy > 85%.
- Real-time NDVI heatmap generation in under 5 seconds.
