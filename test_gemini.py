import os, json, time, urllib.request, urllib.error
from app import load_env

load_env()
url = os.environ["LLM_API_URL"] + "?key=" + os.environ["LLM_API_KEY"]
body = json.dumps({"contents": [{"parts": [{"text": "Say hi in 3 words"}]}]}).encode()
req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
t = time.time()
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        print("OK", r.status, round(time.time() - t, 1), "seconds")
        print(r.read().decode()[:300])
except urllib.error.HTTPError as e:
    print("HTTP", e.code, round(time.time() - t, 1), "seconds")
    print(e.read().decode()[:400])
except Exception as e:
    print("FAILED", type(e).__name__, round(time.time() - t, 1), "seconds")