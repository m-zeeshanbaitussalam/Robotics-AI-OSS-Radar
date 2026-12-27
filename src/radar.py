"""Core ranking, star-velocity computation, Markdown & interactive dashboard renderer.

Author: Muhammad Zeeshan (https://github.com/m-zeeshanbaitussalam)
License: MIT
"""
from datetime import date
import html
import json


def normalize_repo(raw: dict) -> dict:
    """Normalize either GitHub API payloads or pre-normalized snapshot entries."""
    full_name = raw.get("full_name", "")
    url = raw.get("html_url") or raw.get("url") or f"https://github.com/{full_name}"
    if "api.github.com/repos/" in url:
        url = url.replace("https://api.github.com/repos/", "https://github.com/")
    return {
        "full_name": full_name,
        "url": url,
        "stars": int(raw.get("stars", raw.get("stargazers_count", 0))),
        "forks": int(raw.get("forks", raw.get("forks_count", 0))),
        "language": raw.get("language") or "—",
        "description": (raw.get("description") or "").replace("\n", " ").strip()[:180],
        "pushed_at": raw.get("pushed_at") or "",
        "topics": list(raw.get("topics") or [])[:6],
    }


def merge_and_rank(raw_items: list, limit: int = 20) -> list:
    """Deduplicate by full_name (keeping highest star count) and rank descending."""
    best = {}
    for item in raw_items:
        norm = normalize_repo(item)
        key = norm["full_name"].lower()
        if not key:
            continue
        if key not in best or norm["stars"] > best[key]["stars"]:
            best[key] = norm
    ordered = sorted(best.values(), key=lambda r: (-r["stars"], r["full_name"].lower()))[:limit]
    for idx, rec in enumerate(ordered, 1):
        rec["rank"] = idx
    return ordered


def compute_velocity(curr: dict, prev: dict | None) -> dict:
    """Attach delta_stars & stars_per_day honestly (None on baseline single snapshot)."""
    prev_map = {}
    days = None
    if prev and prev.get("date") and curr.get("date"):
        try:
            d_curr = date.fromisoformat(curr["date"][:10])
            d_prev = date.fromisoformat(prev["date"][:10])
            delta_d = (d_curr - d_prev).days
            if delta_d > 0:
                days = delta_d
        except ValueError:
            days = None
        for cat_items in (prev.get("categories") or {}).values():
            for it in cat_items:
                prev_map[it.get("full_name", "").lower()] = int(it.get("stars", it.get("stargazers_count", 0)))

    out_cats = {}
    for cid, items in (curr.get("categories") or {}).items():
        enriched = []
        for idx, it in enumerate(items, 1):
            norm = normalize_repo(it)
            norm["rank"] = int(it.get("rank", idx))
            key = norm["full_name"].lower()
            if prev is not None and key in prev_map:
                delta = norm["stars"] - prev_map[key]
                norm["delta_stars"] = delta
                norm["stars_per_day"] = round(delta / days, 2) if days else None
            else:
                norm["delta_stars"] = None
                norm["stars_per_day"] = None
            enriched.append(norm)
        out_cats[cid] = enriched

    return {
        "date": curr.get("date", ""),
        "prev_date": prev.get("date") if prev else None,
        "categories": out_cats,
    }


def render_markdown(title: str, description: str, items: list, snap_date: str, prev_date: str | None) -> str:
    """Render a clean ranked Markdown table for one radar category."""
    vel_note = (
        f"Star velocity computed vs `{prev_date}`."
        if prev_date
        else "Baseline snapshot — daily velocity (`Δ★/day`) activates automatically on the second snapshot."
    )
    lines = [
        f"# {title}",
        "",
        f"> {description}  ",
        f"> Snapshot: `{snap_date}` · {vel_note}",
        "",
        "| Rank | Repository | Stars | Forks | Δ★ / day | Lang | Last Push | Description |",
        "|---:|---|---:|---:|---:|---|---|---|",
    ]
    for r in items:
        vel = f"{r['stars_per_day']:+.2f}" if r.get("stars_per_day") is not None else "—"
        push = (r.get("pushed_at") or "")[:10] or "—"
        desc = (r.get("description") or "").replace("|", "\\|")
        lines.append(
            f"| {r['rank']} | [{r['full_name']}]({r['url']}) | {r['stars']:,} | {r['forks']:,} | {vel} | `{r['language']}` | {push} | {desc} |"
        )
    lines.append("")
    return "\n".join(lines)


def render_dashboard_html(config: dict, snapshot: dict) -> str:
    """Render a self-contained dark-mode interactive GitHub Pages dashboard."""
    title = html.escape(config.get("title", "Robotics & Edge-AI OSS Radar"))
    payload = {
        "title": config.get("title", "Robotics & Edge-AI OSS Radar"),
        "date": snapshot.get("date", ""),
        "prev_date": snapshot.get("prev_date"),
        "categories": [
            {
                "id": c["id"],
                "name": c["name"],
                "description": c.get("description", ""),
                "repos": snapshot.get("categories", {}).get(c["id"], []),
            }
            for c in config.get("categories", [])
        ],
    }
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
  :root {{ --bg:#050b16; --panel:#0c172a; --line:#1e3050; --ink:#e2e8f0; --mut:#94a3b8; --ac:#38bdf8; --ok:#4ade80; --warn:#fbbf24; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:radial-gradient(circle at 85% 10%,#0d2542,transparent 40%),var(--bg); color:var(--ink); font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif; }}
  main {{ max-width:1240px; margin:0 auto; padding:28px 20px 60px; }}
  h1 {{ margin:0 0 6px; font-size:clamp(26px,4vw,40px); letter-spacing:-0.8px; }}
  .sub {{ color:var(--mut); margin:0 0 22px; }}
  .bar {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin:16px 0; }}
  .pill {{ padding:8px 14px; border-radius:999px; border:1px solid var(--line); background:var(--panel); color:var(--ink); cursor:pointer; font-weight:600; font-size:13px; }}
  .pill.active {{ border-color:var(--ac); color:var(--ac); background:#0d233a; }}
  input[type=search] {{ flex:1; min-width:220px; padding:9px 14px; border-radius:10px; border:1px solid var(--line); background:var(--panel); color:var(--ink); font:inherit; }}
  .stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin:18px 0; }}
  .card {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:14px 16px; }}
  .card b {{ display:block; font-size:24px; color:var(--ac); }}
  .card span {{ color:var(--mut); font-size:12px; text-transform:uppercase; letter-spacing:.08em; }}
  table {{ width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--line); border-radius:12px; overflow:hidden; }}
  th,td {{ padding:11px 12px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }}
  th {{ font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--mut); background:#0a1324; cursor:pointer; }}
  a {{ color:#7dd3fc; text-decoration:none; font-weight:600; }}
  a:hover {{ text-decoration:underline; }}
  .lang {{ display:inline-block; padding:2px 8px; border-radius:6px; border:1px solid var(--line); font-size:12px; color:#fde68a; }}
  .vel {{ color:var(--ok); font-weight:700; }}
  footer {{ margin-top:28px; color:var(--mut); font-size:13px; }}
</style>
</head>
<body><main>
  <h1>{title}</h1>
  <p class="sub">Automated daily GitHub open-source tracker for Drones, ROS 2, FOC/BLDC, KiCad/PCB, CAD-as-Code &amp; Edge-AI · Curated by <strong>Muhammad Zeeshan</strong></p>
  <div class="stats" id="stats"></div>
  <div class="bar" id="tabs"></div>
  <div class="bar"><input id="q" type="search" placeholder="Filter repositories, languages, or descriptions…"></div>
  <table><thead><tr><th>#</th><th>Repository</th><th>Stars</th><th>Forks</th><th>Δ★/day</th><th>Language</th><th>Updated</th></tr></thead><tbody id="rows"></tbody></table>
  <footer id="foot"></footer>
</main>
<script>window.__RADAR_DATA__ = {safe_json};</script>
<script>
const D = window.__RADAR_DATA__;
let activeCat = D.categories[0] ? D.categories[0].id : "";
function fmt(n){{ return Number(n||0).toLocaleString(); }}
function esc(s){{ return String(s||"").replace(/[&<>"']/g,c=>({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c])); }}
function drawStats(){{
  const totalRepos = D.categories.reduce((a,c)=>a+c.repos.length,0);
  const totalStars = D.categories.reduce((a,c)=>a+c.repos.reduce((s,r)=>s+(r.stars||0),0),0);
  document.getElementById("stats").innerHTML = `
    <div class="card"><b>${{D.categories.length}}</b><span>Categories</span></div>
    <div class="card"><b>${{totalRepos}}</b><span>Ranked Repos</span></div>
    <div class="card"><b>${{fmt(totalStars)}}</b><span>Combined Stars</span></div>
    <div class="card"><b>${{esc(D.date||"—")}}</b><span>Latest Snapshot</span></div>`;
  document.getElementById("foot").textContent = D.prev_date
    ? `Velocity compared against ${{D.prev_date}}. Data fetched from GitHub REST API.`
    : `Baseline snapshot (${{D.date||"pending"}}) — daily star velocity activates automatically on snapshot #2.`;
}}
function drawTabs(){{
  document.getElementById("tabs").innerHTML = D.categories.map(c=>
    `<button class="pill ${{c.id===activeCat?"active":""}}" data-id="${{c.id}}">${{esc(c.name)}}</button>`
  ).join("");
  document.querySelectorAll(".pill").forEach(b=>b.onclick=()=>{{ activeCat=b.dataset.id; drawTabs(); drawRows(); }});
}}
function drawRows(){{
  const cat = D.categories.find(c=>c.id===activeCat) || {{repos:[]}};
  const q = document.getElementById("q").value.trim().toLowerCase();
  const list = cat.repos.filter(r=>!q || `${{r.full_name}} ${{r.language}} ${{r.description}}`.toLowerCase().includes(q));
  document.getElementById("rows").innerHTML = list.map(r=>`<tr>
    <td>${{r.rank}}</td>
    <td><a href="${{esc(r.url)}}" target="_blank" rel="noopener">${{esc(r.full_name)}}</a><div style="color:#94a3b8;font-size:12px;margin-top:2px">${{esc(r.description)}}</div></td>
    <td>${{fmt(r.stars)}}</td>
    <td>${{fmt(r.forks)}}</td>
    <td class="vel">${{r.stars_per_day==null?"—":(r.stars_per_day>=0?"+":"")+r.stars_per_day.toFixed(2)}}</td>
    <td><span class="lang">${{esc(r.language)}}</span></td>
    <td style="white-space:nowrap">${{esc((r.pushed_at||"").slice(0,10)||"—")}}</td>
  </tr>`).join("") || `<tr><td colspan="7" style="color:#94a3b8">No matching repositories.</td></tr>`;
}}
document.getElementById("q").addEventListener("input", drawRows);
drawStats(); drawTabs(); drawRows();
</script></body></html>
"""
