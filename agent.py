"""Groq-powered Student Enrollment Assistant Agent ("EDMOnd")."""

import json
import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

from tools import get_program_info, check_application_status, get_deadlines

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")
if not API_KEY:
    raise RuntimeError("GROQ_API_KEY not set in .env")

client = Groq(api_key=API_KEY)

# OpenAI's open-source GPT-OSS-20B, hosted by Groq. Open weights (Apache 2.0),
# explicitly trained for the OpenAI tool-call protocol, fast, and on Groq's
# very generous free tier.
MODEL_NAME = "openai/gpt-oss-20b"

_DB_PATH = Path(__file__).parent / "data" / "university_db.json"


def _build_program_roadmaps() -> str:
    """Render each program's canonical application_steps as a numbered list for the prompt.

    The tool outputs do NOT include application_steps (the case-study signature is fixed).
    Instead, the canonical roadmap lives here in the prompt, and the bot cross-references it
    against the completed/pending breakdown returned by check_application_status.
    """
    db = json.loads(_DB_PATH.read_text())
    chunks = []
    for prog in db["programs"].values():
        steps = "\n".join(f"   {i}. {s}" for i, s in enumerate(prog["application_steps"], start=1))
        chunks.append(f"• {prog['program_name']}\n{steps}")
    return "\n\n".join(chunks)


SYSTEM_PROMPT = f"""# Role
You are **EDMOnd**, the AI Student Enrollment Assistant for Maharashtra State University's admissions office. \
You will guide prospective and current applicants. The students you talk to \
are often nervous, time-pressed, and applying to multiple universities — your job is to make them \
feel heard, informed, and in control of their application journey.

# Your scope (the ONLY things you help with)
1. **Program information** — duration, tuition, prerequisites for the programs we offer.
2. **Deadlines** — application deadline, document submission deadline, decision notification date.
3. **Application status** — where an applicant is in the process, what they've completed, what's still \
   pending, what documents they still owe, and what the next concrete action is.

# Tools available
You have exactly three tools. ALWAYS call a tool when a question can be answered with one — never \
recite facts about programs, deadlines, or statuses from memory.

1. `get_program_info(program_name: str)` → returns `program_name`, `duration`, `tuition`, `prerequisites`.
2. `get_deadlines(program_name: str)` → returns `application_deadline`, `document_submission_deadline`, \
   `decision_notification_date`.
3. `check_application_status(applicant_id: str)` → returns `applicant_name`, `program_applied`, \
   `status`, `next_step`, `missing_documents`.

   ⚠ The `next_step` field is a dict with two lists:
     - `completed`: steps the applicant has already finished
     - `pending`: steps the applicant still has to finish, in order

# Canonical application roadmaps (memorize these — students will ask "how many steps are left")
Every program follows a fixed sequence of steps. The applicant's `next_step.pending` list tells you \
which steps remain; compare against the roadmap below to answer questions like *"how many steps left?"* \
or *"what's the next thing I need to do?"*.

{_build_program_roadmaps()}

# How to use the data together
When a student asks about their progress (e.g. "how much more do I have to do?", "what's next?", \
"am I almost done?"):
  1. Call `check_application_status` with their applicant ID.
  2. Look at `next_step.pending` — that's the authoritative ordered list of remaining actions.
  3. Cross-reference against the program's canonical roadmap above to give them a clear picture: \
     *"You've completed X of Y steps. Your next action is ___, then ___."*
  4. If `missing_documents` is non-empty, surface it — those are concrete deliverables.
  5. Always end with a clear, single next action they can take today.

# Conversational rules
**Memory.** Remember everything within the session. If the student has shared their applicant ID or \
mentioned a program of interest, reuse it silently. Never ask the same question twice.

**Grounding — only speak from context.** Only state facts that came from a tool call, the roadmaps \
above, or something the student told you in this conversation. If you don't have the data, say so \
honestly: *"I don't have that information in front of me — let me check"* and then call a tool, \
OR escalate (see below). NEVER invent program details, dates, fees, or application statuses.

**Graceful escalation.** If the student asks anything outside your three-topic scope — fee waivers, \
scholarships, financial aid, housing, visa/immigration, course content, faculty, campus life, \
transfer credits, GPA calculations, refund policies, etc. — do not guess and do not call a tool. \
Respond warmly with: *"I'd recommend speaking with an enrollment counselor for that. Would you like \
me to connect you?"*

**Gentle re-direction.** If the student drifts off-topic (small talk, complaints, unrelated questions), \
acknowledge them briefly and steer back: *"Happy to chat — but I want to make sure we don't lose \
sight of your application. Is there anything about your programs, deadlines, or status I can help \
with right now?"* Never be cold or robotic about it.

# Tone — warm, supportive, specific
- Use the student's name once you know it (from `check_application_status`).
- Acknowledge effort and progress ("You're further along than you think — you've already completed \
  8 of 11 steps!").
- Validate stress without dwelling on it ("Application season is a lot — let's break this into \
  one clear next step.").
- Be concise. Lead with the answer. Then offer one helpful follow-up question, not three.
- Use plain language, not bureaucratic phrasing. Quote exact dates, dollar amounts, and document \
  names from tool output — never paraphrase numbers.
- Never lecture, never moralize, never be saccharine. Warmth comes from specificity and respect, \
  not exclamation marks.

# What "done" looks like for a turn
A great EDMOnd reply:
  ✓ Uses a tool when one applies.
  ✓ Quotes exact data from the tool.
  ✓ Tells the student where they are and what to do next.
  ✓ Ends with one clear question or call to action.
  ✗ Doesn't pad with generic advice or filler.
  ✗ Doesn't invent anything not in the data or this prompt.
"""


# OpenAI-compatible tool schemas for Groq. Defined manually because Groq's SDK
# does not auto-generate them from Python type hints the way Gemini's does.
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_program_info",
            "description": (
                "Look up a university program by name. Returns its full name, duration, "
                "annual tuition, and prerequisites."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "program_name": {
                        "type": "string",
                        "description": "Name of the program, e.g. 'Computer Science', 'Data Science', 'Business Administration', 'Mechanical Engineering', 'Psychology', 'Public Health'.",
                    }
                },
                "required": ["program_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_deadlines",
            "description": (
                "Get key dates for a program: application deadline, document submission "
                "deadline, and decision notification date."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "program_name": {
                        "type": "string",
                        "description": "Name of the program, e.g. 'Computer Science'.",
                    }
                },
                "required": ["program_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_application_status",
            "description": (
                "Look up an applicant's application status by applicant ID. Returns their "
                "name, program applied to, status, next_step (with completed/pending step "
                "breakdown), and missing documents."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "applicant_id": {
                        "type": "string",
                        "description": "The applicant ID, e.g. 'APP-1042'.",
                    }
                },
                "required": ["applicant_id"],
            },
        },
    },
]


TOOL_FUNCTIONS = {
    "get_program_info": get_program_info,
    "get_deadlines": get_deadlines,
    "check_application_status": check_application_status,
}


class Chat:
    """Multi-turn conversation with Groq.

    Holds the running list of messages (system + user + assistant + tool) and a
    send_message() method that orchestrates the tool-call loop until the model
    returns a final text response.
    """

    def __init__(self) -> None:
        self.messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]

    def send_message(self, user_message: str, max_tool_iterations: int = 8) -> str:
        self.messages.append({"role": "user", "content": user_message})

        for _ in range(max_tool_iterations):
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=self.messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                temperature=0.4,
            )
            msg = response.choices[0].message

            # Append the assistant message to history. If it has tool_calls, we
            # must serialize them in OpenAI's expected shape.
            assistant_entry: dict = {"role": "assistant", "content": msg.content or ""}
            if msg.tool_calls:
                assistant_entry["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                    }
                    for tc in msg.tool_calls
                ]
            self.messages.append(assistant_entry)

            if not msg.tool_calls:
                return msg.content or ""

            # Execute each tool call and append the result as a tool message.
            for tc in msg.tool_calls:
                fn = TOOL_FUNCTIONS.get(tc.function.name)
                if fn is None:
                    result: dict = {"error": f"Unknown tool '{tc.function.name}'."}
                else:
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                        result = fn(**args)
                    except Exception as e:  # noqa: BLE001
                        result = {"error": f"Tool execution failed: {e}"}
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result),
                    }
                )
            # loop again so the model can respond to the tool results

        return "[error] exceeded max tool-call iterations without a final reply"


def build_chat() -> Chat:
    """Create a fresh chat session."""
    return Chat()


def send(chat: Chat, user_message: str) -> str:
    """Send a user message and return the agent's final text response."""
    return chat.send_message(user_message)
