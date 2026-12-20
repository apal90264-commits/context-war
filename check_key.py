"""python check_key.py   (after: set GEMINI_API_KEY=...)
Tests your Gemini key on each model and prints status + seconds. Tells you why the app is slow."""
import os, time, httpx
key = os.getenv("GEMINI_API_KEY")
if not key:
    raise SystemExit("GEMINI_API_KEY is not set in this terminal. Run: set GEMINI_API_KEY=your_key")
for m in ("gemini-3.5-flash-lite", "gemini-3.5-flash"):
    t = time.time()
    try:
        r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                       params={"key": key}, timeout=60,
                       json={"contents": [{"parts": [{"text": "Reply with the single word: ok"}]}]})
        txt = r.text[:160].replace("\n", " ")
        print(f"{m:<24} HTTP {r.status_code}  {time.time()-t:5.1f}s  {txt}")
    except Exception as e:
        print(f"{m:<24} ERROR {type(e).__name__}  {time.time()-t:5.1f}s  {e}")
