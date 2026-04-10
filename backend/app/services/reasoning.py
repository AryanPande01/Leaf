from __future__ import annotations

from anthropic import Anthropic
from openai import OpenAI

from app.config import ANTHROPIC_API_KEY, OPENAI_API_KEY
from app.schemas import MarketplaceOffer


def supplier_reasoning(
    disease: str,
    cure: str,
    lat: float | None,
    lon: float | None,
    offers: list[MarketplaceOffer],
) -> tuple[str, str]:
    if not offers:
        return "No supplier offers found; suggest nearest city vendor.", "rule_based"

    prompt = (
        f"Disease detected: {disease}\n"
        f"Recommended cure: {cure}\n"
        f"Farm GPS: {lat}, {lon}\n"
        f"Suppliers found: {[o.model_dump() for o in offers]}\n"
        "Which supplier is best in terms of cost + delivery proximity? Explain in 2 concise sentences."
    )

    if ANTHROPIC_API_KEY:
        try:
            client = Anthropic(api_key=ANTHROPIC_API_KEY)
            message = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=180,
                messages=[{"role": "user", "content": prompt}],
            )
            text = "".join(block.text for block in message.content if hasattr(block, "text")).strip()
            if text:
                return text, "claude"
        except Exception:  # noqa: BLE001
            # Fall through to alternate providers when Claude is unavailable
            pass

    if OPENAI_API_KEY:
        try:
            client = OpenAI(api_key=OPENAI_API_KEY)
            response = client.responses.create(model="gpt-4o-mini", input=prompt, max_output_tokens=140)
            text = response.output_text.strip() if response.output_text else ""
            if text:
                return text, "gpt4o"
        except Exception:  # noqa: BLE001
            pass

    if not OPENAI_API_KEY and not ANTHROPIC_API_KEY:
        best = min(offers, key=lambda x: x.price_inr + x.shipping_inr)
        return (
            f"Selected {best.seller} because total effective cost is lowest "
            f"(INR {best.price_inr + best.shipping_inr:.2f}) and it has a viable listing near farm context."
        ), "rule_based"

    return "Reasoning unavailable from configured LLM provider.", "rule_based"
