"""Call every API listed in apis.json once and print what came back, as JSON.

Read-only: it sends one GET per API and changes nothing, so there is no
--confirm flag. The list of APIs lives in ../apis.json, not in this file —
add an API there, not here.

    python .claude/skills/check-apis/scripts/check_apis.py
    python .claude/skills/check-apis/scripts/check_apis.py --name "Open-Meteo"

Exits 0 when every API answered, 1 when any did not, 2 when apis.json or a key
is missing.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = SKILL_DIR.parent.parent.parent
APIS_FILE = SKILL_DIR / "apis.json"
PLACEHOLDER = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")


def fail(message):
    print(json.dumps({"error": message}, indent=2))
    sys.exit(2)


def load_env():
    """Load .env into the environment. Values are never printed."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        fail("python-dotenv is not installed. Activate the venv first: source venv/bin/activate")
    load_dotenv(PROJECT_DIR / ".env")


def fill_in(template):
    """Swap each {ENV_VAR} for its value. A missing key stops the run."""
    names = PLACEHOLDER.findall(template)
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        fail(f"{', '.join(missing)} is not set. Put it in .env (name=value); never paste it into the chat.")
    secrets = [os.environ[n] for n in names]
    return PLACEHOLDER.sub(lambda m: os.environ[m.group(1)], template), secrets


def trim(value, depth=0):
    """Keep the shape of a response, not all of it: 3 list items, 200 characters, 4 levels."""
    if depth >= 4:
        return "…"
    if isinstance(value, dict):
        return {k: trim(v, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        kept = [trim(v, depth + 1) for v in value[:3]]
        if len(value) > 3:
            kept.append(f"… {len(value) - 3} more")
        return kept
    if isinstance(value, str) and len(value) > 200:
        return value[:200] + "…"
    return value


def scrub(text, secrets):
    # Some APIs echo the key back in their response. It must not reach the screen.
    for secret in secrets:
        text = text.replace(secret, "***")
    return text


def check(api):
    url, secrets = fill_in(api["url"])
    request = urllib.request.Request(url, headers={"User-Agent": "cbis-final-project"})
    for header, template in api.get("headers", {}).items():
        value, header_secrets = fill_in(template)
        request.add_header(header, value)
        secrets += header_secrets

    result = {"name": api["name"], "url": api["url"]}
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = response.read().decode("utf-8", errors="replace")
            result["status"] = response.status
            result["content_type"] = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        result["status"] = e.code
        result["content_type"] = e.headers.get("Content-Type", "")
    except (urllib.error.URLError, TimeoutError) as e:
        result.update(ok=False, status=None, error=scrub(str(e), secrets))
        return result
    result["ms"] = round((time.monotonic() - started) * 1000)
    result["ok"] = 200 <= result["status"] < 300

    body = scrub(body, secrets)
    try:
        result["response"] = trim(json.loads(body))
    except ValueError:
        result["response"] = trim(body)
    return result


def main():
    parser = argparse.ArgumentParser(description="Call each API in apis.json once and print the result.")
    parser.add_argument("--name", help="check only the API with this name")
    args = parser.parse_args()

    if not APIS_FILE.exists():
        fail(f"{APIS_FILE.relative_to(PROJECT_DIR)} is missing.")
    apis = json.loads(APIS_FILE.read_text())["apis"]
    if args.name:
        apis = [a for a in apis if a["name"] == args.name]
        if not apis:
            fail(f"No API named {args.name!r} in apis.json.")
    if not apis:
        fail("apis.json lists no APIs. Add one entry per API in prd.md section 8.")

    load_env()
    results = [check(api) for api in apis]
    print(json.dumps(results, indent=2, ensure_ascii=False))
    sys.exit(0 if all(r["ok"] for r in results) else 1)


if __name__ == "__main__":
    main()
