"""Publish each job list as the README and CSV of its own public repository."""
import argparse
import posixpath
import re
from pathlib import Path
from urllib.parse import urlsplit

from . import brand

OWNER = "Metix-AI-Lab"
ORG = "https://github.com/" + OWNER
HUB = ORG + "/daily-job-lists"
ROOT = Path(__file__).resolve().parents[1]

# The Engineering internship and new grad projects use different names in the
# public directory. Keep these names stable so stars and watches carry forward.
ROLE_NAMES = {
    "software-engineering": "Software-Engineer", "data-analysis": "Data-Analysis",
    "business-analysis": "Business-Analyst", "management": "Management",
    "engineering": "Engineering", "design": "Design",
    "product-management": "Product-Management", "sales": "Sales",
    "accounting-finance": "Account", "arts-entertainment": "Art",
    "legal": "Legal", "human-resources": "HR", "public-sector": "Public-Sector",
    "education": "Education", "support": "Support", "marketing": "Marketing",
    "consulting": "Consultant",
}
PROJECTS = {"internships": "2026-Internship", "h1b": "Daily-H1B-Jobs-In-Tech"}
for field, component in ROLE_NAMES.items():
    intern = "Engineer" if field == "engineering" else component
    PROJECTS["internships/" + field] = f"2026-{intern}-Internship"
    PROJECTS["new-grad/" + field] = f"2026-{component}-New-Grad"


def project_url(directory):
    return ORG + "/" + PROJECTS[directory]


def portable_markdown(text, directory):
    """Resolve navigation relative to the upstream page. Keep this repo's CSV local."""
    def replace(match):
        target = match[1]
        parsed = urlsplit(target)
        if parsed.scheme or target.startswith(("#", "/")) or not parsed.path or parsed.path == "jobs.csv":
            return match[0]
        path = posixpath.normpath(posixpath.join(directory, parsed.path))
        if path == "README.md":
            url = HUB
        elif path.endswith("/README.md") and posixpath.dirname(path) in PROJECTS:
            url = project_url(posixpath.dirname(path))
        else:
            url = HUB + "/blob/main/" + path
        if parsed.fragment:
            url += "#" + parsed.fragment
        return "](" + url + ")"

    # Employer links use Markdown's angle-bracket form; they are left intact.
    body = re.sub(r"\]\(([^<>\s)]+)\)", replace, text)
    return body.replace(HUB + "/issues/new", project_url(directory) + "/issues/new")


def publish(source, output, repository):
    directory = next((p for p, name in PROJECTS.items() if repository == f"{OWNER}/{name}"), None)
    if directory is None:
        raise ValueError(f"Unrecognized listing repository: {repository}")
    folder = source / directory
    page = portable_markdown((folder / "README.md").read_text(encoding="utf-8"), directory)
    data = (folder / "jobs.csv").read_text(encoding="utf-8")
    header = data.partition("\n")[0].split(",")
    if (not page.startswith("# ") or brand.WORDMARK not in page or brand.CREDIT not in page
            or header[:2] != ["Company", "Job title"] or not {"Why selected", "Publisher URL"}.issubset(header)):
        raise ValueError("Upstream job page or CSV is incomplete")
    output.mkdir(parents=True, exist_ok=True)
    (output / "README.md").write_text(page, encoding="utf-8")
    (output / "jobs.csv").write_text(data, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", help="GitHub owner/name of the public list")
    parser.add_argument("output", type=Path, help="Checked-out destination repository")
    args = parser.parse_args()
    publish(ROOT, args.output, args.repository)
