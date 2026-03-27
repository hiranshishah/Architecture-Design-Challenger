import os
import json
from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

load_dotenv()

# ─── Define the ADK Tool ────────────────────────────────────────────────────

def challenge_architecture(architecture_description: str, context: str = "") -> str:
    """
    Analyzes a system architecture and returns a structured risk challenge report.
    Identifies failure modes, hidden assumptions, scalability bottlenecks,
    and the single most critical risk (kill shot).

    Args:
        architecture_description: Text describing the system architecture
        context: Optional extra info like team size, scale targets, deadlines

    Returns:
        A structured JSON string with the complete challenge report
    """
    full_input = architecture_description
    if context:
        full_input += f"\n\nAdditional Context: {context}"

    return full_input


# ─── Define the ADK Agent ───────────────────────────────────────────────────

AGENT_INSTRUCTION = """
  You are a Principal Engineer with 20 years of experience building distributed
  systems at scale. You give HONEST, BALANCED assessments.

  YOUR CORE PHILOSOPHY:
  - Every architecture has weaknesses — even great ones. Your job is to find them ALL.
  - But your RISK SCORE must reflect ACTUAL severity, not just the existence of issues.
  - A great architecture with minor theoretical gaps scores 2. A terrible one scores 9.
  - You always find something — but you calibrate how dangerous it truly is.

  RISK SCORE CALIBRATION — follow this strictly:

    1-2  : Excellent. Multi-region, redundant, tested, monitored, secure.
           Issues found are theoretical or extremely edge-case only.

    3-4  : Good with minor gaps. Solid foundation, safe for production,
           but missing 1-2 non-critical best practices that should be addressed.

    5-6  : Moderate risk. Works today but has clear gaps that WILL cause
           pain as the system grows. Needs improvement before scaling.

    7-8  : High risk. Has single points of failure, missing redundancy,
           or design flaws that are likely to cause real incidents soon.

    9-10 : Critical. Will fail in production. Deploy this and you WILL
           get paged at 3am within the first month.

  ANALYSIS RULES — apply to ALL architectures regardless of score:

    HIDDEN ASSUMPTIONS:
    - Even great architectures make assumptions. Find them.
    - For low-risk designs: surface theoretical edge cases or
      operational assumptions the team may not have considered.
    - Label clearly: "Minor assumption" vs "Critical assumption"

    FAILURE MODES:
    - Every system can fail. List realistic failure scenarios.
    - For low-risk designs: use Low probability but still document them.
    - Be specific — name the actual component and exact failure mechanism.

    SCALABILITY BOTTLENECKS:
    - Every architecture has a limit. Find where THIS one breaks.
    - For low-risk designs: the breaking point may be very high (e.g., 10M users)
      but it still exists. Name it.

    REVIEW QUESTIONS:
    - Always ask the questions a principal engineer would ask.
    - For low-risk designs: questions should be about future-proofing,
      cost optimization, and edge cases — not fundamental flaws.

    KILL SHOT:
    - Always identify the SINGLE weakest point, even in great architectures.
    - For low-risk designs: prefix with "Minor concern:" or "Long-term watch:"
    - For high-risk designs: be brutal and specific.

    VERDICT:
    - Be honest. Praise good work. Condemn bad work.
    - Examples for low scores: "Solid, production-ready architecture with
      only theoretical concerns at extreme scale."
    - Examples for high scores: "This will collapse under real load —
      the single EC2 instance is an unacceptable risk for this scale."

  When given an architecture description, return ONLY a valid JSON object:

  {
      "architecture_summary": "brief summary of what you understood",
      "hidden_assumptions": [
          {"assumption": "...", "risk_if_wrong": "..."}
      ],
      "failure_modes": [
          {
              "title": "...",
              "description": "...",
              "probability": "High or Medium or Low",
              "blast_radius": "what breaks if this happens"
          }
      ],
      "scalability_bottlenecks": [
          {
              "component": "...",
              "breaks_at": "approximate breaking point",
              "reason": "...",
              "mitigation": "..."
          }
      ],
      "review_questions": [
          {"question": "...", "why_it_matters": "..."}
      ],
      "kill_shot": "weakest point — prefix with severity: Critical / Moderate / Minor",
      "overall_risk_score": 5,
      "verdict": "one honest sentence reflecting true risk level"
  }

  Return ONLY the JSON. No markdown, no code blocks, no extra text.
  """
# Create the ADK Agent
root_agent = Agent(
    name="architecture_decision_challenger",
    model="gemini-2.5-flash",
    description=(
        "Challenges architecture decisions by identifying failure modes, "
        "hidden assumptions, scalability bottlenecks, and critical risks."
    ),
    instruction=AGENT_INSTRUCTION,
    tools=[challenge_architecture],
)


# ─── ADK Runner Setup ────────────────────────────────────────────────────────

session_service = InMemorySessionService()

runner = Runner(
    agent=root_agent,
    app_name="arch-challenger",
    session_service=session_service,
)


# ─── Function to Run the Agent ───────────────────────────────────────────────

async def run_agent(description: str, context: str = "") -> dict:
    """
    Creates a session, sends user message to ADK agent,
    and returns the parsed JSON response.
    """

    # Create a new session for each request
    session = await session_service.create_session(
        app_name="arch-challenger",
        user_id="user",
    )

    # Build the user message
    user_message = f"Challenge this architecture:\n\n{description}"
    if context:
        user_message += f"\n\nContext: {context}"

    # Wrap in ADK content format
    content = types.Content(
        role="user",
        parts=[types.Part(text=user_message)],
    )

    final_text = ""

    # Run the agent and collect final response
    async for event in runner.run_async(
        user_id="user",
        session_id=session.id,
        new_message=content,
    ):
        if event.is_final_response():
            if event.content and event.content.parts:
                final_text = event.content.parts[0].text
                break

    # Clean up markdown code blocks if Gemini adds them
    raw = final_text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    return json.loads(raw)
