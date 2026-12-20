# Context War: Placement Eligibility Agent

> Given a question and ~30 short records, decide whether a student qualifies for a placement drive,
> and prove it with the **fewest** records (at most five).

**Challenge:** Context War  |  **API:** `POST /api/context-war` (no sign-in)  |  **AI-usage log:** [PROMPTS.md](PROMPTS.md)

The live URL and the deployed commit are given in the submission form.

## The problem
A placement office has a packet of 30 records: policies (final and draft), official student records,
corrections, and unofficial messages. The hard part is not reading, it is **knowing which record to trust**:

- A **final policy** replaces its **draft**.
- An **official correction** replaces the record it corrects.
- A **chat rumour** never overrides an official record.
- One **proven disqualifier** is enough to rule a student out.
- If evidence is missing, or two equally official records conflict, the honest answer is *insufficient information*.

## What this does
```
POST /api/context-war
{ "case_id": "CW-001",
  "question": "Does Asha qualify for the Nexa drive?",
  "documents": [ {"id": "D1", "text": "Nexa drive policy (final): CGPA of at least 7.0 and zero active backlogs."},
                 {"id": "D2", "text": "Nexa drive policy (draft): CGPA of at least 7.5."},
                 {"id": "D3", "text": "Official transcript, Asha: CGPA 7.2."},
                 {"id": "D4", "text": "Message from a senior: Nexa now needs a CGPA of 8.0."},
                 {"id": "D5", "text": "Exam cell record, Asha: no active backlogs."} ] }

-> { "case_id": "CW-001", "decision": "eligible", "evidence": ["D1", "D3", "D5"], "reason": "..." }
```
`decision` is `eligible`, `ineligible` or `insufficient_info`. `evidence` is 1 to 5 distinct IDs taken from the request.
The draft (D2) and the rumour (D4) are correctly ignored. `reason` is an extra human-readable field.

## Try it
Open the live app (the root URL) and click a sample (Rahul, Priya, Karan, a conflict case, and more). The page shows a colour-coded
decision, a one-line reason, the cited records highlighted, and the exact API output.
Changing one fact (for example a CGPA, or a correction) flips the answer.

## How it works
1. **Reason over the whole packet.** All records go to an LLM (temperature 0) with explicit authority rules,
   the evidence-selection rules from the challenge, and four worked examples (eligible, correction, missing record, conflict).
2. **Label every citation.** The model tags each cited record as `policy`, `proof`, `disqualifier`, `gap` or `conflict`.
3. **Code-side safety layer.** Plain Python then removes anything the model itself marked as draft, message or unrelated,
   keeps only policy plus one disqualifier for `ineligible`, removes duplicates and unknown IDs, and caps at five.
4. **Never return an invalid response.** If the model errors or times out, the service retries inside a hard
   ~55-second budget, then falls back to a valid `insufficient_info` answer rather than an invalid one.

The service is intentionally small: one FastAPI file, no database, no hidden pre-built logic.

## Evidence rules the agent follows
| Decision | What is cited |
|---|---|
| `eligible` | the final policy + one current record proving each requirement |
| `ineligible` | the final policy + the single record proving one disqualifier |
| `insufficient_info` (record missing) | the final policy + any record showing the gap (e.g. "result pending"); the policy alone if nothing mentions it |
| `insufficient_info` (conflict) | the final policy + both conflicting records |

## Testing
`score_suite.py` builds ten 30-document cases (draft traps, rumours, corrections, pending results, conflicts,
deadlines, one-fact-flips-the-answer) and scores your server with the contest formula
(40 points for the decision + up to 60 for evidence).
```
python score_suite.py http://localhost:8000
```
What I tested, what broke and how I fixed it is logged in [PROMPTS.md](PROMPTS.md).

## Project structure
| File | Purpose |
|---|---|
| `main.py` | API, prompt, validation and the web UI |
| `score_suite.py` | 30-document test suite with the contest scoring formula |
| `check_key.py` | Checks that the LLM key works and how fast each model answers |
| `test_cases.py` | Five quick sanity cases |
| `render.yaml`, `requirements.txt` | Deployment |
| `PROMPTS.md` | AI-usage log |

## Run locally
```
pip install -r requirements.txt
set GEMINI_API_KEY=your_free_key      # Windows;  use `export` on Mac/Linux
python -m uvicorn main:app --port 8000
```
Then open http://localhost:8000. A free key comes from https://aistudio.google.com.

## Deploy
The repo includes `render.yaml`: connect the repo on Render as a Blueprint and set `GEMINI_API_KEY`.
Other free options (Groq) or paid (Anthropic) work by setting `GROQ_API_KEY` or `ANTHROPIC_API_KEY` instead.

## Known limits
- The reasoning is done by a free LLM, so very tricky 30-record packets can still be mis-judged or over-cited.
- The free tier can be rate-limited or slow; the service then returns a safe fallback instead of hanging.
- The first request after a period of inactivity can take about a minute on Render's free plan.

## Disclosure
- **Built with AI assistance.** Claude was used to design, write and iterate on the code; ChatGPT was used for the pink UI styling.
  The prompts and the test-and-fix loop are in [PROMPTS.md](PROMPTS.md).
- **Nothing pre-built** apart from open-source libraries: FastAPI, uvicorn and httpx.
- **LLM at runtime:** Google Gemini free tier (`gemini-3.5-flash-lite`, falling back to `gemini-3.5-flash`).
  Groq and Anthropic are optional alternatives in the code.
