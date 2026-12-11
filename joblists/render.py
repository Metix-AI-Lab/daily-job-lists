import csv
import html
import re

from . import brand, curation
from .catalog import FIELDS, STAGES
from .repositories import project_url

def md(text):
    text = html.escape(" ".join(str(text).split()), quote=False)
    return re.sub(r"([\\|\[\]*_\x60~])", r"\\\1", text)


def link(label, url):
    return f"[{md(label)}](<{url}>)"


def write(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    title, *content = lines
    body = "\n".join([title, "", brand.WORDMARK, *content]).rstrip()
    path.write_text(f"{body}\n\n{brand.CREDIT}\n", encoding="utf-8")


def safe_cell(value):
    value = str(value)
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def csv_table(path, picks, visa=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = {"Company": "company", "Job title": "title", "Career field": "field",
              "Location": "us_location" if visa else "location", "Work model": "mode", "Date posted (UTC)": "posted",
              "Apply": "url", "Employer board": "company_url", "Last checked (UTC)": "verified", "Why selected": "highlight"}
    if visa:
        fields.update({"Level": "level", "Sponsorship evidence": "evidence", "Evidence URL": "evidence_url"})
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow([*fields, "Publisher URL"])
        for row in picks:
            values = [safe_cell(FIELDS[row[k]] if k == "field" else row[k]) for k in fields.values()]
            writer.writerow([*values, brand.WEBSITE])


def job_table(picks, visa=False):
    if not picks:
        return ["No qualifying picks for these dates. Check back after the next daily refresh."]
    columns = ["Date posted (UTC)", "Company", "Job title / Apply", "Location", "Why selected"]
    if visa:
        columns += ["Level", "Sponsorship evidence"]
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for row in picks:
        cells = [row["posted"], link(row["company"], row["company_url"]), link(row["title"], row["url"]),
                 md(row["us_location"] if visa else row["location"]), md(row["highlight"])]
        if visa:
            cells.extend([md(row["level"]), link(row["evidence"], row["evidence_url"])])
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def shortlist(root, title, picks, today, limit, navigation, scope, extra=(), visa=False):
    csv_table(root / "jobs.csv", picks, visa)
    count = "1 pick" if len(picks) == 1 else f"{len(picks)} picks"
    write(root / "README.md", [
        f"# {title}", "", navigation, "",
        f"**{count}** · Employer publication dates **{curation.since(today)} to {today} UTC** · Refreshed daily · Up to {limit}, one per employer.", "",
        scope, "", *job_table(picks, visa), "", "[Download these picks as CSV](jobs.csv)", *extra])


def directory(rows, header):
    return ["", "<details>", "<summary>Browse all 17 career fields</summary>", "",
            "| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * len(header)) + " |",
            *rows, "", "</details>"]


def write_pages(root, rows, sources, current, failures, today):
    fields = {}
    for stage in STAGES:
        for field, label in FIELDS.items():
            group = (r for r in rows if r["stage"] == stage and r["field"] == field)
            picks = curation.select(group, today, curation.FIELD_LIMIT)
            fields[stage, field] = picks
            title = f"{label} internships" if stage == "internships" else f"{label} new grad jobs"
            shortlist(root / stage / field, title, picks, today, curation.FIELD_LIMIT,
                      "[All job lists](../../README.md) · [Browse this career stage](../README.md) · [Selection rules](../../METHODOLOGY.md)",
                      "US and Canada. Open the job title to apply directly with the employer.",
                      ["", "[Report a correction](https://github.com/Metix-AI-Lab/daily-job-lists/issues/new)"])
        field_picks = [r for field in FIELDS for r in fields[stage, field]]
        stage_picks = curation.select(field_picks, today, curation.INDEX_LIMIT)
        stage_rows = [f"| [{label}]({project_url(stage + '/' + field)}) | {len(fields[stage, field])} |"
                      for field, label in FIELDS.items()]
        shortlist(root / stage, "Internship picks" if stage == "internships" else "New grad picks",
                  stage_picks, today, curation.INDEX_LIMIT, "[All job lists](../README.md) · [Selection rules](../METHODOLOGY.md)",
                  "US and Canada. The table starts with the newest employer publication date.",
                  directory(stage_rows, ["Career field", "Picks in field"]))

    visa_picks = curation.select((r for r in rows if r["evidence"] and r["us_location"]), today, curation.FIELD_LIMIT, visa=True)
    shortlist(root / "h1b", "US H-1B job picks in tech", visa_picks, today, curation.FIELD_LIMIT,
              "[All job lists](../README.md) · [H-1B evidence rules](../METHODOLOGY.md#h-1b-evidence)",
              "The evidence link opens the employer’s statement or a matching historical LCA. When only a filing is available, ask the employer about this opening.", visa=True)

    field_picks = [r for picks in fields.values() for r in picks]
    main = curation.select(field_picks, today, curation.INDEX_LIMIT)
    main_rows = [f"| {label} | [{len(fields['internships', field])}]({project_url('internships/' + field)}) | "
                 f"[{len(fields['new-grad', field])}]({project_url('new-grad/' + field)}) |" for field, label in FIELDS.items()]
    good, total = len(sources) - len(failures), len(sources)
    shortlist(root, "Latest job picks by Metix AI", main, today, curation.INDEX_LIMIT,
              f"[Internships]({project_url('internships')}) · [New grad](new-grad/README.md) · [US H-1B jobs]({project_url('h1b')})",
              "Internships and new grad roles in the US and Canada. Each row highlights a detail from the employer’s posting.",
              [*directory(main_rows, ["Career field", "Internship picks", "New grad picks"]), "",
               f"[Selection rules](METHODOLOGY.md) · [Employer feeds ({good}/{total} refreshed)](coverage.md)"])

    lines = ["# Source coverage", "", "[Job picks](README.md) · [Selection rules](METHODOLOGY.md)", "",
             f"**{today} UTC** · {good}/{total} feeds refreshed. The 34 field lists published {len(field_picks)} distinct picks.", "",
             "Only postings verified in today's feed can appear. Coverage includes the total number of openings reported by each employer.", "",
             "| Employer | ATS | Feed status | Last checked (UTC) | Listings in feed |", "| --- | --- | --- | --- | ---: |"]
    for source in sorted(sources, key=lambda s: s.employer.casefold()):
        record = current.get(source.key, {})
        status = "Refreshed" if source.key not in failures else "Delayed" if record else "Unavailable"
        lines.append(f"| {link(source.employer, source.careers)} | {source.provider} | {status} | {record.get('checked', 'Unknown')} | {record.get('listed', 'Unknown')} |")
    write(root / "coverage.md", lines)
