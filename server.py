import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from openai import OpenAI

BASE = Path(__file__).parent
app = FastAPI(title="SmartCalc AI")

class SolveRequest(BaseModel):
    question: str = Field(default="", max_length=8000)
    image: str | None = None

@app.get("/api/health")
def health():
    return {"configured": bool(os.getenv("GROQ_API_KEY"))}

@app.post("/api/solve")
def solve(req: SolveRequest):
    if not os.getenv("GROQ_API_KEY"):
        raise HTTPException(status_code=503, detail="GROQ_API_KEY is not configured on the server.")
    if not req.question.strip() and not req.image:
        raise HTTPException(status_code=400, detail="Please enter a question or attach an image.")
    try:
        client = OpenAI(
            api_key=os.getenv("GROQ_API_KEY"),
            base_url="https://api.groq.com/openai/v1"
        )
        prompt = (
            "You are SmartCalc AI, a careful mathematics, physics and engineering tutor. "
            "Explain calculations step by step in clear student-friendly language. "
            "Show formulas, substitutions, units and the final answer. "
            "Check arithmetic and mention assumptions. If the image is unclear, ask for a clearer photo. "
            "Do not pretend to read unreadable text. "
            "Format all mathematical equations using LaTeX. "
            "Use \\( ... \\) for inline equations and \\[ ... \\] for display equations. "
            "Never use Markdown code blocks for equations. "
            "Keep mathematical notation consistent and properly formatted."
       )
        if req.image:
            content = [{"type": "input_text", "text": req.question or "Read and solve the question in this image. Explain step by step."},
                       {"type": "input_image", "image_url": req.image}]
            user_input = [{"role": "user", "content": content}]
        else:
            user_input = req.question
        response = client.responses.create(
            model=os.getenv("GROQ_MODEL","qwen/qwen3.8-27b"),
            instructions=prompt,
            input=user_input,
            store=False,
            max_output_tokens=700
        )
        return {"answer": response.output_text}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI provider error: {str(exc)[:400]}")

@app.get("/")
def home():
    return FileResponse(BASE / "index.html")

app.mount("/", StaticFiles(directory=BASE), name="static")
