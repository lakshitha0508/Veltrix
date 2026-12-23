"""AI provider abstraction. Add providers by subclassing AIProvider."""
import json, os, urllib.request, urllib.error
from abc import ABC, abstractmethod

REQUIRED = {"module_name": str, "interfaces": list, "architecture": str, "rtl": str, "verification_plan": list}

class AIError(Exception): ...

def validate(d: dict) -> dict:
    for k, t in REQUIRED.items():
        if not isinstance(d.get(k), t):
            raise AIError(f"AI output missing or invalid field: {k}")
    if "module" not in d["rtl"] or "endmodule" not in d["rtl"]:
        raise AIError("AI RTL does not contain a module.")
    return d

class AIProvider(ABC):
    @abstractmethod
    def design_from_spec(self, spec: str) -> dict: ...

    @abstractmethod
    def complete(self, prompt: str) -> str: ...

class OllamaProvider(AIProvider):
    def __init__(self):
        self.url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:3b")

    def complete(self, prompt: str) -> str:
        req = urllib.request.Request(f"{self.url}/api/generate", method="POST",
            data=json.dumps({"model": self.model, "prompt": prompt, "stream": False,
                             "options": {"temperature": 0.2}}).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.loads(r.read())["response"]
        except urllib.error.HTTPError as e:
            raise AIError(f"Ollama HTTP {e.code}: {e.read().decode()}")
        except Exception as e:
            raise AIError(f"Ollama unavailable or returned bad output: {e}")

    def design_from_spec(self, spec: str) -> dict:
        prompt = ("You are an RTL design engineer. Return ONLY JSON with keys: module_name (str), "
                  "interfaces (list of {name,direction,width}), architecture (str), rtl (SystemVerilog str), "
                  f"verification_plan (list of str).\nSpecification: {spec}")
        req = urllib.request.Request(f"{self.url}/api/generate", method="POST",
            data=json.dumps({"model": self.model, "prompt": prompt, "format": "json", "stream": False}).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                raw = json.loads(r.read())["response"]
            return validate(json.loads(raw))
        except AIError:
            raise
        except Exception as e:
            raise AIError(f"Ollama unavailable or returned bad output: {e}")

def get_provider() -> AIProvider:
    return OllamaProvider()
