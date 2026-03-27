import os
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from agent import run_agent
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="Architecture Decision Challenger",
    description="ADK + Gemini agent that challenges architecture decisions",
    version="1.0.0",
)

# Serve static UI files
app.mount("/static", StaticFiles(directory="static"), name="static")


# ─── Request Model ────────────────────────────────────────────────────────────

class ArchitectureRequest(BaseModel):
    description: str
    context: str | None = None


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/")
def serve_ui():
    return FileResponse("static/index.html")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "agent": "architecture_decision_challenger",
        "model": "gemini-2.5-flash",
        "framework": "Google ADK",
    }


@app.post("/challenge")
async def challenge_architecture(request: ArchitectureRequest):
    if not request.description or len(request.description) < 50:
        raise HTTPException(
            status_code=400,
            detail="Please provide a more detailed architecture description.",
        )

    try:
        result = await run_agent(
            description=request.description,
            context=request.context or "",
        )
        return JSONResponse(content={
            "status": "success",
            "agent": "architecture_decision_challenger",
            "framework": "Google ADK",
            "model": "gemini-2.5-flash",
            "challenge_report": result,
        })

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {str(e)}"
        )


# ─── Start Server ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)