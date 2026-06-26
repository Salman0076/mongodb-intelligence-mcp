import logging
from typing import List, Dict

from src.models import CollectionSchema, Insight, HealthReport

logger = logging.getLogger(__name__)

def calculate_health_score(schemas: List[CollectionSchema], insights: List[Insight]) -> HealthReport:
    """
    Calculates a 0-100 health score based on consistency and generated insights.
    """
    logger.info("Calculating Health Score...")
    score = 100
    deductions = []
    
    # Base schema consistency
    avg_consistency = sum(s.consistency_score for s in schemas) / len(schemas) if schemas else 1.0
    if avg_consistency < 0.8:
        penalty = int((0.8 - avg_consistency) * 100)
        score -= penalty
        deductions.append({"reason": "Poor average schema consistency", "penalty": penalty})
        
    # Deductions from insights
    for insight in insights:
        if insight.severity == "critical":
            score -= 10
            deductions.append({"reason": insight.title, "penalty": 10})
        elif insight.severity == "warning":
            score -= 3
            deductions.append({"reason": insight.title, "penalty": 3})
            
    score = max(0, score)
    
    # Assign grade
    if score >= 90:
        grade = "A"
    elif score >= 80:
        grade = "B"
    elif score >= 70:
        grade = "C"
    elif score >= 60:
        grade = "D"
    else:
        grade = "F"
        
    recommendations = [d["reason"] for d in deductions[:3]]
    if not recommendations:
        recommendations.append("Database is in excellent health. Maintain current practices.")
        
    return HealthReport(
        score=score,
        grade=grade,
        deductions=deductions,
        recommendations=recommendations
    )
