import os, json, urllib.request, urllib.error

url = os.getenv("OLLAMA_URL", "http://localhost:11434")
print("URL used:", url)

req = urllib.request.Request(
    f"{url}/api/generate", method="POST",
    data=json.dumps({"model": "qwen2.5-coder:3b", "prompt": "hi", "stream": False}).encode(),
    headers={"Content-Type": "application/json"},
)
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        print("OK:", r.read()[:200])
except urllib.error.HTTPError as e:
    print("HTTP error:", e.code)
    print("Body:", e.read().decode())
