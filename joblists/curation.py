"""Choose a dated, employer-diverse shortlist with candidate-visible reasons."""
from datetime import timedelta

from .catalog import GRAD, words

WINDOW_DAYS = 3
FIELD_LIMIT = 3
INDEX_LIMIT = 8

COOP = words(r"co[- ]?op|work[- ]study placement")
PAID_INTERN = words(r"paid (?:summer |winter |spring |fall )?(?:internship|intern)")
ROTATION = words(r"rotational (?:program(?:me)?|associate|analyst|internship)|graduate rotation(?:al)? (?:program(?:me)?|scheme)")
GRAD_PROGRAM = words(r"graduate (?:program(?:me)?|scheme|trainee)|new[- ](?:college |university )?grad(?:uate)?s?|recent graduates?|early[- ]career[s]?|university grad(?:uate)?s?")
UNPAID = words(r"unpaid|commission[- ]only")


def since(today):
    return (today - timedelta(days=WINDOW_DAYS - 1)).isoformat()


def select(rows, today, limit, visa=False):
    first, last = since(today), today.isoformat()
    candidates = []
    for row in rows:
        if not first <= row['posted'] <= last or row['verified'] != last:
            continue
        if row.get('deadline') and row['deadline'] < last:
            continue
        title = row['title']
        if UNPAID.search(title):
            continue
        if not visa and row['stage'] == 'new-grad' and not GRAD.search(title):
            continue
        posting_support = visa and row['evidence'].startswith('Posting')
        reasons = []
        if posting_support:
            reasons.append('Employer mentions H-1B support')
        pay = row.get('pay', '')
        if pay:
            reasons.append(pay)
        flexible = row['mode'] in {'Remote', 'Hybrid'}
        if flexible:
            reasons.append(row['mode'] + ' work')
        if ROTATION.search(title):
            reasons.append('Rotation program')
        elif row['stage'] == 'internships' and COOP.search(title):
            reasons.append('Co-op placement')
        elif row['stage'] == 'internships' and PAID_INTERN.search(title):
            reasons.append('Paid internship')
        elif row['stage'] == 'new-grad' and GRAD_PROGRAM.search(title):
            reasons.append('Explicit graduate or early-career opening')
        if not reasons:
            continue
        # Within a publication date, prefer stronger evidence. Names and URLs
        # give otherwise equal listings a reproducible order across runs.
        rank = (-int(row['posted'].replace('-', '')), -int(bool(posting_support)), -len(reasons),
                -int(bool(pay)), -int(flexible), row['company'].casefold(), title.casefold(), row['url'])
        candidates.append((rank, {**row, 'highlight': ' · '.join(reasons)}))
    chosen, employers, urls = [], set(), set()
    for _, row in sorted(candidates, key=lambda entry: entry[0]):
        employer = ' '.join(row['company'].casefold().split())
        if employer in employers or row['url'] in urls:
            continue
        chosen.append(row)
        employers.add(employer)
        urls.add(row['url'])
        if len(chosen) == limit:
            break
    return chosen
