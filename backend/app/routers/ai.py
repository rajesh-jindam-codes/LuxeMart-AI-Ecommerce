from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from google import genai
from google.genai import types
from app.core.config import settings
from app.core.database import get_db
from app.models.models import Product
from app.schemas.schemas import ChatRequest

router = APIRouter(prefix="/api/ai", tags=["AI"])


@router.post("/chat")
def chat_with_assistant(request: ChatRequest, db: Session = Depends(get_db)):
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        return {
            "reply": (
                "Hello! I am your LuxeMart AI Assistant. The store administrator hasn't "
                "configured GEMINI_API_KEY yet, so live AI responses are temporarily offline. "
                "In the meantime, feel free to explore our Featured Products!"
            )
        }

    products = db.query(Product).filter(Product.stock > 0).limit(50).all()
    catalog_context = "LuxeMart Current Active Catalog:\n"
    for p in products:
        catalog_context += f"- {p.name} ({p.category}) - Rs. {p.price}\n"

    system_prompt = (
        "You are the LuxeMart AI Personal Shopping Assistant. "
        "You are elegant, concise, and helpful. You recommend products from the catalog. "
        "Prices are in Indian Rupees (Rs.). "
        "If a user asks for something not in the catalog, politely suggest close alternatives.\n\n"
        f"{catalog_context}"
    )

    try:
        client = genai.Client(api_key=api_key)

        contents = []
        for msg in request.messages:
            role = "model" if msg.role in ("assistant", "model") else "user"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg.content)],
                )
            )

        if not contents:
            contents.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text="Hello")],
                )
            )

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
            ),
        )

        return {"reply": response.text or "I'm here to help! What are you looking for today?"}

    except Exception as e:
        print("GenAI Error:", str(e))
        raise HTTPException(
            status_code=503,
            detail="The AI Assistant is currently unavailable.",
        )
