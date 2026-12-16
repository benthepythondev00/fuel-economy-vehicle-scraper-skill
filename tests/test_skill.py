"""Offline tests for the Fuel Economy Vehicle Scraper agent skill package."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "fuel-economy-vehicle-scraper"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "query_fuel_economy.py"
ACTOR_URL = "https://apify.com/benthepythondev/fuel-economy-vehicle-scraper"

sys.path.insert(0, str(SKILL_DIR / "scripts"))
import query_fuel_economy as q  # noqa: E402


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL_MD.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", self.text, re.S)
        self.assertIsNotNone(m, "SKILL.md must start with YAML frontmatter")
        self.meta = {}
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            self.meta[key.strip()] = value.strip()
        self.body = m.group(2)

    def test_name_format(self):
        self.assertEqual(self.meta.get("name"), "fuel-economy-vehicle-scraper")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)

    def test_description(self):
        desc = self.meta.get("description", "")
        self.assertTrue(20 <= len(desc) <= 1024, len(desc))
        for word in ("FuelEconomy.gov", "Apify", "MPG", "emissions", "fuel cost"):
            self.assertIn(word, desc)

    def test_progressive_disclosure(self):
        self.assertLess(len(self.text.splitlines()), 220)
        self.assertIn("references/actor-inputs.md", self.body)
        self.assertIn("references/output-fields.md", self.body)
        self.assertIn("references/fueleconomy-api.md", self.body)
        self.assertIn("examples/real-sample-output.json", self.body)

    def test_public_prose_hygiene(self):
        for path in [
            SKILL_MD, ROOT / "README.md", ROOT / "llms.txt",
            SKILL_DIR / "references" / "actor-inputs.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "fueleconomy-api.md",
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path.name}")
            self.assertNotIn("\u2013", text, f"en dash in {path.name}")
            self.assertNotIn("github.io", text)
            self.assertNotIn("stripe.com", text)
            self.assertNotIn("gumroad", text)
            self.assertNotIn("rapidapi", text.lower())
            self.assertNotIn("paypal.com", text.lower())
            self.assertNotIn("api.market", text.lower())
            self.assertNotIn("whop.com", text.lower())

    def test_attribution_and_cost(self):
        self.assertIn(ACTOR_URL, self.text)
        self.assertIn("0.002", self.text)
        self.assertIn("0.00005", self.text)
        self.assertIn("maxTotalChargeUsd", self.text)
        self.assertIn("maxResults", self.text)
        self.assertIn("1000", self.text)

    def test_documented_input_traps(self):
        refs = (SKILL_DIR / "references" / "actor-inputs.md").read_text(encoding="utf-8")
        api = (SKILL_DIR / "references" / "fueleconomy-api.md").read_text(encoding="utf-8")
        out = (SKILL_DIR / "references" / "output-fields.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for text in (self.body, refs, readme):
            self.assertIn("maxResults", text)
            self.assertIn("1000", text)
            self.assertIn("503", text)
        self.assertIn("Site Down for Maintenance", refs)
        self.assertIn("returned no matching rows", refs)
        self.assertIn("fuelType1", refs)
        self.assertIn("annual_fuel_cost", out)
        self.assertIn("47085", out)
        self.assertIn("2200", out)
        self.assertIn("2300", out)
        self.assertIn("scraped_at", out)
        self.assertIn("scraped_at", self.body)
        self.assertIn("menu/options", api)
        self.assertIn("ws/rest/vehicle/", api)
        self.assertIn("fuelType1", api)
        self.assertIn("503", api)
        self.assertIn("maintenance", api.lower())


class ScriptTests(unittest.TestCase):
    def args(self, **over):
        base = dict(
            year=2024, make="Toyota", model="Camry", max_results=10,
            fuel_type="", drive="", min_combined_mpg=None,
            max_annual_fuel_cost=None, min_green_score=None,
            max_charge_usd=None, timeout=300, token=None,
            dry_run=True, output=None,
        )
        base.update(over)
        return argparse.Namespace(**base)

    def test_payload_and_validation(self):
        self.assertEqual(q.build_payload(self.args()),
                         {"year": 2024, "make": "Toyota", "model": "Camry", "maxResults": 10})
        self.assertEqual(q.build_payload(self.args(make=" Honda ", model=" Civic ", year=2025, max_results=1)),
                         {"year": 2025, "make": "Honda", "model": "Civic", "maxResults": 1})
        self.assertEqual(q.build_payload(self.args(year=1984))["year"], 1984)
        self.assertEqual(q.build_payload(self.args(year=2030))["year"], 2030)
        self.assertEqual(q.build_payload(self.args(max_results=1000))["maxResults"], 1000)
        for bad_year in (1983, 2031, 0):
            with self.assertRaises(ValueError):
                q.build_payload(self.args(year=bad_year))
        for bad_results in (0, -1, 1001):
            with self.assertRaises(ValueError):
                q.build_payload(self.args(max_results=bad_results))
        for bad_make in ("", "   "):
            with self.assertRaises(ValueError):
                q.build_payload(self.args(make=bad_make))
        for bad_model in ("", "   "):
            with self.assertRaises(ValueError):
                q.build_payload(self.args(model=bad_model))

    def test_cost_cap(self):
        self.assertEqual(q.cost_cap({"maxResults": 10}, None), 0.02005)
        self.assertEqual(q.cost_cap({"maxResults": 1}, None), 0.00205)
        self.assertEqual(q.cost_cap({"maxResults": 3}, None), 0.00605)
        self.assertEqual(q.cost_cap({"maxResults": 1000}, None), 2.00005)
        self.assertEqual(q.cost_cap({"maxResults": 10}, 0.05), 0.05)
        with self.assertRaises(ValueError):
            q.cost_cap({"maxResults": 10}, 0)
        with self.assertRaises(ValueError):
            q.cost_cap({"maxResults": 10}, -1)

    def test_dry_run_cli(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--year", "2024", "--make", "Toyota",
             "--model", "Camry", "--max-results", "5", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["body"], {"year": 2024, "make": "Toyota", "model": "Camry", "maxResults": 5})
        self.assertEqual(out["max_total_charge_usd"], 0.01005)
        self.assertEqual(out["estimated_cost_usd"], 0.01005)
        self.assertNotIn("APIFY_TOKEN=", proc.stdout)
        self.assertNotIn("Bearer ey", proc.stdout)
        self.assertIn("HTTP 503", out["note"])

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--year", "2025", "--make", "Honda",
             "--model", "Civic", "--max-results", "3", "--fuel-type", "gasoline",
             "--drive", "front", "--min-combined-mpg", "30",
             "--max-annual-fuel-cost", "2000", "--min-green-score", "5", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"], {"year": 2025, "make": "Honda", "model": "Civic", "maxResults": 3})
        self.assertEqual(out["max_total_charge_usd"], 0.00605)
        self.assertEqual(out["local_filters"]["fuel_type"], "gasoline")
        self.assertEqual(out["local_filters"]["drive"], "front")
        self.assertEqual(out["local_filters"]["min_combined_mpg"], 30.0)
        self.assertEqual(out["local_filters"]["max_annual_fuel_cost"], 2000.0)
        self.assertEqual(out["local_filters"]["min_green_score"], 5.0)

    def test_invalid_cli_values(self):
        cases = [
            (["--max-results", "1001"], "between 1 and 1000"),
            (["--max-results", "0"], "between 1 and 1000"),
            (["--year", "1983"], "between 1984 and 2030"),
            (["--year", "2031"], "between 1984 and 2030"),
            (["--make", "  "], "non-empty"),
            (["--model", ""], "non-empty"),
        ]
        for extra, message in cases:
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), *extra, "--dry-run"],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 2, extra)
            self.assertIn(message, proc.stderr)

    def test_missing_token_exits_2(self):
        env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--max-results", "1"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("APIFY_TOKEN", proc.stderr)

    def test_local_filters(self):
        rows = [
            {"vehicle_id": "47085", "fuel_type": "Regular Gasoline",
             "drive": "Front-Wheel Drive", "combined_mpg": 26,
             "annual_fuel_cost": 2200, "greenhouse_gas_score": 5},
            {"vehicle_id": "50001", "fuel_type": "Electricity",
             "drive": "All-Wheel Drive", "combined_mpg": 120,
             "annual_fuel_cost": 600, "greenhouse_gas_score": 10},
            {"vehicle_id": "50002", "fuel_type": "Premium Gasoline",
             "drive": "All-Wheel Drive", "combined_mpg": 18,
             "annual_fuel_cost": 3200, "greenhouse_gas_score": 3},
            {"vehicle_id": "50003", "fuel_type": None,
             "drive": None, "combined_mpg": None,
             "annual_fuel_cost": None, "greenhouse_gas_score": None},
        ]
        self.assertEqual([r["vehicle_id"] for r in q.local_filters(rows, fuel_type="gasoline")],
                         ["47085", "50002"])
        self.assertEqual([r["vehicle_id"] for r in q.local_filters(rows, fuel_type="ELECTRICITY")],
                         ["50001"])
        self.assertEqual([r["vehicle_id"] for r in q.local_filters(rows, drive="all-wheel")],
                         ["50001", "50002"])
        self.assertEqual([r["vehicle_id"] for r in q.local_filters(rows, min_combined_mpg=20)],
                         ["47085", "50001"])
        self.assertEqual([r["vehicle_id"] for r in q.local_filters(rows, max_annual_fuel_cost=2200)],
                         ["47085", "50001"])
        self.assertEqual([r["vehicle_id"] for r in q.local_filters(rows, min_green_score=5)],
                         ["47085", "50001"])
        self.assertEqual([r["vehicle_id"] for r in q.local_filters(
            rows, fuel_type="gasoline", drive="front", min_combined_mpg=25,
            max_annual_fuel_cost=2500, min_green_score=5)], ["47085"])
        self.assertEqual(q.local_filters(rows, min_green_score=11), [])
        self.assertEqual(len(q.local_filters(rows)), 4)


class BundleTests(unittest.TestCase):
    def test_snapshot_contract(self):
        snap = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snap["actor"], "benthepythondev/fuel-economy-vehicle-scraper")
        self.assertEqual(snap["store_url"], ACTOR_URL)
        self.assertEqual(snap["actor_id"], "foAZYkRrfjxohC0I7")
        self.assertEqual(snap["name"], "fuel-economy-vehicle-scraper")
        self.assertEqual(snap["title"], "Fuel Economy Vehicle Scraper - MPG and Emissions")
        prices = {e["event"]: e["price_usd"] for e in snap["pricing_events"]}
        self.assertEqual(prices.get("apify-default-dataset-item"), 0.002)
        self.assertEqual(prices.get("apify-actor-start"), 0.00005)

    def test_sample_output(self):
        rows = json.loads(
            (SKILL_DIR / "examples" / "real-sample-output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(rows), 1)
        row = rows[0]
        required = {
            "vehicle_id", "year", "make", "model", "configuration",
            "vehicle_class", "drive", "transmission", "fuel_type", "city_mpg",
            "highway_mpg", "combined_mpg", "annual_fuel_cost",
            "co2_grams_per_mile", "greenhouse_gas_score", "fuel_economy_score",
            "vehicle_url", "source",
        }
        self.assertEqual(set(row), required)
        self.assertEqual(row["vehicle_id"], "47085")
        self.assertEqual(row["year"], 2024)
        self.assertEqual(row["make"], "Toyota")
        self.assertEqual(row["model"], "Camry")
        self.assertEqual(row["configuration"], "Auto (S8), 6 cyl, 3.5 L")
        self.assertEqual(row["vehicle_class"], "Midsize Cars")
        self.assertEqual(row["drive"], "Front-Wheel Drive")
        self.assertEqual(row["transmission"], "Automatic (S8)")
        self.assertEqual(row["fuel_type"], "Regular Gasoline")
        self.assertEqual(row["city_mpg"], 22)
        self.assertEqual(row["highway_mpg"], 33)
        self.assertEqual(row["combined_mpg"], 26)
        self.assertEqual(row["annual_fuel_cost"], 2200)
        self.assertEqual(row["co2_grams_per_mile"], 338)
        self.assertEqual(row["greenhouse_gas_score"], 5)
        self.assertEqual(row["fuel_economy_score"], 5)
        self.assertEqual(row["vehicle_url"],
                         "https://www.fueleconomy.gov/feg/Find.do?action=sbs&id=47085")
        self.assertEqual(row["source"], "fuel_economy_gov")
        self.assertIsInstance(row["vehicle_id"], str)
        self.assertNotIn("scraped_at", row)

    def test_input_example(self):
        inp = json.loads(
            (SKILL_DIR / "examples" / "input-camry.json").read_text(encoding="utf-8")
        )
        self.assertEqual(inp, {"year": 2024, "make": "Toyota", "model": "Camry", "maxResults": 3})

    def test_docs_install_and_links(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        skill = SKILL_MD.read_text(encoding="utf-8")
        for text in (readme, llms, skill):
            self.assertIn("npx skills add benthepythondev00/fuel-economy-vehicle-scraper-skill", text)
            self.assertIn(ACTOR_URL, text)
            self.assertIn("https://mcp.apify.com/?tools=benthepythondev/fuel-economy-vehicle-scraper", text)

    def test_no_prohibited_links_in_bundle(self):
        bad = ("github.io", "stripe.com", "gumroad.com", "rapidapi.com", "paypal.com",
               "api.market", "whop.com")
        for path in ROOT.rglob("*"):
            if not path.is_file() or "tests" in path.parts or path.suffix == ".pyc":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            for needle in bad:
                self.assertNotIn(needle, text, f"{needle} in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
