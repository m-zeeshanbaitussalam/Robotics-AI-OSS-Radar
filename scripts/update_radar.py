"""Fetch live GitHub rankings per category and write history, Markdown & Pages dashboard."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.radar import compute_velocity, merge_and_rank, render_dashboard_html, render_markdown  # noqa: E402


def gh_search_repos(query: str, per_page: int = 20, use_gh_cli: bool = False) -> list:
    params = urllib.parse.urlencode({
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": str(min(per_page, 30)),
    })
    if use_gh_cli:
        env = dict(os.environ)
        env["PATH"] = env.get("PATH", "") + r";C:\Program Files\GitHub CLI"
        gh = shutil.which("gh", path=env["PATH"]) or "gh"
        proc = subprocess.run(
            [
                gh, "api", "-X", "GET", "search/repositories",
                "-f", f"q={query}",
                "-f", "sort=stars",
                "-f", "order=desc",
                "-F", f"per_page={min(per_page, 30)}",
            ],
            capture_output=True, env=env,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.decode("utf-8", "replace"))
        return json.loads(proc.stdout.decode("utf-8")).get("items", [])

    url = f"https://api.github.com/search/repositories?{params}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Robotics-AI-OSS-Radar/1.0",
    }
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("items", [])


def load_previous_snapshot(history_dir: Path, today: str) -> dict | None:
    if not history_dir.exists():
        return None
    files = sorted(p for p in history_dir.glob("*.json") if p.stem < today)
    if not files:
        return None
    return json.loads(files[-1].read_text(encoding="utf-8"))


def main():
    use_gh_cli = "--use-gh" in sys.argv
    cfg = json.loads((ROOT / "config" / "categories.json").read_text(encoding="utf-8"))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    limit = int(cfg.get("per_category_limit", 20))

    raw_cats = {}
    for cat in cfg["categories"]:
        combined = []
        queries = cat.get("queries") or [cat["query"]]
        for q in queries:
            print(f"Fetching [{cat['id']}] {q} ...", flush=True)
            combined.extend(gh_search_repos(q, per_page=max(limit, 20), use_gh_cli=use_gh_cli))
            time.sleep(2.2)
        raw_cats[cat["id"]] = merge_and_rank(combined, limit=limit)

    history_dir = ROOT / "data" / "history"
    history_dir.mkdir(parents=True, exist_ok=True)
    prev = load_previous_snapshot(history_dir, today)

    snapshot = compute_velocity({"date": today, "categories": raw_cats}, prev)
    (history_dir / f"{today}.json").write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    (ROOT / "data" / "latest.json").write_text(json.dumps(snapshot, indent=2), encoding="utf-8")

    rank_dir = ROOT / "rankings"
    rank_dir.mkdir(parents=True, exist_ok=True)
    for cat in cfg["categories"]:
        md = render_markdown(
            cat["name"],
            cat.get("description", ""),
            snapshot["categories"][cat["id"]],
            today,
            snapshot.get("prev_date"),
        )
        (rank_dir / f"{cat['id']}.md").write_text(md, encoding="utf-8")

    docs_dir = ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "index.html").write_text(render_dashboard_html(cfg, snapshot), encoding="utf-8")
    print(f"DONE: updated snapshot {today} ({sum(len(v) for v in raw_cats.values())} repos across {len(raw_cats)} categories).")


if __name__ == "__main__":
    main()
