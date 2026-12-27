"""TDD test suite for Robotics-AI-OSS-Radar (RED -> GREEN -> REFACTOR)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.radar import (  # noqa: E402
    compute_velocity,
    merge_and_rank,
    render_dashboard_html,
    render_markdown,
)


def _repo(full_name: str, stars: int, forks: int = 10, lang: str = "Python", desc: str = "desc"):
    return {
        "full_name": full_name,
        "html_url": f"https://github.com/{full_name}",
        "stargazers_count": stars,
        "forks_count": forks,
        "language": lang,
        "description": desc,
        "open_issues_count": 5,
        "pushed_at": "2026-12-27T00:00:00Z",
        "topics": ["robotics"],
    }


class TestRadar(unittest.TestCase):
    def test_merge_and_rank_deduplicates_and_sorts_desc(self):
        raw = [
            _repo("org/b", 1200),
            _repo("org/a", 5000),
            _repo("org/b", 1250),
            _repo("org/c", 300),
        ]
        ranked = merge_and_rank(raw, limit=2)
        self.assertEqual([r["full_name"] for r in ranked], ["org/a", "org/b"])
        self.assertEqual(ranked[1]["stars"], 1250)
        self.assertEqual(ranked[0]["rank"], 1)
        self.assertEqual(ranked[1]["rank"], 2)

    def test_compute_velocity_first_snapshot_is_none(self):
        curr = {"date": "2026-12-28", "categories": {"drones": [_repo("org/a", 1000)]}}
        out = compute_velocity(curr, prev=None)
        self.assertIsNone(out["categories"]["drones"][0]["stars_per_day"])
        self.assertIsNone(out["categories"]["drones"][0]["delta_stars"])

    def test_compute_velocity_two_snapshots_exact(self):
        prev = {
            "date": "2026-12-26",
            "categories": {"drones": [{"full_name": "org/a", "stars": 1000}]},
        }
        curr = {
            "date": "2026-12-28",
            "categories": {"drones": [{"full_name": "org/a", "stars": 1140, "rank": 1, "forks": 20, "language": "C++", "description": "d", "url": "https://github.com/org/a", "pushed_at": "2026-12-28T00:00:00Z", "topics": []}]},
        }
        out = compute_velocity(curr, prev=prev)
        item = out["categories"]["drones"][0]
        self.assertEqual(item["delta_stars"], 140)
        self.assertAlmostEqual(item["stars_per_day"], 70.0, places=2)

    def test_render_markdown_and_dashboard_html(self):
        snapshot = {
            "date": "2026-12-28",
            "prev_date": None,
            "categories": {
                "drones-uav": [
                    {
                        "rank": 1,
                        "full_name": "ArduPilot/ardupilot",
                        "url": "https://github.com/ArduPilot/ardupilot",
                        "stars": 14000,
                        "forks": 19000,
                        "language": "C++",
                        "description": "ArduPlane, ArduCopter, ArduRover",
                        "pushed_at": "2026-12-27T00:00:00Z",
                        "delta_stars": None,
                        "stars_per_day": None,
                    }
                ]
            },
        }
        cfg = {
            "title": "Robotics Radar",
            "categories": [{"id": "drones-uav", "name": "Drones, UAV & Flight Stacks", "description": "Autopilots"}],
        }
        md = render_markdown("Drones, UAV & Flight Stacks", "Autopilots", snapshot["categories"]["drones-uav"], "2026-12-28", None)
        self.assertIn("ArduPilot/ardupilot", md)
        self.assertIn("Baseline snapshot", md)
        html = render_dashboard_html(cfg, snapshot)
        self.assertIn("ArduPilot/ardupilot", html)
        self.assertIn("window.__RADAR_DATA__ =", html)
        # Ensure embedded JSON is strictly parseable
        marker = "window.__RADAR_DATA__ = "
        start = html.index(marker) + len(marker)
        end = html.index(";</script>", start)
        parsed = json.loads(html[start:end])
        self.assertEqual(parsed["date"], "2026-12-28")

    def test_prefers_html_url_over_api_url(self):
        raw = [{"full_name": "ArduPilot/ardupilot", "url": "https://api.github.com/repos/ArduPilot/ardupilot", "html_url": "https://github.com/ArduPilot/ardupilot", "stargazers_count": 16000}]
        ranked = merge_and_rank(raw, limit=5)
        self.assertEqual(ranked[0]["url"], "https://github.com/ArduPilot/ardupilot")


if __name__ == "__main__":
    unittest.main()
