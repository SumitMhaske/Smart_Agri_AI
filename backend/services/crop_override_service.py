"""
Crop Override Service for ADAIS - AI-Driven District Agriculture Intelligence System
Enhances ML predictions with district-specific realistic crop recommendations.
"""

import json
import random
from pathlib import Path
from typing import List, Dict, Any


def load_district_crop_knowledge() -> Dict[str, List[str]]:
    """
    Load district-specific crop knowledge from JSON file.
    
    Returns:
        Dictionary with district names as keys and crop lists as values
    """
    try:
        data_path = Path(__file__).resolve().parent.parent / "data" / "district_crop_knowledge.json"
        with open(data_path, 'r', encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Warning: District crop knowledge file not found at {data_path}")
        return {}
    except json.JSONDecodeError as e:
        print(f"Error decoding district crop knowledge JSON: {e}")
        return {}
    except Exception as e:
        print(f"Error loading district crop knowledge: {e}")
        return {}


def get_realistic_crops(district: str, ml_predictions: List[str]) -> List[str]:
    """
    Get realistic crop recommendations based on district and ML predictions.
    
    This function combines ML predictions with district-specific knowledge
    to provide more accurate and realistic crop recommendations.
    
    Args:
        district: District name (e.g., "Pune", "Nagpur")
        ml_predictions: List of crops predicted by ML model
        
    Returns:
        List of 3-5 realistic crops for the district
    """
    try:
        # Normalize district name to lowercase
        district_normalized = district.strip().lower() if district else ""
        
        # Load district-specific crop knowledge
        district_data = load_district_crop_knowledge()
        
        # Get crops for the district
        district_crops = district_data.get(district_normalized, [])
        
        if not district_crops:
            # Fallback: return top ML predictions if no district data
            print(f"No district data found for '{district}', using ML predictions")
            return ml_predictions[:5] if ml_predictions else []
        
        # Normalize ML predictions for comparison
        ml_normalized = [crop.strip().lower() for crop in ml_predictions]
        
        # Find overlap between ML predictions and district crops
        overlap_crops = []
        for district_crop in district_crops:
            if district_crop.lower() in ml_normalized:
                overlap_crops.append(district_crop)
        
        # If overlap exists, prioritize those crops
        if overlap_crops:
            # Add some district-specific crops if we need more recommendations
            final_crops = overlap_crops.copy()
            for district_crop in district_crops:
                if district_crop not in final_crops and len(final_crops) < 5:
                    final_crops.append(district_crop)
        else:
            # No overlap: use district crops primarily
            final_crops = district_crops[:5]
        
        # Add some ML predictions if we still need more crops
        for ml_crop in ml_predictions:
            if ml_crop not in final_crops and len(final_crops) < 5:
                final_crops.append(ml_crop)
        
        # Shuffle slightly to avoid same order every time
        if len(final_crops) > 1:
            # Keep first crop stable (usually most important), shuffle rest
            first_crop = final_crops[0]
            remaining_crops = final_crops[1:]
            random.shuffle(remaining_crops)
            final_crops = [first_crop] + remaining_crops
        
        # Return 3-5 crops
        return final_crops[:5]
        
    except Exception as e:
        print(f"Error in get_realistic_crops: {e}")
        # Fallback to original ML predictions
        return ml_predictions[:5] if ml_predictions else []


def is_district_supported(district: str) -> bool:
    """
    Check if the district is supported with specific crop knowledge.
    
    Args:
        district: District name to check
        
    Returns:
        True if district is supported, False otherwise
    """
    district_data = load_district_crop_knowledge()
    return district.strip().lower() in district_data


def get_all_supported_districts() -> List[str]:
    """
    Get list of all supported districts.
    
    Returns:
        List of district names
    """
    district_data = load_district_crop_knowledge()
    return list(district_data.keys())


def get_district_crops_only(district: str) -> List[str]:
    """
    Get crops specifically associated with a district (without ML influence).
    
    Args:
        district: District name
        
    Returns:
        List of crops for the district
    """
    district_data = load_district_crop_knowledge()
    return district_data.get(district.strip().lower(), [])
