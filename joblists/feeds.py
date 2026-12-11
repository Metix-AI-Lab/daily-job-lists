"""Readers for public employer job boards. Only publication dates drive freshness."""
import gzip
import html
import json
import math
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen


@dataclass
class Posting:
    id: str
    title: str
    url: str
    posted: str
    locations: list
    department: str = ""
    employment: str = ""
    level: str = ""
    mode: str = ""
    description: str = ""
    deadline: str = ""
    company: str = ""
    pay: str = ""


@dataclass
class Source:
    provider: str
    board: str
    employer: str

    @property
    def key(self):
        return f"{self.provider}/{self.board}"

    @property
    def careers(self):
        host = {"ashby": "jobs.ashbyhq.com", "greenhouse": "job-boards.greenhouse.io",
                "smartrecruiters": "careers.smartrecruiters.com", "lever": "jobs.lever.co"}
        return f"https://{host[self.provider]}/{quote(self.board)}"


def clean(value):
    return " ".join(html.unescape(str(value or "")).split())


def plain(value):
    value = html.unescape(value or "")
    return clean(re.sub(r"<[^>]+>", " ", value))


def utc_day(value):
    if not value:
        return ""
    try:
        if isinstance(value, (float, int)):
            moment = datetime.fromtimestamp(value / 1000, timezone.utc)
        else:
            moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if not moment.tzinfo:
                moment = moment.replace(tzinfo=timezone.utc)
        return moment.astimezone(timezone.utc).date().isoformat()
    except (ValueError, TypeError, OSError, OverflowError):
        return ""


def public_url(value):
    if not isinstance(value, str) or not value.startswith("https://"):
        return ""
    try:
        p = urlsplit(value)
        if not p.hostname or p.username or p.password or re.search(r"[\s<>\x00-\x1f]", value):
            return ""
        query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
                 if not k.lower().startswith("utm_") and k.lower() not in {"gh_src", "lever-source", "trid"}]
        return urlunsplit((p.scheme, p.netloc, p.path, urlencode(query), ""))
    except ValueError:
        return ""


PAY_PERIODS = {v: name for name, variants in {
    'hour': ('hour', 'hourly', 'per hour', '1 hour'), 'day': ('day', 'daily', '1 day'),
    'week': ('week', 'weekly', '1 week'), 'month': ('month', 'monthly', '1 month'),
    'year': ('year', 'yearly', 'annual', 'annually', 'per year', '1 year'),
}.items() for v in variants}


def pay_label(low, high, currency, period, divisor=1):
    try:
        low, high = float(low) / divisor, float(high) / divisor
    except (TypeError, ValueError, OverflowError):
        return ''
    if not (math.isfinite(low) and math.isfinite(high) and 0 < low <= high):
        return ''
    currency = clean(currency).upper()
    unit = PAY_PERIODS.get(clean(period).lower())
    if not re.fullmatch('[A-Z]{3}', currency) or not unit:
        return 'Pay disclosed'
    amounts = [f'{v:,.2f}'.rstrip('0').rstrip('.') for v in (low, high)]
    amount = amounts[0] if low == high else ' to '.join(amounts)
    return f'{currency} {amount}/{unit}'


def single_pay(labels):
    distinct = {label for label in labels if label}
    if len(distinct) > 1:
        return 'Pay disclosed (varies by location or tier)'
    return next(iter(distinct), '')


def detail_pay(source, job, read):
    """Read optional public salary data only for shortlisted-window candidates."""
    board, job_id = quote(source.board, safe=''), quote(job.id, safe='')
    if source.provider == 'greenhouse':
        data = read(f'https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{job_id}?pay_transparency=true')
        ranges = []
        for band in data.get('pay_input_ranges') or []:
            # Greenhouse does not supply a standard period field. Use the band
            # title only if it explicitly names hourly or annual pay.
            unit = re.search(r'\b(hourly|annual|yearly|monthly|weekly|daily)\b', clean(band.get('title')), re.I)
            ranges.append(pay_label(band.get('min_cents'), band.get('max_cents'), band.get('currency_type'),
                                    unit[0] if unit else '', 100))
        return single_pay(ranges)
    data = read(f'https://api.smartrecruiters.com/v1/companies/{board}/postings/{job_id}')
    return smart_pay(data.get('compensation'))


def smart_pay(compensation):
    if not isinstance(compensation, dict):
        return ''
    salary = compensation.get('salary') or compensation
    if not isinstance(salary, dict):
        return ''
    currency = salary.get('currency') or compensation.get('currency')
    if isinstance(currency, dict):
        currency = currency.get('code')
    return pay_label(salary.get('min'), salary.get('max'), currency, compensation.get('period') or salary.get('period'))


def greenhouse(j, board=""):
    full = j.get("content", "")
    url = public_url(j.get("absolute_url"))
    target = urlsplit(url)
    if board == "asana" and target.hostname in {"asana.com", "www.asana.com"} and target.path.startswith("/jobs/apply/"):
        # The Asana wrapper can show a 404 while its employer-hosted form is open.
        url = "https://job-boards.greenhouse.io/embed/job_app?" + urlencode({"for": board, "token": j["id"]})
    return Posting(str(j["id"]), clean(j.get("title")), url,
                   utc_day(j.get("first_published")), [(clean((j.get("location") or {}).get("name")), "")],
                   department=" ".join(d.get("name", "") for d in (j.get("departments") or [])),
                   description=plain(full), deadline=utc_day(j.get("application_deadline")),
                   company=clean(j.get("company_name")))


def ashby(j):
    if j.get("isListed") is False:
        return None
    locations = []
    for entry in [j, *(j.get("secondaryLocations") or [])]:
        address = entry.get("address") or {}
        addr = address.get("postalAddress", address)
        label = clean(entry.get("location") or addr.get("addressLocality"))
        country = clean(addr.get("addressCountry"))
        locations.append((label, country))
    comp = j.get('compensation') or {}
    pay = single_pay(pay_label(c.get('minValue'), c.get('maxValue'), c.get('currencyCode'), c.get('interval'))
                     for c in comp.get('summaryComponents') or [] if c.get('compensationType') == 'Salary')
    return Posting(str(j.get("id") or j.get("jobUrl")), clean(j.get("title")), public_url(j.get("jobUrl")),
                   utc_day(j.get("publishedAt")), locations, clean(j.get("department")), clean(j.get("employmentType")),
                   mode=j.get("workplaceType") or ("Remote" if j.get("isRemote") else ""),
                   description=clean(j.get("descriptionPlain") or plain(j.get("descriptionHtml"))),
                   deadline=utc_day(j.get("applicationDeadline")), pay=pay)


def lever(j):
    c = j.get("categories") or {}
    locations = c.get("allLocations") or [c.get("location")]
    details = [j.get("descriptionPlain", ""), j.get("additionalPlain", "")]
    details.extend(plain(item.get("content")) for item in (j.get("lists") or []))
    band = j.get('salaryRange') or {}
    return Posting(str(j["id"]), clean(j.get("text")), public_url(j.get("hostedUrl")),
                   utc_day(j.get("createdAt")), [(clean(v), clean(j.get("country")) if len(locations) == 1 else "")
                                                   for v in locations],
                   clean(c.get("department") or c.get("team")), clean(c.get("commitment")),
                   mode=clean(j.get("workplaceType")), description=" ".join(filter(None, details)),
                   pay=pay_label(band.get('min'), band.get('max'), band.get('currency'), band.get('interval')))


def smart(j, board):
    loc = j.get("location") or {}
    location = clean(loc.get("fullLocation")) or ", ".join(filter(None, (loc.get("city"), loc.get("region"), loc.get("country"))))
    company = j.get("company") or {}
    link = j.get("postingUrl") or f"https://jobs.smartrecruiters.com/{quote(company.get('identifier') or board)}/{quote(str(j['id']))}"
    return Posting(str(j["id"]), clean(j.get("name")), public_url(link), utc_day(j.get("releasedDate")),
                   [(location, clean(loc.get("country")))], clean((j.get("function") or {}).get("label")),
                   clean((j.get("typeOfEmployment") or {}).get("label")), clean((j.get("experienceLevel") or {}).get("label")),
                   clean(loc.get("locationType") or ("Remote" if loc.get("remote") else "")),
                   company=clean(company.get("name")), pay=smart_pay(j.get('compensation')))


def fetch_json(url):
    request = Request(url, headers={"User-Agent": "MetixAI-JobLists/1.0 (+https://github.com/Metix-AI-Lab/daily-job-lists)",
                                   "Accept": "application/json", "Accept-Encoding": "gzip"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=40) as res:
                raw = res.read()
                if res.headers.get("Content-Encoding", "").lower() == "gzip":
                    raw = gzip.decompress(raw)
                return json.loads(raw)
        except HTTPError as exc:
            if exc.code not in (408, 429, 500, 502, 503, 504) or attempt == 2:
                raise
            retry = exc.headers.get("Retry-After", "")
            delay = min(int(retry), 30) if retry.isdigit() else 2 ** (attempt + 1)
        except (TimeoutError, URLError, OSError):
            if attempt == 2:
                raise
            delay = 2 ** (attempt + 1)
        time.sleep(delay)


def array(payload, key=None):
    rows = payload.get(key) if key and isinstance(payload, dict) else payload if key is None else None
    if not isinstance(rows, list):
        raise ValueError(f"Invalid provider response: expected a list in {key or 'response'}")
    return rows


def postings(source, read=fetch_json):
    name = quote(source.board)
    if source.provider == "greenhouse":
        data = read(f"https://boards-api.greenhouse.io/v1/boards/{name}/jobs?content=true")
        return [greenhouse(j, source.board) for j in array(data, "jobs")]
    if source.provider == "ashby":
        data = read(f"https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true")
        return [job for j in array(data, "jobs") if (job := ashby(j))]
    if source.provider == "lever":
        # The unpaginated JSON endpoint returns all published postings.
        return [lever(j) for j in array(read(f"https://api.lever.co/v0/postings/{name}?mode=json"))]
    if source.provider != "smartrecruiters":
        raise ValueError(f"Unknown provider {source.provider}")
    result = {}
    for country in ("us", "ca"):
        offset = 0
        seen = set()
        while True:
            params = urlencode({"country": country, "destination": "PUBLIC", "limit": 100, "offset": offset})
            data = read(f"https://api.smartrecruiters.com/v1/companies/{name}/postings?{params}")
            batch = array(data, "content")
            total = int(data["totalFound"])
            if not batch and offset < total:
                raise ValueError("Posting API returned an incomplete page")
            ids = {str(j["id"]) for j in batch}
            if ids and not ids - seen:
                raise ValueError("Posting API repeated a page")
            seen.update(ids)
            for j in batch:
                job = smart(j, name)
                result[job.id] = job
            offset += len(batch)
            if offset >= total:
                break
    return list(result.values())
