import logging
from typing import Dict, Any

from src.models import DatabaseProfile

logger = logging.getLogger(__name__)

def shape_for_persona(profile: DatabaseProfile, persona: str) -> Dict[str, Any]:
    """
    Reshapes the DatabaseProfile output to focus on the concerns of the given persona.
    Personas: technical_architect, dba, qa_engineer, executive, new_developer
    """
    logger.info(f"Shaping output for persona: {persona}")
    base_dict = profile.model_dump()
    
    if persona == "executive":
        return {
            "application_type": base_dict["reverse_engineer"]["application_type"]["value"],
            "health_score": base_dict["health"]["score"],
            "health_grade": base_dict["health"]["grade"],
            "critical_insights": [i for i in base_dict["insights"] if i["severity"] == "critical"],
            "business_entities": base_dict["reverse_engineer"]["business_entities"],
            "executive_summary": "The database is generally healthy." if base_dict["health"]["score"] > 80 else "Database requires attention."
        }
    elif persona == "qa_engineer":
        # Usually we would pass test cases here, but they are generated separately.
        # This returns the schema shape and anomalies.
        return {
            "collections_analyzed": len(base_dict["collections"]),
            "anomalies": base_dict["insights"],
            "health_deductions": base_dict["health"]["deductions"]
        }
    elif persona == "new_developer":
        return {
            "architecture_explanation": base_dict["reverse_engineer"]["architecture_explanation"],
            "onboarding_summary": base_dict["reverse_engineer"]["onboarding_summary"],
            "er_diagram": base_dict["reverse_engineer"]["er_diagram_mermaid"],
            "collections": [
                {"name": c["name"], "purpose": c["inferred_purpose"]["value"], "entity": c["inferred_entity"]["value"]}
                for c in base_dict["collections"]
            ]
        }
    
    # Default: technical_architect gets the full profile (usually trimmed for context length in reality)
    return base_dict
