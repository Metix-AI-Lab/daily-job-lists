import csv
import html
import re
from datetime import timedelta

from .catalog import FIELDS, H1B_FIELDS, STAGES
from .repositories import project_url


def md(text):
    text = html.escape(" ".join(str(text).split()), quote=False)
    return re.sub(r"([\\|\[\]*_\x60~])", r"\\\1", text)


def link(label, url):
    return f"[{md(label)}](<{url}>)"


def write(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def ordered(rows):
    return sorted(rows, key=lambda j: (-int(j["posted"].replace("-", "")),
                  j["company"].casefold(), j["title"].casefold(), j["location"].casefold(), j["url"]))


def safe_cell(value):
    value = str(value)
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def csv_table(path, rows, visa=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = {"Company": "company", "Job title": "title", "Career field": "field",
              "Location": "us_location" if visa else "location", "Work model": "mode", "Date posted (UTC)": "posted",
              "Apply": "url", "Employer board": "company_url", "Last checked (UTC)": "verified"}
    if visa:
        fields.update({"Level": "level", "Sponsorship evidence": "evidence", "Evidence URL": "evidence_url"})
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(fields)
        for row in rows:
            writer.writerow(safe_cell(FIELDS[row[k]] if k == "field" else row[k]) for k in fields.values())


def job_table(rows, visa=False, limit=100):
    if not rows:
        return ["No matching openings in this window."]
    if visa:
        header = ["Company", "Job title", "Level", "US location", "H-1B evidence", "Apply", "Date posted"]
    else:
        header = ["Company", "Job title", "Location", "Work model", "Date posted"]
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * len(header)) + " |"]
    last = None
    for row in rows[:limit]:
        key = row["company"], row["company_url"], row["posted"]
        company = link(row["company"] if key != last else "↳", row["company_url"])
        if visa:
            cells = [company, md(row["title"]), md(row["level"]), md(row["us_location"]),
                     link(row["evidence"], row["evidence_url"]), link("Apply", row["url"]), row["posted"]]
        else:
            cells = [company, link(row["title"], row["url"]), md(row["location"]), md(row["mode"]), row["posted"]]
        lines.append("| " + " | ".join(cells) + " |")
        last = key
    return lines


def counts_line(today, counts, good, total):
    return (f"**{today.isoformat()} UTC** · {counts} · "
            f"{good}/{total} employer feeds refreshed.")


def job_count(n):
    return f"{n} job" if n == 1 else f"{n} jobs"


def write_pages(root, rows, sources, current, failures, today):
    start = (today - timedelta(days=6)).isoformat()
    visa_start = (today - timedelta(days=29)).isoformat()
    rows = ordered(rows)
    recent = [r for r in rows if r["stage"] and r["posted"] >= start]
    h1b = [r for r in rows if r["evidence"] and r["posted"] >= visa_start]
    good, total = len(sources) - len(failures), len(sources)
    counts = {s: {} for s in STAGES}
    for stage in STAGES:
        stage_label = "internship" if stage == "internships" else "new grad"
        index_title = "Internships" if stage == "internships" else "New grad jobs"
        for family, label in FIELDS.items():
            all_jobs = [r for r in rows if r["stage"] == stage and r["field"] == family]
            window = [r for r in all_jobs if r["posted"] >= start]
            counts[stage][family] = len(window)
            dest = root / stage / family
            csv_table(dest / "jobs.csv", all_jobs)
            headline = f"{label} internships" if stage == "internships" else f"{label} new grad jobs"
            note = ("Employers identify these roles as internships, co-ops or student placements."
                    if stage == "internships" else
                    "Includes graduate programs and roles labeled entry level, junior or level I. Check the experience requirements on the posting.")
            write(dest / "README.md", [
                f"# {headline}", "", f"[All job lists](../../README.md) · [All {stage_label} fields](../README.md)", "",
                counts_line(today, f"**{len(window)}** postings in the last 7 days", good, total), "",
                f"United States and Canada. {note}", "",
                f"[Open the complete CSV ({len(all_jobs)} listed postings)](jobs.csv) · [Source coverage](../../coverage.md)", "",
                f"## Jobs posted {start} to {today}", "",
                *([f"Showing the newest 100 of {len(window)} recent matches. The CSV includes every match.", ""] if len(window) > 100 else []),
                *job_table(window), "", "[Metix AI](https://metix.ai/) · [Report a correction](https://github.com/Metix-AI-Lab/daily-job-lists/issues/new)"])
        all_stage = [r for r in recent if r["stage"] == stage]
        write(root / stage / "README.md", [
            f"# {index_title}", "", "[All job lists](../README.md) · [US H-1B jobs](../h1b/README.md)", "",
            counts_line(today, f"**{len(all_stage)}** postings in the last 7 days", good, total), "",
            "| Career field | Jobs this week |", "| --- | ---: |",
            *[f"| [{name}]({project_url(stage + '/' + slug)}) | {counts[stage][slug]} |" for slug, name in FIELDS.items()],
            "", "## Latest openings", "", *job_table(all_stage, limit=10)])

    csv_table(root / "h1b" / "jobs.csv", h1b, visa=True)
    confirmed = sum(r["evidence"].startswith("Posting") for r in h1b)
    visa_lines = ["# US H-1B jobs in tech", "", "[All job lists](../README.md) · [Full H-1B table](jobs.csv) · [Evidence rules](../METHODOLOGY.md#h-1b-evidence)", "",
                  counts_line(today, f"**{len(h1b)}** US openings posted in the last 30 days", good, total), "",
                  f"**{confirmed} posting-specific** · The employer mentions H-1B sponsorship or transfers in the posting.",
                  f"**{len(h1b)-confirmed} historical** · A certified H-1B labor condition application links this employer to a matching occupation in the past 24 months. Confirm this opening’s policy with the employer.", "",
                  " | ".join(f"[{FIELDS[k]}](#{anchor(FIELDS[k])})" for k in H1B_FIELDS), ""]
    for k in H1B_FIELDS:
        group = [r for r in h1b if r["field"] == k]
        visa_lines.extend([f"## {FIELDS[k]}", "", f"{len(group)} matches. " + ("Newest 100 shown." if len(group)>100 else ""), "",
                           *job_table(group, visa=True), ""])
    write(root / "h1b" / "README.md", visa_lines)
    all_recent = {r["url"] for r in recent}
    total_intern = sum(counts["internships"].values())
    total_grad = sum(counts["new-grad"].values())
    write(root / "README.md", [
        "# Daily job lists by Metix AI", "",
        "Find internships and entry-level roles in the United States and Canada. Select a career field, then open a job title to apply on the employer’s site.", "",
        f"**Updated {today} UTC** · **{total_intern} internships** and **{total_grad} new grad openings** posted in the last 7 days.", "",
        f"[Internships]({project_url('internships')}) · [New grad](new-grad/README.md) · [US H-1B jobs ({len(h1b)}, past 30 days)]({project_url('h1b')})", "",
        "## Browse by career field", "", "| Career field | Internships · 7 days | New grad · 7 days |", "| --- | ---: | ---: |",
        *[f"| {name} | [{job_count(counts['internships'][slug])}]({project_url('internships/' + slug)}) | [{job_count(counts['new-grad'][slug])}]({project_url('new-grad/' + slug)}) |" for slug, name in FIELDS.items()],
        "", f"The complete tables contain **{sum(bool(r['stage']) for r in rows):,}** internship and entry-level postings, including older jobs still listed by the employer. Each field opens its own GitHub repository with a full CSV. Star or watch the fields you follow.", "",
        "## Latest openings", "", *job_table(recent, limit=10), "",
        f"[Source coverage ({good}/{total} feeds refreshed)](coverage.md) · [How listings are selected](METHODOLOGY.md) · [Report a correction](https://github.com/Metix-AI-Lab/daily-job-lists/issues/new) · [Metix AI](https://metix.ai/)"])
    lines = ["# Source coverage", "", "[All job lists](README.md) · [Selection rules](METHODOLOGY.md)", "",
             f"On {today} UTC, {good} of {total} configured employer feeds refreshed. {len(all_recent)} unique early-career postings qualified for the seven-day boards.", "",
             "A delayed feed can retain its previous UTC day’s records. Each CSV includes the last successful check for each posting. An unavailable feed contributes no older records.", "",
             "| Employer | ATS | Feed status | Last checked (UTC) | Listings in feed |", "| --- | --- | --- | --- | ---: |"]
    for source in sorted(sources, key=lambda s:s.employer.casefold()):
        record = current.get(source.key, {})
        status = "Refreshed" if source.key not in failures else "Delayed" if record else "Unavailable"
        lines.append(f"| {link(source.employer, source.careers)} | {source.provider} | {status} | {record.get('checked','—')} | {record.get('listed','—')} |")
    write(root / "coverage.md", lines)


def anchor(text):
    return re.sub(r"[^\w -]", "", text.lower()).replace(" ", "-")
