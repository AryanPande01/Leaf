from dataclasses import dataclass


@dataclass
class TreatmentDecision:
    treatment_plan: str
    treatment_products: list[str]
    treatment_window_hours: int


BASE_TREATMENTS = {
    "blight": (
        "Apply preventive + curative fungicide, remove highly infected leaves, and reduce leaf wetness.",
        ["Mancozeb 75% WP", "Metalaxyl + Mancozeb", "Copper Oxychloride"],
    ),
    "mildew": (
        "Spray systemic fungicide and improve air circulation; avoid overhead irrigation.",
        ["Wettable Sulphur", "Hexaconazole", "Tridemorph"],
    ),
    "rust": (
        "Start rust-focused fungicide program and monitor adjacent plants for spread.",
        ["Propiconazole", "Azoxystrobin", "Tebuconazole"],
    ),
    "spot": (
        "Use broad-spectrum fungicide/bactericide and perform sanitation pruning.",
        ["Copper Hydroxide", "Chlorothalonil", "Streptocycline (where permitted)"],
    ),
    "virus": (
        "No direct chemical cure; remove infected plants and control vector insects immediately.",
        ["Imidacloprid (vector control)", "Sticky traps", "Sanitation kit"],
    ),
    "healthy": (
        "No curative treatment required; continue preventive nutrition and periodic monitoring.",
        ["Micronutrient spray", "Seaweed extract (optional)"],
    ),
}


def build_treatment(disease_class: str, urgency_level: str) -> TreatmentDecision:
    name = disease_class.lower()
    if "healthy" in name:
        key = "healthy"
    elif "virus" in name:
        key = "virus"
    elif "blight" in name:
        key = "blight"
    elif "mildew" in name:
        key = "mildew"
    elif "rust" in name:
        key = "rust"
    else:
        key = "spot"

    plan, products = BASE_TREATMENTS[key]
    if urgency_level == "CRITICAL":
        window = 24
    elif urgency_level == "MODERATE":
        window = 72
    else:
        window = 120

    return TreatmentDecision(treatment_plan=plan, treatment_products=products, treatment_window_hours=window)
