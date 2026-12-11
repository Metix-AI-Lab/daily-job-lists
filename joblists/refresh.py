"""Run with python -m joblists.refresh from the repository root."""
import csv
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError

from . import catalog, curation, feeds, render

ROOT = Path(__file__).resolve().parents[1]


def rows_for(source, postings, today, cases, read_details=None):
    rows = {}
    check_date = today.isoformat()
    cutoff = curation.since(today)
    for job in postings:
        if not job.title or not job.url or not cutoff <= job.posted <= check_date:
            continue
        if ((job.deadline and job.deadline < check_date) or catalog.POOL.search(job.title)
                or curation.UNPAID.search(job.title)):
            continue
        places = []
        for label, stated_country in job.locations:
            places.extend(catalog.locations_for(label, stated_country))
        if not places:
            continue
        stage = catalog.stage_of(job.title, job.employment, job.level)
        family = catalog.classify(job.title, job.department, source.employer)
        if not family:
            continue
        us_places = list(dict.fromkeys(label for label, country in places if country == "US"))
        evidence = None
        if us_places and family in catalog.H1B_FIELDS:
            evidence = catalog.sponsor_evidence(job.description, job.url, source.key, family, job.title, today, cases)
        if not stage and not evidence:
            continue
        if stage == 'new-grad' and not catalog.GRAD.search(job.title) and not evidence:
            continue
        pay = job.pay
        if read_details and not pay and source.provider in {'greenhouse', 'smartrecruiters'}:
            try:
                pay = feeds.detail_pay(source, job, read_details)
            except HTTPError as exc:
                if exc.code in (404, 410):
                    continue
            except (OSError, ValueError):
                # The employer board still lists the job. An unavailable pay
                # detail supplies no pay signal; other stated benefits can qualify.
                pass
        location = " / ".join(dict.fromkeys(label for label, _ in places))
        rows[job.id] = {"id": source.key + "/" + job.id, "company": job.company or source.employer,
                        "company_url": source.careers, "title": job.title, "url": job.url,
                        "location": location, "us_location": " / ".join(us_places), "posted": job.posted,
                        "mode": catalog.work_model(job.mode, location), "pay": pay, "field": family, "stage": stage or "",
                        "level": catalog.level_of(job.title, stage, job.level), "deadline": job.deadline,
                        "evidence": evidence[0] if evidence else "", "evidence_url": evidence[1] if evidence else ""}
    return sorted(rows.values(), key=lambda r: r["id"])


def read_cases():
    mapping = defaultdict(list)
    with (ROOT / "sponsorship.csv").open() as src:
        for case in csv.DictReader(src):
            mapping[case["board"], case["occupation"]].append(case)
    return mapping


def collect(source, today, cases):
    try:
        items = feeds.postings(source)
        normalized = rows_for(source, items, today, cases, feeds.fetch_json)
        return source.key, {"checked": today.isoformat(), "listed": len(items), "jobs": normalized}, ""
    except Exception as exc:
        # A whole board is the retry unit, including every SmartRecruiters page.
        return source.key, None, f"{type(exc).__name__}: {exc}"


def merge_results(results, previous, today):
    current, failures = {}, {}
    for key, record, error in results:
        if record is None:
            failures[key] = error
            old = previous.get(key, {})
            if old.get("checked", "") >= (today - timedelta(days=1)).isoformat():
                current[key] = old
        else:
            current[key] = record
    successes = len(results) - len(failures)
    if (successes < len(results) * .85 or
            not any(record and record["listed"] for _, record, _ in results)):
        raise RuntimeError(f"Only {successes}/{len(results)} feeds succeeded or all returned empty. Previous publication retained.")
    return current, failures


def publish(root, sources, current, failures, today):
    (root / "data").mkdir(exist_ok=True)
    rows = {}
    for key, record in sorted(current.items()):
        for job in record["jobs"]:
            if job["deadline"] and job["deadline"] < today.isoformat():
                continue
            row = {**job, "source": key, "verified": record["checked"]}
            # Multiple feeds can link to the same employer application. Preserve
            # different requisitions with the same title, employer and location.
            existing = rows.get(job["url"])
            if existing is None or (row["verified"], bool(row["evidence"])) > (existing["verified"], bool(existing["evidence"])):
                rows[job["url"]] = row
    render.write_pages(root, list(rows.values()), sources, current, failures, today)
    # Store normalized public fields only, so a one-day per-board outage is recoverable.
    (root / "data" / "snapshot.json").write_text(json.dumps(current, ensure_ascii=False, separators=(",", ":"),
                                                          sort_keys=True) + "\n")


def main():
    today = datetime.now(timezone.utc).date()
    with (ROOT / "sources.csv").open() as f:
        sources = [feeds.Source(**row) for row in csv.DictReader(f)]
    cases = read_cases()
    snapshot = ROOT / "data" / "snapshot.json"
    previous = json.loads(snapshot.read_text()) if snapshot.exists() else {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda s: collect(s, today, cases), sources))
    for key, _, error in results:
        if error:
            print(f"Feed unavailable: {key}: {error}", flush=True)
    current, failures = merge_results(results, previous, today)
    publish(ROOT, sources, current, failures, today)
    print(f"Published {today}: {len(sources)-len(failures)}/{len(sources)} feeds refreshed.")


if __name__ == "__main__":
    main()
