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

    def test_index_publishes_the_same_curated_csv(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "internships"
            folder.mkdir()
            data = "Company,Job title,Apply,Why selected,Publisher URL\nExample,Intern,https://example.org/a,Remote work,https://metix.ai/\n"
            (folder / "jobs.csv").write_text(data)
            (folder / "README.md").write_text("# Internship picks\n\n[Download these picks as CSV](jobs.csv)\n\nCurated by [Metix AI](https://metix.ai/).\n")
            repos.publish(root, root / "out", "Metix-AI-Lab/2026-Internship")
            self.assertEqual((root / "out/jobs.csv").read_text(), data)
            self.assertIn("(jobs.csv)", (root / "out/README.md").read_text())
            (folder / "jobs.csv").write_text("Company,Job title,Apply\nExample,Old,https://example.org/b\n")
            with self.assertRaises(ValueError):
                repos.publish(root, root / "out", "Metix-AI-Lab/2026-Internship")
            self.assertEqual((root / "out/jobs.csv").read_text(), data)
