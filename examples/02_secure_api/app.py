import os, hmac, requests
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()
app = FastAPI(title="Private LLM Gateway Example")
BASE = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
API_KEY = os.getenv("API_KEY", "")

class Prompt(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)

@app.post("/generate")
def generate(body: Prompt, x_api_key: str = Header(default="")):
    if not API_KEY or not hmac.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Unauthorised")
    r = requests.post(f"{BASE}/api/generate", json={"model": MODEL, "prompt": body.prompt, "stream": False}, timeout=120)
    r.raise_for_status()
    return {"response": r.json()["response"], "model": MODEL}
