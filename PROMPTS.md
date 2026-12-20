# AI-usage log

How this project was built with AI, including what broke and how I steered the fixes.
Tools: **Claude** (design, code, debugging, iteration) and **ChatGPT** (pink UI styling only).
Everything below is what actually happened during the build, in order.

## 1. The brief
I gave Claude the full Context War challenge text (read policy, trust the latest official record, return `decision`
plus at most five evidence IDs, scoring formula).

Claude proposed: a small FastAPI service where an LLM reasons over the **whole** packet under explicit authority rules,
with plain-code validation so the response is never invalid (the spec zeroes invalid responses).
I went with that instead of a rules-only parser, because the records are free text and a regex parser would be brittle.

## 2. Making it submittable
I pasted the contest's submission requirements. Claude added a landing page and `/health`, `requirements.txt`,
`render.yaml`, a README and this log, so the repo is cloneable and the URL is something a judge can open.

## 3. Problem: no paid API credit, so I asked for a free route
I had no Anthropic credit. I asked for a fully free setup and Claude switched the runtime LLM to the
**Google Gemini free tier** (Groq and Anthropic stay as optional providers selected by which key is set).

## 4. Debugging loop (real failures)
| What I saw | Cause | Fix |
|---|---|---|
| Every case returned `insufficient_info` | The safe fallback was hiding API errors | I asked Claude to show the real error. It added a visible `FALLBACK ... Error:` reason line |
| `HTTP 404: gemini-2.5-flash is no longer available to new users` | Google retired the model for new keys | Switched the default to `gemini-3.5-flash-lite` and added an automatic model fallback chain |
| "No records regarding Priya" for a Karan packet | I had pasted a question and records from different samples | Claude added 8 one-click presets that load question and records together, and show the question in the result |
| Result spinner never finished | Several models and retries could add up to minutes | Added a hard ~55 s budget per case, shorter timeouts, a 100 s UI timeout, and `check_key.py` to measure model speed |
| Local score run returned "got None None / INVALID" | Responses timed out before the fix above | Same time-budget fix; scorer now prints the failure reason |

## 5. Steering the answer quality
- **Spec update.** After reading the live-API spec (case ID echo, exact evidence rules per decision) I had Claude change the
  prompt to the organisers' rules: policy plus one disqualifier for `ineligible`; policy alone when nothing mentions the
  missing item; policy plus both records for a conflict. The API now also echoes `case_id`.
- **Evidence is where points are lost** (an extra record costs about 9 points). I asked Claude to raise precision, which led to:
  four worked examples in the prompt, a `roles` label for every cited record, and a code-side guard that drops anything
  labelled draft, message or unrelated and keeps only policy plus one disqualifier for `ineligible`.
  Claude unit-tested the guard with mocked model outputs (over-citing, a cited draft, duplicates and unknown IDs, garbage output).
- **A 30-document test suite** (`score_suite.py`) with distractor records and the contest scoring formula.
  Its self-test gives 100 for perfect answers, and an extra record gives 91.4, matching the formula.
- **Rate limits:** added a wait-and-retry for HTTP 429/503 and a switch to the next model when one is busy or retired.

## 6. UI
First a plain page, then I asked Claude for a ChatGPT prompt to restyle it pink. I gave ChatGPT the project zip with strict
constraints (keep element ids and the JavaScript logic, change only the CSS and layout).
ChatGPT returned a restyled project, but its backend was an older copy. Claude kept only the new design, merged it into the latest
backend, restored all eight presets, and verified the required element ids, the JavaScript syntax and that the page loads.

## 7. What I tested myself
- Asha/Nexa demo (final policy beats draft, rumour ignored): **eligible**, correct.
- Rahul/TechNova, Priya/Zenith Tech and Karan/Orbit Systems (correction replaces old CGPA): all behaved correctly in the UI.
- Changing one fact (for example lowering a CGPA, or adding a correction) flips the decision, as intended.
- The first 10-case run of `score_suite.py` failed on timeouts, which led to the time-budget fix in section 4.
  The suite is in the repo for anyone to run: `python score_suite.py http://localhost:8000`.

## 8. Honest limits
- Reasoning quality depends on a free LLM, so very tricky 30-record packets can still be mis-judged or over-cited.
- Free-tier latency can be high; the service returns a valid fallback instead of hanging.
- Render's free plan sleeps, so the first request after idle time can be slow.

## 9. Deployment
`render.yaml` for Render's free plan. The API key is an environment variable (`GEMINI_API_KEY`) and is never committed.
