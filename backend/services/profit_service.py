"""
Profit Service for ADAIS - AI-Driven District Agriculture Intelligence System
Enhances crop recommendations with profitability analysis for Maharashtra districts.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any


def load_profit_data() -> Dict[str, List[Dict[str, Any]]]:
    """
    Load crop profit data from JSON file.
    
    Returns:
        Dictionary with district names as keys and crop data lists as values
    """
    try:
        data_path = Path(__file__).resolve().parent.parent / "data" / "crop_profit_data.json"
        with open(data_path, 'r', encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Warning: Profit data file not found at {data_path}")
        return {}
    except json.JSONDecodeError as e:
        print(f"Error decoding profit data JSON: {e}")
        return {}
    except Exception as e:
        print(f"Error loading profit data: {e}")
        return {}


def calculate_profit(crop_data: Dict[str, Any]) -> float:
    """
    Calculate expected profit for a crop.
    
    Formula: profit = (avg_yield * market_price) - cost_of_cultivation
    
    Args:
        crop_data: Dictionary containing crop financial information
        
    Returns:
        Expected profit in Indian Rupees
    """
    try:
        avg_yield = float(crop_data.get("avg_yield", 0))
        market_price = float(crop_data.get("market_price", 0))
        cost_of_cultivation = float(crop_data.get("cost_of_cultivation", 0))
        
        profit = (avg_yield * market_price) - cost_of_cultivation
        return max(0, profit)  # Ensure non-negative profit
    except (TypeError, ValueError) as e:
        print(f"Error calculating profit: {e}")
        return 0.0


def get_profit_for_crop(crop_name: str, district: str) -> Optional[Dict[str, Any]]:
    """
    Get profit information for a specific crop in a district.
    
    Args:
        crop_name: Name of the crop to search for
        district: District name to search in
        
    Returns:
        Dictionary with crop profit data or None if not found
    """
    profit_data = load_profit_data()
    district_data = profit_data.get(district.lower(), [])
    
    for crop in district_data:
        if crop.get("name", "").lower() == crop_name.lower():
            profit = calculate_profit(crop)
            return {
                "name": crop.get("name"),
                "expected_profit": profit,
                "avg_yield": crop.get("avg_yield"),
                "market_price": crop.get("market_price"),
                "cost_of_cultivation": crop.get("cost_of_cultivation"),
                "tips": crop.get("tips", [])
            }
    
    return None


def rank_crops_by_profit(ml_crops: List[str], district: str) -> List[Dict[str, Any]]:
    """
    Rank ML-predicted crops by profitability for a specific district.
    
    Args:
        ml_crops: List of crop names from ML prediction
        district: District name for profit analysis
        
    Returns:
        List of crops ranked by profit (descending order)
    """
    profit_data = load_profit_data()
    district_data = profit_data.get(district.lower(), [])
    
    enhanced_crops = []
    
    for crop_name in ml_crops:
        # Find matching crop in district data
        crop_info = None
        for crop in district_data:
            if crop.get("name", "").lower() == crop_name.lower():
                crop_info = crop
                break
        
        if crop_info:
            profit = calculate_profit(crop_info)
            enhanced_crops.append({
                "crop": crop_name,
                "expected_profit": profit,
                "tips": crop_info.get("tips", []),
                "avg_yield": crop_info.get("avg_yield"),
                "market_price": crop_info.get("market_price"),
                "cost_of_cultivation": crop_info.get("cost_of_cultivation"),
                "reason": f"High profitability with ₹{profit:,.0f} expected returns based on local market conditions"
            })
        else:
            # Fallback for crops not in profit database
            enhanced_crops.append({
                "crop": crop_name,
                "expected_profit": 0,
                "tips": ["Consult local agricultural department for profitability data"],
                "avg_yield": 0,
                "market_price": 0,
                "cost_of_cultivation": 0,
                "reason": "ML recommended crop - profitability data not available for this district"
            })
    
    # Sort by expected profit (descending)
    enhanced_crops.sort(key=lambda x: x["expected_profit"], reverse=True)
    
    return enhanced_crops


def get_top_profitable_crops(district: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Get top profitable crops for a district.
    
    Args:
        district: District name
        limit: Maximum number of crops to return
        
    Returns:
        List of most profitable crops in the district
    """
    profit_data = load_profit_data()
    district_data = profit_data.get(district.lower(), [])
    
    crops_with_profit = []
    for crop in district_data:
        profit = calculate_profit(crop)
        crops_with_profit.append({
            "crop": crop.get("name"),
            "expected_profit": profit,
            "tips": crop.get("tips", []),
            "avg_yield": crop.get("avg_yield"),
            "market_price": crop.get("market_price"),
            "cost_of_cultivation": crop.get("cost_of_cultivation")
        })
    
    # Sort by profit and return top results
    crops_with_profit.sort(key=lambda x: x["expected_profit"], reverse=True)
    return crops_with_profit[:limit]


def is_district_supported(district: str) -> bool:
    """
    Check if profit data is available for the given district.
    
    Args:
        district: District name to check
        
    Returns:
        True if district is supported, False otherwise
    """
    profit_data = load_profit_data()
    return district.lower() in profit_data
