import os, json, time, urllib.request, urllib.error
from app import load_env

load_env()
key = os.environ["LLM_API_KEY"]
base = "https://generativelanguage.googleapis.com/v1beta/"

d = json.load(urllib.request.urlopen(base + "models?key=" + key, timeout=20))
skip = ("tts", "image", "live", "audio", "embed", "robotics", "computer", "vision")
names = [m["name"] for m in d["models"]
         if "generateContent" in m["supportedGenerationMethods"]
         and "flash" in m["name"] and not any(s in m["name"] for s in skip)][:6]

body = json.dumps({"contents": [{"parts": [{"text": "Say hi in 3 words"}]}]}).encode()
for name in names:
    req = urllib.request.Request(base + name + ":generateContent?key=" + key, data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    t = time.time()
    try:
        urllib.request.urlopen(req, timeout=20)
        print(name, "-> OK", round(time.time() - t, 1), "s")
    except urllib.error.HTTPError as e:
        print(name, "-> HTTP", e.code, round(time.time() - t, 1), "s")
    except Exception as e:
        print(name, "->", type(e).__name__, round(time.time() - t, 1), "s")