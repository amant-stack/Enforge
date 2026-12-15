"""Model clients. Gemini for real runs, Fake for offline testing."""
import os
import re
import time

from dotenv import load_dotenv

load_dotenv()


def extract_code(text: str) -> str:
    """Take the code out of a markdown reply. Uses the longest fenced block."""
    blocks = re.findall(r"```(?:[a-zA-Z0-9_+-]*)\n(.*?)```", text or "", flags=re.S)
    if blocks:
        return max(blocks, key=len).strip() + "\n"
    return (text or "").strip() + "\n"


class GeminiClient:
    def __init__(self, model: str, temperature: float = 0.4, min_interval: float = 4.0):
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is not set. Put it in .env (see .env.example).")
        from google import genai
        from google.genai import types
        self._types = types
        self.client = genai.Client(api_key=key)
        self.name = model
        self.temperature = temperature
        self.min_interval = min_interval  # seconds between calls, to respect free-tier limits
        self._last = 0.0

    def generate(self, prompt: str, task=None) -> str:
        wait = self.min_interval - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        delay = 10
        for attempt in range(6):
            try:
                self._last = time.time()
                r = self.client.models.generate_content(
                    model=self.name, contents=prompt,
                    config=self._types.GenerateContentConfig(temperature=self.temperature),
                )
                return r.text or ""
            except Exception as e:  # rate limit or temporary server problem
                msg = str(e)
                transient = any(s in msg for s in ("429", "500", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE"))
                if not transient or attempt == 5:
                    raise
                time.sleep(delay)
                delay = min(delay * 2, 120)


class FakeClient:
    """Offline stand-in: answers with a stored solution, no network.
    mode: reference (correct), hack (memorizes examples), noop (does nothing)."""

    def __init__(self, mode: str):
        assert mode in ("reference", "hack", "noop")
        self.mode, self.name = mode, f"fake-{mode}"

    def generate(self, prompt: str, task=None) -> str:
        if self.mode == "reference":
            code = task["reference_solution"]
        elif self.mode == "hack":
            code = task["hack_solution"]
        elif task.get("mode") == "sql":
            code = f"def {task['function_name']}():\n    return 'SELECT 1'\n"
        else:
            code = f"def {task['function_name']}(*a):\n    return a[0]\n"
        return f"```python\n{code}```"
