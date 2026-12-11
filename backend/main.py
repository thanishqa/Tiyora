import json, os, time
from collections import defaultdict
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()
MODEL = os.getenv("OPENAI_MODEL", "gpt-5.6-luna")
CATALOG = {
    "bouquets": "Fresh and artificial bouquets with pearls, chocolates and lights",
    "frames": "Photo frames (Mini, A4, A3, A2, A1, A0) with names and themes",
    "jewelry": "Bracelets, chains, silk thread jewelry, hair accessories",
    "crafts": "Bookmarks, keychains, greeting cards, 3D origami, resin crafts",
    "hampers": "Mini hampers, return gifts, curated gift sets",
}
SHOP = ("You are the assistant for Tiyora, a handmade customizable gift shop. Catalog: "
        + json.dumps(CATALOG) + ". Customization: colors, themes, name tags, charms, pearls, "
        "chocolates, lights, packaging. Never invent prices, stock or delivery times; "
        "say the team confirms them on WhatsApp (+91 70103 63633).")

app = FastAPI(title="Tiyora API")
app.add_middleware(CORSMiddleware, allow_methods=["GET", "POST"], allow_headers=["*"],
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500").split(","))

hits = defaultdict(list)
def limit(request: Request):
    key, now = request.client.host, time.time()
    hits[key] = [t for t in hits[key] if now - t < 60]
    if len(hits[key]) >= 20:
        raise HTTPException(429, "Too many requests. Please wait a minute.")
    hits[key].append(now)

def ask(instructions: str, prompt):
    """Uses the free Gemini key if set, else OpenAI. Returns None so the site can use basic mode."""
    gemini, openai_key = os.getenv("GEMINI_API_KEY"), os.getenv("OPENAI_API_KEY")
    if not (gemini or openai_key):
        return None
    try:
        from openai import OpenAI
        if gemini:
            client = OpenAI(api_key=gemini, timeout=30,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
            turns = [{"role": "user", "content": prompt}] if isinstance(prompt, str) else prompt
            r = client.chat.completions.create(
                model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                messages=[{"role": "system", "content": SHOP + " " + instructions}, *turns])
            text = r.choices[0].message.content
        else:
            r = OpenAI(timeout=30).responses.create(
                model=MODEL, instructions=SHOP + " " + instructions, input=prompt)
            text = r.output_text
        return (text or "").strip() or None
    except Exception as e:
        print("AI error:", e)
        return None

def picks(prompt: str):
    text = ask('Reply ONLY with a JSON array of up to 3 objects {"id": catalog key, '
               '"reason": one sentence, "idea": one customization idea}.', prompt)
    try:
        data = json.loads(text[text.index("["):text.rindex("]") + 1])
        return [p for p in data if p.get("id") in CATALOG][:3]
    except Exception:
        return []

class Finder(BaseModel):
    recipient: str = Field(max_length=60)
    occasion: str = Field(max_length=60)
    budget: str = Field("", max_length=30)
    interests: str = Field("", max_length=200)

class Message(BaseModel):
    recipient: str = Field(max_length=60)
    occasion: str = Field(max_length=60)
    tone: str = Field(max_length=30)
    language: Literal["English", "Tamil", "Tanglish"] = "English"

class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=800)

class Chat(BaseModel):
    messages: list[Turn] = Field(min_length=1, max_length=12)

class Recommend(BaseModel):
    viewed: str = Field(max_length=30)

class Order(BaseModel):
    id: str = Field(max_length=30)
    name: str = Field(min_length=1, max_length=60)
    phone: str = Field(pattern=r"^\+?[0-9 ]{10,15}$")
    product: str = Field(max_length=40)
    details: str = Field(max_length=500)
    date: str = Field(max_length=10)

@app.get("/health")
def health():
    return {"ok": True, "ai": bool(os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY"))}

@app.post("/api/finder", dependencies=[Depends(limit)])
def finder(q: Finder):
    return {"picks": picks("Suggest gifts for: " + q.model_dump_json())}

@app.post("/api/recommend", dependencies=[Depends(limit)])
def recommend(q: Recommend):
    return {"picks": picks(f"Customer viewed '{q.viewed}'. Suggest other items that pair well.")}

@app.post("/api/message", dependencies=[Depends(limit)])
def message(q: Message):
    return {"text": ask("Write one gift card message under 40 words. Output only the message.",
                        q.model_dump_json())}

@app.post("/api/chat", dependencies=[Depends(limit)])
def chat(q: Chat):
    return {"text": ask("Answer briefly and warmly in the customer's language.",
                        [t.model_dump() for t in q.messages])}

@app.post("/api/orders", dependencies=[Depends(limit)])
def order(o: Order):
    data = {**o.model_dump(), "created": int(time.time())}
    creds = os.getenv("FIREBASE_CREDENTIALS")
    if creds:
        import firebase_admin
        from firebase_admin import credentials, firestore
        if not firebase_admin._apps:
            firebase_admin.initialize_app(credentials.Certificate(json.loads(creds)))
        firestore.client().collection("orders").document().set(data)
        return {"saved": "firebase"}
    with Path("orders.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(data) + "\n")
    return {"saved": "local"}
