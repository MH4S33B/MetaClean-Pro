"""
MetaClean Pro - Advanced Privacy Analysis
Calculates a nuanced Privacy Score and categorizes data leaks.
"""

from typing import Dict, List

def calculate_privacy_score(metadata: Dict, threats: Dict) -> Dict:
    """
    Calculates a privacy health score from 0 to 100.
    100 = Perfect Privacy (No data)
    0 = Critical Leak
    """
    base_score = 100
    deductions = 0
    categories = {
        "location": 0,
        "identity": 0,
        "device": 0,
        "history": 0,
        "security": 0
    }

    # 1. Location Leaks (High Impact)
    if metadata.get("gps_coordinates"):
        deductions += 40
        categories["location"] = 100
    
    # 2. Identity Leaks
    if metadata.get("author") or metadata.get("creator") or metadata.get("last_modifier"):
        deductions += 20
        categories["identity"] = 80
    if metadata.get("company") or metadata.get("organization"):
        deductions += 15
        categories["identity"] += 20
        
    # 3. Device Fingerprinting
    if metadata.get("device_info") or metadata.get("camera_info"):
        deductions += 15
        categories["device"] = 100
    if metadata.get("software") or metadata.get("creator_tool"):
        deductions += 10
        categories["device"] += 20

    # 4. History and Timestamps
    if metadata.get("revisions") or metadata.get("tracked_changes"):
        deductions += 25
        categories["history"] = 100
    if metadata.get("timestamps"):
        deductions += 10
        categories["history"] += 30

    # 5. Security Threats
    if threats.get("macros_detected"):
        deductions += 50
        categories["security"] = 100
    if threats.get("javascript_detected"):
        deductions += 40
        categories["security"] += 80
    if threats.get("steganography_indicators"):
        deductions += 30
        categories["security"] += 60

    final_score = max(0, base_score - deductions)
    
    return {
        "score": final_score,
        "level": _get_score_level(final_score),
        "impact_areas": categories,
        "total_deductions": deductions
    }

def _get_score_level(score: int) -> str:
    if score >= 90: return "EXCELLENT"
    if score >= 70: return "GOOD"
    if score >= 40: return "POOR"
    return "CRITICAL"
