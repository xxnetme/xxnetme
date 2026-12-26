"""Refreshes shipped.json from the GitHub search API.

Counts merged pull requests authored by the owner in repositories the owner does not own.
Usage: GITHUB_TOKEN=... python assets/update_shipped.py OWNER
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

OUT = Path(__file__).parent / "shipped.json"


def search(query, page):
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
        {"q": query, "sort": "updated", "order": "desc", "per_page": 100, "page": page})
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-shipped"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def main():
    owner = sys.argv[1]
    query = f"is:pr is:merged author:{owner} -user:{owner}"
    items, page = [], 1
    while True:
        data = search(query, page)
        items += data["items"]
        if len(items) >= data["total_count"] or not data["items"] or page >= 10:
            break
        page += 1
    total = len(items)
    if total == 0:
        sys.exit("no merged pull requests found; keeping the previous data")
    counts = Counter(item["repository_url"].split("/repos/", 1)[1] for item in items)
    by_repo = [{"repo": name.split("/", 1)[1], "merged": n} for name, n in counts.most_common()]
    latest_items = sorted(items, key=lambda i: i.get("closed_at") or "", reverse=True)[:10]
    latest = [{"repo": i["repository_url"].rsplit("/", 1)[1], "number": i["number"]} for i in latest_items]
    OUT.write_text(json.dumps({"total": total, "by_repo": by_repo, "latest": latest}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(f"total={total} repos={len(by_repo)}")


if __name__ == "__main__":
    main()
