import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from intelligence.capacity_estimator import estimate_carrier_capacity

def recommend_carriers(payload_size: int, registered_carriers: dict) -> list:
    """
    Ranks carrier environments dynamically assessing native payload tolerances natively.
    Sorts capabilities strictly suggesting alternative robust bounds efficiently.
    """
    recommendations = []
    
    for c_path, c_type in registered_carriers.items():
        if os.path.exists(c_path):
            try:
                cap = estimate_carrier_capacity(c_path, c_type)
                if cap >= payload_size:
                    # Score based on capacity limit (higher = safer embedding/less deformation nominally)
                    recommendations.append({
                        "carrier_path": c_path,
                        "type": c_type,
                        "capacity_bytes": cap,
                        "capacity_margin": cap - payload_size
                    })
            except Exception:
                continue
                
    # Sort dynamically (Highest margin -> Preferred)
    recommendations.sort(key=lambda x: x["capacity_margin"], reverse=True)
    return recommendations

def analyze_and_decide(payload_size: int, target_carrier: str, target_type: str, fallback_carriers: dict = None) -> dict:
    """
    Intelligent core logic assessing if requested actions are strictly viable.
    Returns structurally descriptive JSON outlining explicit bounds.
    """
    try:
        target_cap = estimate_carrier_capacity(target_carrier, target_type)
    except Exception as e:
        return {"status": "error", "message": f"Capacity execution failed: {str(e)}"}
        
    if target_cap >= payload_size:
        return {
            "status": "success",
            "message": "Capacity Verified. Execution Viable.",
            "target_capacity": target_cap
        }
        
    response = {
        "status": "rejected",
        "message": f"Payload ({payload_size} bytes) overflow against {target_type} boundaries ({target_cap} bytes).",
        "recommendations": []
    }
    
    if fallback_carriers:
        response["recommendations"] = recommend_carriers(payload_size, fallback_carriers)
        
    return response
