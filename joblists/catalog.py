"""Editorial rules shared by the daily pages and their complete CSV tables."""
import re
from datetime import date


def words(pattern):
    return re.compile(r"\b(?:" + pattern + r")\b", re.I)


# A specific title match wins over a broad department, e.g. a product marketing
# manager belongs in Marketing and a design verification engineer in Engineering.
FIELDS = {
    "software-engineering": "Software Engineering",
    "data-analysis": "Data Analysis & Science",
    "business-analysis": "Business Analysis",
    "management": "Management & Operations",
    "engineering": "Engineering & Development",
    "design": "Creative & Design",
    "product-management": "Product Management",
    "sales": "Sales & Business Development",
    "accounting-finance": "Accounting & Finance",
    "arts-entertainment": "Arts & Entertainment",
    "legal": "Legal & Compliance",
    "human-resources": "Human Resources",
    "public-sector": "Public Sector & Government",
    "education": "Education & Training",
    "support": "Customer Service & Support",
    "marketing": "Marketing & Communications",
    "consulting": "Consulting",
}
STAGES = {"internships": "Internships", "new-grad": "New Grad"}
H1B_FIELDS = ("software-engineering", "product-management", "marketing", "design")
TITLE_RULES = [(key, words(pattern)) for key, pattern in [
    ("marketing", r"marketing|public relations|communications?|advertising|social media|brand strateg(?:y|ist)|copywrit(?:er|ing)|content strateg(?:y|ist)|publicity"),
    ("human-resources", r"human resources?|people (?:operations|team|partner|analytics)|talent (?:acquisition|management)|recruit(?:er|ing|ment)|human capital|HR|human resource management"),
    ("legal", r"legal|paralegal|attorney|counsel|law clerk|compliance|privacy counsel|juris doctor"),
    ("education", r"teacher|teaching|educator|instructional|curriculum|tutor(?:ing)?|school leader|classroom|education(?:al)?|training specialist"),
    ("product-management", r"product (?:manag(?:er|ers|ement)|owner|lead)|associate product manager|product strategy|APM"),
    ("accounting-finance", r"account(?:ing|ant)|financ(?:e|ial)|treasury|audit(?:or|ing)?|tax|bookkeep(?:er|ing)|investment|actuar(?:ial|y)|underwrit(?:er|ing)|banking|equity research|controller|payroll|payments? analysts?"),
    ("business-analysis", r"business (?:systems? |intelligence |process )?analys(?:t|is|ts)|business intelligence|business analytics|strategy analyst|operations (?:analyst|research)"),
    ("data-analysis", r"data (?:analys(?:t|is|ts)|analytics|scien(?:ce|tist)s?|engineering|engineers?)|analytics engineers?|quantitative (?:research(?:er)?|analyst)|business data|biostatistic(?:s|ian)|statistician|machine learning scien(?:ce|tist)|applied scien(?:ce|tist)"),
    ("support", r"customer (?:service|care|support|success|experience)|technical support|support (?:engineer|specialist|representative)|help ?desk|service desk"),
    ("sales", r"sales|business development|account (?:executive|manager|management)|partnerships|commercial development|revenue operations"),
    ("consulting", r"consult(?:ing|ancy|ants?)|advisory|advisers?"),
    ("public-sector", r"public (?:policy|administration|affairs|sector|health|works)|legislat(?:ive|ure)|municipal|city planning|government (?:affairs|relations)|urban plan(?:ner|ning)"),
    ("arts-entertainment", r"animation|animator|artist|music|broadcast(?:ing)?|film|cinema|television|entertainment|theat(?:re|er)|editorial|video produc(?:er|tion)|post[- ]production|newsroom|journalis(?:m|t)|visual effects|game produc(?:er|tion)"),
    ("engineering", r"(?:mechanical|civil|chemical|aerospace|electrical|electronics|hardware|industrial|manufacturing|systems safety|structural|process|environmental|power|thermal|materials|quality|optical|geotechnical|transportation|water|geology|geological|test|construction|field|automation|verification) engineer(?:ing)?|design verification|architecture intern|architectural|construction|mechatronics"),
    ("design", r"design(?:er|ers)?|UX|UI|user experience|user interface|user research|graphic artist|creative director|art director|creative services|illustrat(?:or|ion)"),
    ("software-engineering", r"software|developers?|frontend|front[- ]end|backend|back[- ]end|full[- ]?stack|machine learning|ML engineer|A\.?I\.? (?:engineer|integration)|artificial intelligence|computer science|cybersecurity|security engineer|DevOps|SRE|site reliability|cloud engineer|embedded|firmware|mobile engineer|(?:cloud|network|IT|platform) infrastructure|platform engineer|distributed systems|technical staff|programmer|SWE"),
    ("engineering", r"engineers?|engineering|R&D|architects?|technician|survey(?:or|ing)|scientist"),
    ("management", r"management|operations?|supply chain|logistics|project manage(?:r|ment)|program manage(?:r|ment)|strategy|procurement|executive"),
]]
HINTS = {"education": "education", "engineering": "engineering", "finance": "accounting-finance",
         "information technology": "software-engineering", "design": "design",
         "product": "product-management", "government": "public-sector"}


GENERIC_INFRA = re.compile(r"^(?:(?:junior|senior|sr\.?|staff|principal|lead) )?infrastructure engineer(?:ing)?\b", re.I)
DIGITAL_INFRA_TEAM = words(r"cloud|software|computing|DevOps|SRE|network|information technology|platform engineering")


def classify(title, department="", employer=""):
    if GENERIC_INFRA.search(title) and DIGITAL_INFRA_TEAM.search(department):
        return "software-engineering"
    for text in (title, department):
        for key, pattern in TITLE_RULES:
            if pattern.search(text):
                return key
        if text.strip().lower() in HINTS:
            return HINTS[text.strip().lower()]
    if employer.startswith(("City and County of ", "City of ")):
        return "public-sector"
    return None


INTERN = words(r"interns?|internship(?:s)?|co[- ]?op|working student|student placement|summer (?:analyst|associate|student)|stagiaire|alternance")
GRAD = words(r"new[- ](?:college |university |univ )?grad(?:uate)?s?|recent graduates?|university grad(?:uate)?s?|college grad(?:uate)?s?|early[- ](?:career[s]?|talent)|entry[- ]level|junior|jr|campus hir(?:e|ing)|graduate (?:program(?:me)?|scheme|trainee|engineer|analyst|developer|consultant)|(?:engineer|analyst|developer|consultant)[, -]+graduate|(?:engineer|analyst|designer|scientist|accountant|specialist|developer|associate) (?:I|1)")
SENIOR = words(r"senior|sr|staff|principal|director|head of|vice president|vp|chief|lead|II|III|IV|[2-9]")
INTERN_STAFF = words(r"(?:internship|intern|early career|campus|university|graduate) program(?:me)? (?:manager|coordinator|director|lead|specialist)|(?:coordinator|manager|director|lead|specialist)[, -]+(?:internship|intern|early career|graduate) program|(?:intern|campus|university|early career) recruit(?:er|ing)|graduate (?:admissions|advis(?:er|or)|relations)")
POOL = words(r"talent (?:community|network|pool)|expression of interest|register your interest|general application|future opportunities|unpaid training course")


def stage_of(title, employment="", level=""):
    if POOL.search(title) or INTERN_STAFF.search(title):
        return None
    if INTERN.search(title) or INTERN.search(employment) or level.lower() == "internship":
        return "internships"
    if SENIOR.search(title):
        return None
    if GRAD.search(title) and not words(r"junior (?:high|varsity)").search(title):
        return "new-grad"
    if words(r"manager|supervisor|superintendent|controller|dean|headmaster").search(title):
        return None
    if level.lower().replace("-", " ") in {"entry level", "entrylevel"}:
        return "new-grad"
    return None


def level_of(title, stage, level):
    if stage:
        return "Intern" if stage == "internships" else "Entry level"
    if words(r"director|vice president|head of|chief").search(title):
        return "Director / executive"
    if words(r"principal|staff|lead").search(title):
        return "Staff / lead"
    if words(r"senior|sr").search(title):
        return "Senior"
    return level or "Not stated"


US_MARKER = words(r"United States(?: of America)?|USA|U\.S\.A|U\.S|US")
CA_MARKER = words(r"Canada")
STATES = "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
PROVINCES = "AB BC MB NB NL NS NT NU ON PE QC SK YT".split()
US_REGIONS = words(r"California|New York|Massachusetts|Illinois|Colorado|Texas|Washington DC|Virginia|Arizona|Michigan|Florida|Pennsylvania|Maryland|Minnesota|Wisconsin|Georgia, US|North Carolina|New Jersey|Oregon|Utah|Ohio")
CA_REGIONS = words(r"Ontario|Québec|Quebec|British Columbia|Alberta|Manitoba|Saskatchewan|New Brunswick|Nova Scotia|Yukon|Nunavut")
US_CITIES = words(r"San Francisco|South San Francisco|New York City|NYC|SSF|SEA|San Jose|Seattle|Boston|Austin|Palo Alto|Mountain View|Los Angeles|Redwood City|Chicago|San Diego|Washington,? D\.?C")
CA_CITIES = words(r"Toronto|Montr[ée]al|Vancouver|Ottawa|Waterloo|Calgary")
FOREIGN = words(r"UK|United Kingdom|England|Ireland|Germany|France|Australia|Singapore|India|Mexico|Brazil|Japan|Netherlands|London|Dublin|Berlin|Paris|Sydney|Amsterdam")


def country_of(label, country=""):
    if country.strip():
        return {"us": "US", "usa": "US", "united states": "US", "united states of america": "US",
                "ca": "CA", "can": "CA", "canada": "CA"}.get(country.strip().lower())
    if CA_MARKER.search(label):
        return "CA"
    if US_MARKER.search(label):
        return "US"
    codes = re.findall(r"(?:,\s*|^)([A-Z]{2})(?=\s*(?:$|[,;(/]|\d))", label)
    if any(code in PROVINCES for code in codes) or CA_REGIONS.search(label):
        return "CA"
    if any(code in STATES for code in codes) or US_REGIONS.search(label):
        return "US"
    if CA_CITIES.fullmatch(label.strip()):
        return "CA"
    if US_CITIES.fullmatch(label.strip()):
        return "US"
    return None


def locations_for(label, stated_country=""):
    if stated_country:
        country = country_of(label, stated_country)
        return [(label or {"US": "United States", "CA": "Canada"}[country], country)] if country else []
    places = []
    for part in re.split(r"\s*[;|•]\s*|\s+/\s+|\s+or\s+", label, flags=re.I):
        part = part.strip()
        # Some feeds put several countries in one comma-separated string. Keep
        # each city's state/country suffix, then test each resulting place.
        candidates = [part]
        if "," in part and (CA_CITIES.search(part) or CA_MARKER.search(part) or FOREIGN.search(part)):
            candidates = []
            for piece in (token.strip() for token in part.split(",")):
                suffix = (piece in STATES + PROVINCES or US_MARKER.fullmatch(piece) or CA_MARKER.fullmatch(piece)
                          or CA_REGIONS.fullmatch(piece) or FOREIGN.fullmatch(piece) and
                          piece.lower() in {"uk","united kingdom","england","ireland","germany","france","australia","india","mexico","brazil","japan","netherlands"})
                if candidates and suffix:
                    candidates[-1] += ", " + piece
                else:
                    candidates.append(piece)
        for candidate in candidates:
            country = country_of(candidate)
            if country:
                places.append((candidate, country))
    return places


def work_model(stated, location):
    for result, pattern in [("Hybrid", r"hybrid"), ("Remote", r"remote"), ("On site", r"on[- ]?site|in[- ]office")]:
        if words(pattern).search(stated or ""):
            return result
    for result, pattern in [("Hybrid", r"hybrid"), ("Remote", r"remote"), ("On site", r"on[- ]?site|in[- ]office")]:
        if words(pattern).search(location):
            return result
    return "Not stated"


H1 = r"h[-‐‑– ]?1[- ]?b"
NO_SPONSOR = re.compile(
    r"(?:\bno\b|cannot|can't|unable|ineligible|do(?:es)? not|don't|not (?:be |currently )?(?:able|eligible)|will not|won't|without|must not|mustn't)"
    r"[^.!?;\n]{0,105}(?:sponsor|work visa|immigration support|H[- ]?1B)|"
    r"(?:sponsor(?:ship)?|visa support|H[- ]?1B)[^.!?;\n]{0,85}(?:not (?:available|offered|provided|supported|eligible|sponsored)|unavailable|prohibited|cannot be)|"
    r"(?:citizens?(?:hip)?|permanent residen(?:t|ts|cy)) (?:only|required)|"
    r"(?:must be|restricted to|only open to) (?:a |an )?(?:u\.?s\.? (?:citizen|person)|permanent resident)|"
    r"(?:active|must (?:hold|possess|obtain)) [^.;]{0,30}(?:security clearance|secret clearance)", re.I)
POSITIVE_H1 = re.compile(
    rf"(?:\bwe\s+)?(?:will|can|may|able to|willing to|open to|happy to|do|actively)\s+"
    rf"(?:provide\s+|offer\s+|support\s+)?sponsor(?:ship)?\b[^.;!?\n]{{0,70}}\b{H1}\b|"
    rf"\b(?:we\s+)?(?:offer|provide|support|sponsor)(?:s|ing)?\s+(?:eligible candidates (?:for )?|work visas? including |visa sponsorship (?:including|for) )?{H1}\b|"
    rf"\b{H1}\b(?:\s+visa)?\s+(?:sponsorship|transfers?)\s+(?:(?:is|are|may be|can be)\s+)?(?:available|offered|provided|supported|welcome|considered)|"
    rf"\bvisa sponsorship (?:is )?(?:available|provided|offered)\s*(?:including|for|[:(])\s*{H1}\b", re.I)


def sponsor_evidence(description, posting_url, board, field, title, today, cases):
    if not description or NO_SPONSOR.search(description):
        return None
    if POSITIVE_H1.search(description):
        return ("Posting mentions H-1B support", posting_url)
    for case in cases.get((board, field), ()):
        age = (today - date.fromisoformat(case["decision_date"])).days
        # Match the occupation in the filing, not just an employer's career field.
        base = re.sub(r"^senior\s+", "", case["filing_title"], flags=re.I)
        if 0 <= age <= 730 and words(re.escape(base) + r"s?").search(title):
            return ("Historical LCA · " + case["case_number"], case["evidence_url"])
    return None
