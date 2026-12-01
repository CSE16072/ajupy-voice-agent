import json
import re
from pathlib import Path

KB_PATH = Path(__file__).resolve().parent / "knowledge_base.json"

with KB_PATH.open("r", encoding="utf-8") as file:
    KNOWLEDGE_BASE = json.load(file)


def _tokens(text):
    return {
        token for token in re.findall(r"[a-zA-Z0-9₹]+", (text or "").lower())
        if len(token) > 2
    }


def _build_documents():
    docs = []
    company = KNOWLEDGE_BASE["company"]
    docs.append({
        "title": "About AJUPY AI",
        "text": (
            f"{company.get('name')}. {company.get('description')} "
            f"Positioning: {company.get('positioning')} "
            f"Founder: {company.get('founder')}. Founded: {company.get('founded')}. "
            f"Tagline: {company.get('tagline')}. "
            f"Email: {company.get('contact_email')}. Phone: {company.get('contact_phone')}."
        ),
        "source": "https://ajupy.com/about/"
    })

    docs.append({
        "title": "Industries served",
        "text": "Industries served by AJUPY AI: " + ", ".join(KNOWLEDGE_BASE["industries"]),
        "source": "https://ajupy.com/about/"
    })

    for service in KNOWLEDGE_BASE.get("services", []):
        docs.append({
            "title": service["name"],
            "text": (
                service["name"] + ". " + service.get("description", "") +
                " " + service.get("ideal_for", "")
            ),
            "source": service.get("source", "https://ajupy.com/")
        })

    for faq in KNOWLEDGE_BASE.get("faq", []):
        docs.append({
            "title": faq["q"],
            "text": faq["q"] + " " + faq["a"],
            "source": "https://ajupy.com/about/"
        })

    docs.append({
        "title": "Generative AI",
        "text": KNOWLEDGE_BASE.get("generative_ai", ""),
        "source": "https://ajupy.com/ajupy-ai-services-agentic-ai-generative-ai-automation/"
    })
    docs.append({
        "title": "Agentic AI",
        "text": KNOWLEDGE_BASE.get("agentic_ai", ""),
        "source": "https://ajupy.com/ajupy-ai-services-agentic-ai-generative-ai-automation/"
    })

    for plan in KNOWLEDGE_BASE.get("pricing_as_published", []):
        docs.append({
            "title": plan["name"] + " pricing",
            "text": f'{plan["name"]}. Price: {plan["price"]}. Includes: {plan["includes"]}',
            "source": "https://ajupy.com/ajupy-ai-pricing-plans-generative-agentic-ai-for-enterprises/"
        })

    return docs


DOCUMENTS = _build_documents()


def retrieve_knowledge(question, limit=5):
    """Simple lexical retrieval for the initial MVP knowledge base."""
    query_tokens = _tokens(question)
    if not query_tokens:
        return []

    # Broad service-discovery questions should return the complete service list.
    if query_tokens & {"service", "services", "offer", "offers", "offering", "offerings", "capabilities"}:
        service_docs = [doc for doc in DOCUMENTS if doc["title"] in {
            item["name"] for item in KNOWLEDGE_BASE.get("services", [])
        }]
        return service_docs

    ranked = []
    for doc in DOCUMENTS:
        title_tokens = _tokens(doc["title"])
        body_tokens = _tokens(doc["text"])
        overlap = query_tokens & body_tokens
        title_overlap = query_tokens & title_tokens
        score = len(overlap) + (2 * len(title_overlap))
        if score:
            ranked.append((score, doc))

    ranked.sort(key=lambda item: item[0], reverse=True)
    return [doc for score, doc in ranked[:limit] if score >= 1]


def build_context(question, limit=5):
    matches = retrieve_knowledge(question, limit=limit)
    if not matches:
        return "", []

    blocks = []
    sources = []
    seen_sources = set()

    for item in matches:
        blocks.append(f"TOPIC: {item['title']}\nINFORMATION: {item['text']}")
        if item["source"] not in seen_sources:
            sources.append({"title": item["title"], "url": item["source"]})
            seen_sources.add(item["source"])

    return "\n\n".join(blocks), sources



def get_voice_knowledge_prompt():
    """Return a compact company reference for the Gemini Live system instruction."""
    company = KNOWLEDGE_BASE["company"]
    lines = [
        "AJUPY AI WEBSITE KNOWLEDGE (use this as the source of truth):",
        f"Company: {company.get('name')}. {company.get('description')}",
        f"Positioning: {company.get('positioning')}",
        f"Founder: {company.get('founder')}. Tagline: {company.get('tagline')}.",
        f"Contact: {company.get('contact_email')}, {company.get('contact_phone')}.",
        "Industries: " + ", ".join(KNOWLEDGE_BASE.get("industries", [])),
        "Services:"
    ]
    for service in KNOWLEDGE_BASE.get("services", []):
        lines.append(
            f"- {service['name']}: {service.get('description', '')}"
        )
    lines.append("FAQs:")
    for faq in KNOWLEDGE_BASE.get("faq", []):
        lines.append(f"- {faq['q']} {faq['a']}")
    lines.append("Published pricing (may change; never present as a binding quote):")
    for plan in KNOWLEDGE_BASE.get("pricing_as_published", []):
        lines.append(f"- {plan['name']}: {plan['price']}. {plan['includes']}")
    lines.extend([
        "Answer AJUPY questions only from this reference. If a fact is missing, "
        "say it is not confirmed in the available website information and direct "
        "the customer to info@ajupy.com or +91 62034 95282.",
        "Do not invent discounts, timelines, guarantees, availability, integrations "
        "or technical specifications.",
        "Do not claim to book, call, submit forms, process payments or perform actions.",
        "For prices, say these are currently published website prices and ask the "
        "customer to confirm with the AJUPY team."
    ])
    return "\n".join(lines)
