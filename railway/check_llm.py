"""Check the model key before Mem0 starts. Exit 1 with a message when no key is set (the
mem0 library can't start without one) or the provider rejects it; exit 0, possibly with a
warning, otherwise, including when the provider can't be reached, so an outage at boot
doesn't take Mem0 down. A key saved from the dashboard's Configuration page (stored in the
app database) counts as set."""
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/app")

key = os.environ.get("OPENAI_API_KEY", "").strip()


def saved_keys():
    """(llm key, embedder key) saved through POST /configure, if any."""
    try:
        from db import SessionLocal
        from models import Settings

        with SessionLocal() as db:
            row = db.get(Settings, "config_overrides")
        cfg = json.loads(row.value) if row else {}
    except Exception:
        return None, None
    get = lambda part: ((cfg.get(part) or {}).get("config") or {}).get("api_key")  # noqa: E731
    return get("llm"), get("embedder")


if not key:
    llm_key, emb_key = saved_keys()
    if llm_key and emb_key:
        print("OPENAI_API_KEY is empty; using the model keys saved in the dashboard's Configuration.")
        sys.exit(0)
    print("No model key is set. Put an OpenAI key in OPENAI_API_KEY on the Mem0 service (or an "
          "OpenRouter key there plus OPENAI_BASE_URL=https://openrouter.ai/api/v1), then redeploy.")
    sys.exit(1)


def probe(url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}", "User-Agent": "mem0-railway"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # network trouble: don't block the start
        return f"unreachable ({e.__class__.__name__})"


base = (os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
# OpenRouter lists models without a key, so ask about the key itself there.
url = base + ("/key" if "openrouter.ai" in base else "/models")
host = url.split("/")[2]
status = probe(url)
if status in (401, 403):
    print(f"The provider rejected OPENAI_API_KEY (HTTP {status} from {host}). "
          "Paste a valid key on the Mem0 service and redeploy.")
    sys.exit(1)
print("" if status == 200 else f"could not confirm OPENAI_API_KEY: {host} answered {status}")
