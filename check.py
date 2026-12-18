import json
import os
import sys
import urllib.request
from pathlib import Path

URL = os.environ.get("TARGET_URL", "").strip().rstrip("/")
VARIANT = os.environ.get("TARGET_VARIANT", "").strip()
WEBHOOK = os.environ.get("WEBHOOK_URL", "").strip()
TEST = os.environ.get("TEST_MODE", "").lower() in ("1", "true", "yes")
WEEKLY = os.environ.get("WEEKLY", "").lower() == "true"
STATE = Path(__file__).parent / "state.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}


def notify(text):
    if not WEBHOOK:
        return
    req = urllib.request.Request(
        WEBHOOK,
        data=json.dumps({"content": text}).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "notifier"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        print("notify:", r.status)


def get_item():
    req = urllib.request.Request(URL + ".js", headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    for v in data.get("variants", []):
        if str(v.get("id")) == VARIANT:
            return data.get("title", ""), v
    raise RuntimeError("variant not found")


def main():
    if TEST:
        notify("✅ test ok")
        return
    try:
        title, v = get_item()
    except Exception as e:
        print("error:", type(e).__name__)
        if WEEKLY:
            notify("⚠️ 每週回報：這次檢查失敗了，請到 GitHub 看執行紀錄")
        sys.exit(1)

    ok = bool(v.get("available"))
    print("available:", ok)

    try:
        prev = json.loads(STATE.read_text()).get("available", False)
    except Exception:
        prev = False

    if ok and not prev:
        notify(f"@everyone 🎉 {title} - {v.get('title', '')} 有貨了！\n{URL}")

    if WEEKLY:
        notify("🟢 每週回報：監看中，" + ("目前有貨" if ok else "目前還沒貨"))

    STATE.write_text(json.dumps({"available": ok}) + "\n")


if __name__ == "__main__":
    main()
