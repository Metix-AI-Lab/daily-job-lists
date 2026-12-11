import csv
import io
import tempfile
import unittest
from pathlib import Path

from joblists import catalog, repositories as repos


class PublicRepositories(unittest.TestCase):
    def test_projects_cover_the_directory(self):
        self.assertEqual(set(repos.ROLE_NAMES), set(catalog.FIELDS))
        self.assertEqual(len(set(repos.PROJECTS.values())), 36)
        self.assertEqual(repos.PROJECTS["internships/engineering"], "2026-Engineer-Internship")
        self.assertEqual(repos.PROJECTS["new-grad/engineering"], "2026-Engineering-New-Grad")
        with self.assertRaises(ValueError):
            repos.publish(Path("."), Path("."), "other/2026-Internship")

    def test_links_from_independent_repositories(self):
        text = "[Index](../README.md) [All](../../README.md) [CSV](jobs.csv) [Apply](<https://example.com/job>)"
        page = repos.portable_markdown(text, "internships/software-engineering")
        self.assertIn("[Index](" + repos.project_url("internships") + ")", page)
        self.assertIn("[All](" + repos.HUB + ")", page)
        self.assertIn("[CSV](jobs.csv) [Apply](<https://example.com/job>)", page)
        visa = repos.portable_markdown("[Rules](../METHODOLOGY.md#h-1b-evidence)", "h1b")
        self.assertIn("/blob/main/METHODOLOGY.md#h-1b-evidence", visa)
        index = repos.portable_markdown("[Software](software-engineering/README.md)", "internships")
        self.assertIn(repos.project_url("internships/software-engineering"), index)

    def test_internship_index_csv_contains_all_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for i, field in enumerate(catalog.FIELDS):
                folder = root / "internships" / field
                folder.mkdir(parents=True)
                with (folder / "jobs.csv").open("w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(["Company", "Job title", "Location", "Date posted (UTC)", "Apply"])
                    writer.writerow(["Company", field, "New York, NY", f"2026-12-{i+1:02}", f"https://example.com/{field}"])
            (root / "internships/README.md").write_text("# Internships\n\n## Latest openings\n")
            repos.publish(root, root / "out", "Metix-AI-Lab/2026-Internship")
            data = list(csv.DictReader(io.StringIO((root / "out/jobs.csv").read_text())))
            self.assertEqual(len(data), 17)
            self.assertEqual(data[0]["Date posted (UTC)"], "2026-12-17")
            self.assertIn("(jobs.csv)", (root / "out/README.md").read_text())
