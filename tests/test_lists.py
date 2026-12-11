import csv
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from joblists import brand, catalog, curation, feeds, refresh, render


TODAY = date(2026, 12, 11)
SRC = feeds.Source("ashby", "example", "Example")


def posting(id="a", title="Software Engineer Intern", day="2026-12-11", **changes):
    values = dict(id=id, title=title, posted=day, url="https://example.com/jobs/" + id,
                  locations=[("Boston", "US")], description="We can sponsor H-1B visas.", mode="Remote")
    return feeds.Posting(**{**values, **changes})


class Classification(unittest.TestCase):
    def test_stages(self):
        for title, expected in {"Summer 2027 Software Engineer Intern": "internships", "Graduate Intern": "internships",
                                "Co-op, Finance": "internships", "Summer Analyst": "internships",
                                "New Grad Software Engineer": "new-grad", "Mechanical Engineer I": "new-grad",
                                "Sr. Software Engineer": None, "Junior High School Principal": None,
                                "Director of Early Careers": None, "Director, Graduate Programs": None,
                                "Coordinator, Internship Program Experience": None, "Internal Auditor": None}.items():
            with self.subTest(title=title):
                self.assertEqual(catalog.stage_of(title), expected)

    def test_title_before_department(self):
        self.assertEqual(catalog.classify("Product Marketing Intern", "Product"), "marketing")
        self.assertEqual(catalog.classify("Data Analyst Intern", "Engineering"), "data-analysis")
        self.assertEqual(catalog.classify("Software Engineering Intern", "Engineering"), "software-engineering")
        self.assertEqual(catalog.classify("Intern", "Legal"), "legal")
        self.assertEqual(catalog.classify("Electrical Engineer Intern", "Design"), "engineering")
        self.assertIsNone(catalog.classify("Summer Intern", "Unassigned"))
        self.assertEqual(len(catalog.FIELDS), 17)

    def test_software_engineering_boundaries(self):
        cases = [
            ("Clinical Site Payment Analyst", "Information Technology", "accounting-finance"),
            ("Upstream Process Development Engineer (Entry Level)", "Engineering", "engineering"),
            ("Software Development Engineer I", "Engineering", "software-engineering"),
            ("Infrastructure Engineer I", "Stennis Build and Design", "engineering"),
            ("Infrastructure Engineer I", "Cloud Platform", "software-engineering"),
            ("Cloud Infrastructure Engineer I", "Engineering", "software-engineering"),
        ]
        for title, department, expected in cases:
            with self.subTest(title=title, department=department):
                self.assertEqual(catalog.classify(title, department), expected)

    def test_geography(self):
        self.assertEqual(catalog.country_of("Vancouver, BC"), "CA")
        self.assertEqual(catalog.country_of("London, Ontario, Canada"), "CA")
        self.assertEqual(catalog.country_of("Burlington, MA"), "US")
        self.assertIsNone(catalog.country_of("Remote"))
        self.assertIsNone(catalog.country_of("London, UK"))
        self.assertIsNone(catalog.country_of("London, CA", "UK"))
        self.assertIsNone(catalog.country_of("CA", "GB"))
        self.assertEqual(catalog.work_model("", "Chicago"), "Not stated")
        self.assertEqual(catalog.locations_for("Chicago, Toronto, US-Remote"), [
            ("Chicago", "US"), ("Toronto", "CA"), ("US-Remote", "US")])
        self.assertEqual(catalog.locations_for("Toronto, ON • Boston, MA"), [("Toronto, ON","CA"),("Boston, MA","US")])
        self.assertEqual(catalog.locations_for("London, UK or Boston, MA"), [("Boston, MA","US")])
        self.assertIsNone(catalog.stage_of("Area Sales Manager - Colorado", level="Entry Level"))
        self.assertEqual(catalog.stage_of("Product Manager, New Grad", level="Entry Level"), "new-grad")

    def test_h1b_evidence(self):
        cases = {("ashby/example", "software-engineering"): [
            {"filing_title": "Software Engineer", "decision_date": "2025-05-01",
             "case_number": "test-case", "evidence_url": "https://example.com/evidence"}]}
        def result(text, records=cases, today=TODAY, title="Software Engineer"):
            return catalog.sponsor_evidence(text, "https://example.com/role", SRC.key,
                                           "software-engineering", title, today, records)
        self.assertEqual(result("H-1B sponsorship is available.")[0], "Posting mentions H-1B support")
        self.assertIsNone(result("We cannot offer H-1B sponsorship."))
        self.assertIsNone(result("H-1B sponsorship is not available for this position."))
        self.assertIsNone(result("Do you need H-1B sponsorship?", {}))
        self.assertIsNone(result("US citizenship required."))
        self.assertIsNone(result(""))
        self.assertIsNone(result("Build systems.", today=date(2028, 1, 1)))
        self.assertIsNone(result("Build systems.", title="Engineering Director"))
        self.assertIn("test-case", result("Build systems.")[0])


class Sources(unittest.TestCase):
    def test_dates_and_links(self):
        self.assertEqual(feeds.utc_day("2026-12-11T00:30:00+02:00"), "2026-12-10")
        self.assertEqual(feeds.utc_day("bad"), "")
        raw = {"id": 2, "title": "Analyst", "updated_at": "2026-12-11T10:00:00Z",
               "absolute_url": "https://example.com/jobs?gh_jid=12&utm_source=test"}
        row = feeds.greenhouse(raw)
        self.assertEqual(row.posted, "")
        self.assertEqual(row.url, "https://example.com/jobs?gh_jid=12")
        asana = feeds.greenhouse({**raw, "id": 8443370, "absolute_url": "https://www.asana.com/jobs/apply/8443370"}, "asana")
        self.assertEqual(asana.url, "https://job-boards.greenhouse.io/embed/job_app?for=asana&token=8443370")
        self.assertEqual(feeds.public_url("javascript:alert(1)"), "")
        self.assertIsNone(feeds.ashby({"isListed": False}))
        with self.assertRaises(ValueError):
            feeds.array({"error": "service unavailable"}, "jobs")

    def test_employer_pay(self):
        self.assertEqual(feeds.pay_label(18.5, 21, "CAD", "HOURLY"), "CAD 18.5 to 21/hour")
        self.assertEqual(feeds.pay_label(None, 0, "USD", "year"), "")
        self.assertEqual(feeds.pay_label(40, 20, "USD", "year"), "")
        self.assertEqual(feeds.pay_label(80000, 80000, "USD", ""), "Pay disclosed")
        self.assertEqual(feeds.smart_pay({"salary": {"min": 75000, "max": 75000, "currency": "USD"}, "period": "YEARLY"}), "USD 75,000/year")
        gh = feeds.Source("greenhouse", "acme", "Acme")
        pay = feeds.detail_pay(gh, posting(), lambda _: {"pay_input_ranges": [
            {"min_cents": 2000, "max_cents": 2500, "currency_type": "USD", "title": "Hourly rate"}]})
        self.assertEqual(pay, "USD 20 to 25/hour")
        components = [{"compensationType": "Bonus", "minValue": 10000, "maxValue": 10000, "interval": "1 YEAR", "currencyCode": "USD"}]
        self.assertEqual(feeds.ashby({"compensation": {"summaryComponents": components}}).pay, "")

    def test_smart_pages(self):
        def read(url):
            params = parse_qs(urlsplit(url).query)
            if params["country"] == ["ca"]:
                return {"totalFound": 0, "content": []}
            offset = int(params["offset"][0])
            return {"totalFound": 102, "content": [
                {"id": str(i), "name": "Electrical Intern", "company": {"identifier": "Example"},
                 "releasedDate": "2026-12-11", "location": {"country": "US", "city": "Boston"}}
                for i in range(offset, min(offset + 100, 102))]}
        jobs = feeds.postings(feeds.Source("smartrecruiters", "Example", "Example"), read)
        self.assertEqual(len(jobs), 102)
        self.assertEqual(jobs[-1].url, "https://jobs.smartrecruiters.com/Example/101")


class Publication(unittest.TestCase):
    def test_window_dedup_locations_and_navigation(self):
        items = [posting("new"), posting("edge", day="2026-12-09", company="Beta"), posting("old", day="2026-12-08"),
                 posting("future", day="2026-12-12"), posting("expired", deadline="2026-12-10"),
                 posting("foreign", locations=[("Paris", "FR")]), posting("ca", locations=[("Toronto", "CA")], company="Canada Inc"),
                 posting("both", locations=[("Toronto", "CA"), ("Seattle", "US")]),
                 posting("same-url", url="https://example.com/jobs/new"),
                 posting("grad", title="Product Manager, New Grad")]
        jobs = refresh.rows_for(SRC, items, TODAY, {})
        self.assertFalse(next(r for r in jobs if r["id"].endswith("/ca"))["evidence"])
        self.assertEqual(next(r for r in jobs if r["id"].endswith("/both"))["us_location"], "Seattle")
        current = {SRC.key: {"checked": str(TODAY), "listed": len(items), "jobs": jobs}}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "METHODOLOGY.md").touch()
            refresh.publish(root, [SRC], current, {}, TODAY)
            board = root / "internships/software-engineering/README.md"
            page = board.read_text()
            self.assertIn("**3 picks**", page)
            self.assertNotIn("2026-12-08", page)
            self.assertIn("2026-12-09", page)
            with (board.parent / "jobs.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 3)
            self.assertEqual([r["Date posted (UTC)"] for r in rows], ["2026-12-11", "2026-12-11", "2026-12-09"])
            self.assertEqual([r["Apply"] for r in rows], re.findall(r"\]\(<(https://example.com/jobs/[^>]+)>\)", page))
            self.assertEqual(len({r["Company"] for r in rows}), len(rows))
            self.assertEqual(len(list(root.glob("*/*/README.md"))), 34)
            for file in [*(root.rglob("README.md")), root / "coverage.md"]:
                page = file.read_text()
                self.assertEqual(page.count("[Metix AI](https://metix.ai/)"), 1, file)
                self.assertEqual(page.count(brand.WORDMARK), 1, file)
            self.assertTrue(all(r["Publisher URL"] == "https://metix.ai/" for r in rows))
            for file in root.rglob("README.md"):
                for target in re.findall(r"\]\(([^<)#]+)\)", file.read_text()):
                    if not target.startswith("https://"):
                        self.assertTrue((file.parent / target).is_file(), (file, target))

    def test_latest_picks_need_evidence_and_distinct_employers(self):
        items = [posting("recent", day="2026-12-11", company="Newest"),
                 posting("well-paid", day="2026-12-10", company="Paid", pay="USD 45/hour"),
                 posting("duplicate-employer", day="2026-12-09", company=" paid "),
                 posting("bare", company="Bare", mode=""),
                 posting("unpaid", title="Unpaid Software Engineering Intern", company="Unpaid", mode="Remote"),
                 posting("ats-only", title="Process Engineer", level="Entry Level", company="Generic"),
                 posting("coop", title="Software Engineer Co-op", company="Placement", mode=""),
                 posting("stale", company="Stale"),
                 posting("closed", company="Closed", deadline="2026-12-10")]
        candidates = [{**r, "verified": "2026-12-10" if r["company"] == "Stale" else str(TODAY)}
                      for r in refresh.rows_for(SRC, items, TODAY, {})]
        chosen = curation.select(candidates, TODAY, 3)
        self.assertEqual([r["company"] for r in chosen], ["Newest", "Placement", "Paid"])
        self.assertIn("USD 45/hour", chosen[-1]["highlight"])
        self.assertEqual(curation.select(candidates, date(2026, 12, 14), 3), [])
        historical = {**candidates[0], "evidence": "Historical LCA", "mode": "", "pay": "", "stage": ""}
        self.assertEqual(curation.select([historical], TODAY, 3, visa=True), [])
        self.assertEqual(len(curation.select([{**historical, "evidence": "Posting mentions H-1B support"}], TODAY, 3, visa=True)), 1)

    def test_index_csv_is_the_same_eight_visible_picks(self):
        items = [posting(str(i), title=title, company=f"Employer {i:02}") for i, title in enumerate([
            "Software Engineer Intern", "Marketing Intern", "Data Analyst Intern", "Law Clerk Intern",
            "Sales Intern", "Human Resources Intern", "Design Intern", "Finance Intern", "Teaching Intern", "Consulting Intern"])]
        record = {"checked": str(TODAY), "listed": len(items), "jobs": refresh.rows_for(SRC, items, TODAY, {})}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            refresh.publish(root, [SRC], {SRC.key: record}, {}, TODAY)
            for folder in (root, root / "internships"):
                with (folder / "jobs.csv").open() as f:
                    urls = [r["Apply"] for r in csv.DictReader(f)]
                self.assertEqual(len(urls), 8)
                self.assertEqual(urls, re.findall(r"\]\(<(https://example.com/jobs/[^>]+)>\)", (folder / "README.md").read_text()))

    def test_failed_source_and_closures(self):
        record = {"checked": str(TODAY), "listed": 1, "jobs": []}
        results = [(str(i), record, "") for i in range(9)] + [("fail", None, "timeout")]
        previous = {"fail": {**record, "checked": "2026-12-10"}, "0": {**record, "jobs": ["old"]}}
        current, failures = refresh.merge_results(results, previous, TODAY)
        self.assertIn("fail", failures)
        self.assertEqual(current["fail"]["checked"], "2026-12-10")
        self.assertEqual(current["0"]["jobs"], [])
        current, _ = refresh.merge_results(results, previous, date(2026, 12, 12))
        self.assertNotIn("fail", current)
        with self.assertRaises(RuntimeError):
            refresh.merge_results([("a", None, "timeout")], previous, TODAY)
        with self.assertRaises(RuntimeError):
            refresh.merge_results([("a", {**record, "listed": 0}, "")], previous, TODAY)

    def test_table_escaping(self):
        self.assertEqual(render.md("A | B [x]"), r"A \| B \[x\]")
        self.assertEqual(render.safe_cell("=1+1"), "'=1+1")


if __name__ == "__main__":
    unittest.main()
