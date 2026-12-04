"""Fetch the Inoreader team-label JSON feed and keep every item seen in the last few days.

The output feed only holds the newest items, so this script merges each snapshot into
feed/items.json (keyed by item id). Claude's scheduled runs read that file.
Standard library only.
"""
import datetime
import json
import os
import pathlib
import urllib.request

FEED_URL = os.environ.get("FEED_URL", "").strip()
if not FEED_URL:
    raise SystemExit("FEED_URL is not set: add it as a repository secret (Settings > Secrets and variables > Actions).")
KEEP_DAYS = 5          # long enough for Monday's window (Friday 09:00 onwards)
MAX_CONTENT = 8000     # characters of content_html kept per item, to keep the file small

out = pathlib.Path("feed")
out.mkdir(exist_ok=True)
now = datetime.datetime.now(datetime.timezone.utc)


def parse_time(value, fallback):
    try:
        dt = datetime.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return fallback


# Ask for more than the default 20 items; Inoreader ignores the parameter if unsupported.
url = FEED_URL + ("&" if "?" in FEED_URL else "?") + "n=100"
request = urllib.request.Request(url, headers={"User-Agent": "dcso-ti-feed-relay/1.0"})
with urllib.request.urlopen(request, timeout=60) as response:
    feed = json.load(response)

feed_items = feed.get("items", [])
store_path = out / "items.json"
store = json.loads(store_path.read_text(encoding="utf-8")) if store_path.exists() else {}
items = store.get("items", {})

cutoff = now - datetime.timedelta(days=KEEP_DAYS)
new = 0
for item in feed_items:
    key = str(item.get("id") or item.get("url") or "")
    if not key or key in items:
        continue
    if parse_time(item.get("date_published") or item.get("date_modified"), now) < cutoff:
        continue
    item = dict(item)
    if isinstance(item.get("content_html"), str):
        item["content_html"] = item["content_html"][:MAX_CONTENT]
    item["_first_seen"] = now.isoformat(timespec="seconds")
    items[key] = item
    new += 1

items = {
    k: v for k, v in items.items()
    if parse_time(v.get("date_published") or v.get("date_modified") or v.get("_first_seen"), now) >= cutoff
}

published = sorted(
    parse_time(i.get("date_published") or i.get("date_modified"), now) for i in feed_items
)
store = {
    "updated": now.isoformat(timespec="seconds"),
    "last_snapshot": {
        "item_count": len(feed_items),
        "oldest": published[0].isoformat(timespec="seconds") if published else None,
        "newest": published[-1].isoformat(timespec="seconds") if published else None,
        "new_items": new,
    },
    "items": items,
}
if new or not store_path.exists():
    store_path.write_text(json.dumps(store, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"Snapshot: {len(feed_items)} items, {new} new, {len(items)} kept")
