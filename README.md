# EDMOnd — Student Enrollment Assistant

An agentic AI chatbot for university admissions offices, powered by Groq's open-source models. EDMOnd helps prospective and current students get answers about programs, deadlines, and application status by calling tools — not from the LLM's internal knowledge.

**Key features:**
- ✅ Conversational multi-turn memory — remembers applicant IDs and program choices across turns
- ✅ Three deterministic tools backed by a local JSON "database" — every fact is traceable
- ✅ Enhanced dataset — 6 programs, 6 applicants at varied stages, roadmaps for progress tracking
- ✅ Warm, supportive tone — validates student stress and provides specific next actions
- ✅ Graceful escalation — routes out-of-scope questions (fee waivers, housing, etc.) to human counselors
- ✅ Web UI and logs — Streamlit app with chat tab and forensic tool-call logger
- ✅ Dockerized — run anywhere with one command

---

## Quick Start (Docker — Recommended)

### Prerequisites
- Docker installed ([download here](https://www.docker.com/products/docker-desktop))
- Groq API key (free at [console.groq.com](https://console.groq.com))

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/edmond.git
cd edmond
```

### 2. Set up your API key
```bash
cp .env.example .env
# Edit .env and paste your Groq API key:
nano .env
```

Or inline:
```bash
echo "GROQ_API_KEY=your_key_here" > .env
```

### 3. Build and run
```bash
docker build -t edmond:latest .
docker run -p 8501:8501 edmond:latest
```

### 4. Open in browser
```
http://localhost:8501
```

You'll see two tabs:
- **EDMOnd** — Chat with the assistant
- **EDMOnd logs** — See which tools were called per turn

---

## Quick Start (Local — For Development)

### Prerequisites
- Python 3.10+
- Groq API key

### 1. Clone and setup
```bash
git clone https://github.com/YOUR_USERNAME/edmond.git
cd edmond
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure API key
```bash
cp .env.example .env
# Edit .env and add your Groq API key
nano .env
```

### 3. Run Streamlit
```bash
streamlit run streamlit_app.py
```

Browser opens automatically to `http://localhost:8501`.

### Alternative: Terminal CLI
```bash
python main.py
```

### Run the test suite
```bash
python test_scenarios.py
```

---

## Project Structure

```
edmond/
├── README.md                          # This file
├── Dockerfile                         # Container definition
├── .env.example                       # API key template (fill this in)
├── .gitignore                         # Excludes .env, venv, etc.
├── requirements.txt                   # Python dependencies
│
├── data/
│   └── university_db.json            # Mock database (6 programs, 6 applicants)
│
├── agent.py                          # Groq client, system prompt, chat logic
├── tools.py                          # Three tool functions + call logger
├── main.py                           # Terminal CLI entry point
├── streamlit_app.py                  # Web UI (two-tab Streamlit app)
├── test_scenarios.py                 # 3-scenario regression test
│
└── EDMOnd_Project_Overview.docx      # Detailed technical write-up
```

---

## How It Works

1. **User sends a message** via the chat UI or CLI
2. **Agent calls Groq** (openai/gpt-oss-20b) with the message + system prompt
3. **Groq decides** whether to:
   - Answer directly (out-of-scope escalations like "fee waivers?")
   - Call a tool (`get_program_info`, `get_deadlines`, `check_application_status`)
4. **Tools read from `data/university_db.json`** and return dicts
5. **Groq processes tool results** and issues a final natural-language reply
6. **Chat remembers context** — applicant IDs and programs are reused across turns

### The Three Tools

| Tool | Input | Returns |
|------|-------|---------|
| `get_program_info` | `program_name: str` | program name, duration, tuition, prerequisites |
| `get_deadlines` | `program_name: str` | application deadline, document deadline, decision date |
| `check_application_status` | `applicant_id: str` | applicant name, program, status, next_step (completed/pending), missing docs |

---

## Example Conversation

```
User: What programs do you have in computer science?
[calls get_program_info("Computer Science")]
Bot: We offer Computer Science (MS), a 2-year program at $45,000/year. 
     Prerequisites include a Bachelor's in CS or a related field...

User: What's the deadline?
[calls get_deadlines("Computer Science") — reuses "Computer Science" from prior turn]
Bot: Application deadline is 2026-01-15. Documents are due 2026-02-01, 
     and we'll notify you by 2026-03-30.

User: I'm APP-1042. What's my status?
[calls check_application_status("APP-1042")]
Bot: Hi Jordan! Your application for Computer Science (MS) is "Documents Pending." 
     You still need to submit official transcripts, TOEFL score, and a second 
     recommendation letter. That's your next action.

User: Can I get a fee waiver?
[no tool call — out of scope]
Bot: I'd recommend speaking with an enrollment counselor for that. Would you like me to connect you?

User: What docs do I still need?
[calls check_application_status("APP-1042") — reuses applicant ID]
Bot: Official transcripts, TOEFL score report, and a second letter of recommendation.
```

---

## Model & Limits

**Model:** `openai/gpt-oss-20b` (OpenAI's open-source 20B model, hosted on Groq)
- **Why:** Explicitly trained for OpenAI's tool-calling protocol; fast; free tier is generous
- **License:** Apache 2.0 (open weights)
- **Speed:** ~100 tokens/sec on Groq's hardware
- **Daily limit:** 200,000 tokens/day (free tier) — enough for 80+ full test conversations

No per-minute rate limit. No charges for the free tier (though Groq offers paid plans for production use).

---

## Dataset Overview

### Programs (6)
- Computer Science (MS)
- Data Science (MS)
- Business Administration (MBA)
- Mechanical Engineering (MS)
- Psychology (MA)
- Public Health (MPH)

Each program includes:
- Duration, tuition, prerequisites
- Application deadlines
- **Canonical application roadmap** (10–12 ordered steps) injected into the system prompt

### Applicants (6)
- APP-1042 (Jordan Lee) — CS, Documents Pending
- APP-1043 (Priya Shah) — Data Science, Under Review
- APP-1044 (Marcus Chen) — MBA, Accepted
- APP-1045 (Aisha Khan) — Mech Eng, Application Started
- APP-1046 (Diego Martinez) — Psychology, Interview Scheduled
- APP-1047 (Sofia Rossi) — Public Health, Waitlisted

Each applicant's `next_step` is a dict of `{completed: [...], pending: [...]}` so EDMOnd can answer "how many steps do I have left?" with an exact count.

---

## System Prompt Highlights

The prompt enforces:
1. **Scope** — only programs, deadlines, application status
2. **Grounding** — facts come from tools, not LLM memory
3. **Memory** — reuse applicant IDs and program names without re-asking
4. **Escalation** — warm redirect for out-of-scope (fee waivers, housing, visas, etc.)
5. **Tone** — warm, supportive, specific, no filler
6. **Roadmap cross-reference** — match applicant progress against program roadmaps to answer progress questions

---

## Testing

### Run the regression test suite
```bash
python test_scenarios.py
```

Tests three scenarios:
1. **Case-study 5-turn smoke test** — programs → deadlines → status → escalation → docs
2. **Progress tracking + redirect** — applicant steps-left logic + off-topic handling
3. **Different program + grounding** — Data Science, accepted applicant, hallucination guard

Each turn prints the tool calls and checks that the expected tool fired.

---

## Deployment

### Docker on your machine
```bash
docker build -t edmond:latest .
docker run -p 8501:8501 edmond:latest
```

Visit `http://localhost:8501`.

### Deploy to cloud
The Dockerfile is compatible with any container platform:
- **AWS ECS, EC2** — push image to ECR, run on EC2
- **Google Cloud Run** — `gcloud run deploy ...`
- **Azure Container Instances** — `az container create ...`
- **Heroku** — use `heroku.yml` or Dockerfile
- **DigitalOcean App Platform** — connect your GitHub repo

For production, add:
- Reverse proxy (nginx) for SSL/TLS
- Environment variable injection for API keys (don't bake .env into the image)
- Logs aggregation (CloudWatch, Stackdriver, etc.)

---

## Customization

### Add more programs or applicants
Edit `data/university_db.json`:
```json
"your_program": {
  "program_name": "Your Program (MS)",
  "duration": "2 years",
  "tuition": "$50,000/year",
  "prerequisites": ["Bachelor's in X", "..."],
  "application_steps": [
    "Create account",
    "Submit form",
    "..."
  ],
  "deadlines": {
    "application_deadline": "2026-XX-XX",
    "document_submission_deadline": "2026-XX-XX",
    "decision_notification_date": "2026-XX-XX"
  }
}
```

The system prompt will auto-inject the roadmap.

### Change the model
Edit `agent.py`, line ~25:
```python
MODEL_NAME = "openai/gpt-oss-20b"  # Change this
```

Other Groq-hosted open-source models:
- `llama-3.1-70b-versatile` — Meta's Llama (larger, may be slower)
- `mixtral-8x7b-32768` — Mixture of Experts (good for reasoning)
- `gemma-7b-it` — Google's Gemma (smaller, faster)

### Adjust tone or behavior
Edit `agent.py`, the `SYSTEM_PROMPT` variable. The prompt is the "constitution" — change it and the agent's behavior shifts immediately.

---

## Troubleshooting

### "Invalid operation: response.text requires a valid Part"
**Old issue with Gemini.** You're on Groq now, should not happen. If it does, check your Groq API key is valid.

### "429 Quota exceeded"
Groq free tier is 200k tokens/day. You've hit the daily limit. Wait until midnight UTC or upgrade to a paid plan.

### "Tool execution failed"
Check `data/university_db.json` — a tool tried to look up a program or applicant that doesn't exist. The agent should gracefully handle this and offer to help with a program we do have.

### Docker container exits immediately
Run `docker logs <container_id>` to see the error. Usually it's a missing `.env` or invalid API key.

---

## Contributing

This is a case study / reference implementation. Feel free to fork and extend:
- Add more programs and applicants
- Integrate a real database instead of JSON
- Add authentication for student portals
- Multi-language support
- Integration with admissions software (Slate, Salesforce, etc.)

---

## License

This project is provided as-is for educational purposes. 

**Model licenses:**
- `openai/gpt-oss-20b` — Apache 2.0
- Groq API terms — see [groq.com](https://groq.com)

---

## Technical Details

For a deeper dive into the architecture, data model, system prompt, and how conversations flow, see `EDMOnd_Project_Overview.docx`.

---

## Questions?

- Check the logs tab in the Streamlit UI to see tool calls
- Run `python test_scenarios.py` to verify functionality
- Review `agent.py` for the system prompt and tool schemas
- Review `data/university_db.json` for the dataset

---

**Built with:**
- [Groq API](https://groq.com) — fast inference on open-source models
- [OpenAI GPT-OSS-20B](https://huggingface.co/OpenAI) — open weights, Apache 2.0
- [Streamlit](https://streamlit.io/) — web UI
- [Python](https://www.python.org/)
- [Docker](https://www.docker.com/)

**Case study inspired by:** [Agentic AI Case Study — 1 hour](https://github.com/anthropics/anthropic-sdk-python/blob/main/examples/case_study.md)
