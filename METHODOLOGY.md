# How Metix AI selects job picks

<a href="https://metix.ai/"><picture><source media="(prefers-color-scheme: dark)" srcset="https://metix.ai/assets/img/metix-logo-white.png"><img src="https://metix.ai/assets/img/metix-logo.png" alt="Metix AI" width="150"></picture></a>

[Job picks](README.md) · [Employer feed coverage](coverage.md) · [Source register](sources.csv)

Metix AI Lab maintains these public lists for job seekers. Employers publish the openings and handle applications. If a listing has closed or a detail is wrong, [report it to the maintainers](https://github.com/Metix-AI-Lab/daily-job-lists/issues/new).

## Selection

We consider postings published today or during the preceding two UTC calendar dates. The employer must still list the job in the current refresh. We exclude future dates, passed application deadlines, talent pools, and titles advertising unpaid or commission-only work.

| Page | Maximum picks | Employer limit |
| --- | ---: | --- |
| One career field, internships or new grad | 3 | One per employer |
| Internship index, new grad index or main directory | 8 | One per employer |
| US H-1B tech jobs | 3 | One per employer |

An opening needs at least one detail that matters to applicants. We show that detail in **Why selected**.

- **Pay.** The employer provides positive numeric pay figures. We show amounts when the currency and pay period are clear. “Pay disclosed” directs you to the posting for its units, tiers or local ranges. We do not estimate compensation.
- **Flexibility.** The employer specifies remote or hybrid work in its workplace or location field. Geographic restrictions still apply.
- **Career pathway.** The title explicitly names a co-op, a paid internship, a rotation, or a graduate or early-career opening. A generic internship or junior title alone earns no priority.
- **H-1B.** On the US tech board, the posting’s own statement of sponsorship or transfer support can qualify the job. Historical employer evidence requires another qualifying detail.

Each list sorts by employer publication date, newest first. Within a date, posting-specific H-1B evidence takes priority on the visa board. We then prefer more qualifying details, followed by disclosed pay and flexible work. Company, title and application URL break remaining ties. We skip duplicate application links and further picks from the same employer on each page. Indexes select from that day's field picks. The CSV contains exactly the visible picks in the same order. A field can have zero picks.

## Eligibility and dates

Internship and new grad lists cover 17 career fields in the United States and Canada. Employers identify internships through the title, contract type or level. A new grad pick also needs an explicit entry-level indicator in the title, such as new grad, early career, junior or engineer I. Check the employer's posting for experience and degree requirements. A role has one primary career field and stage and may also qualify for the H-1B board.

| Source | Date used |
| --- | --- |
| [Greenhouse](https://developers.greenhouse.io/job-board.html) | First publication date |
| [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) | Employer-reported publication date, which may change on republication |
| [Lever](https://github.com/lever/postings-api) | Posting creation time, when exposed |
| [SmartRecruiters](https://developers.smartrecruiters.com/docs/posting-api) | Public release date |

Routine edits and the time we collect a posting do not determine its age. A job title links to the employer's application page. The company link opens its careers board.

## H-1B evidence

The US board covers software engineering, product management, marketing and design at any seniority. It uses the same three-date window as the other boards.

| Label | Evidence |
| --- | --- |
| Posting mentions H-1B support | The posting explicitly mentions H-1B sponsorship or transfer support. Open the linked posting for its conditions. |
| Historical LCA | A certified Labor Condition Application for the same employer and a matching occupation was decided within the past 730 days. Open the linked case and confirm the current opening's policy with the employer. |

We exclude postings that explicitly rule out sponsorship. A generic visa question or an absent job description cannot establish sponsorship. SmartRecruiters summaries contribute career-stage picks only. [Case register](sponsorship.csv) · [US Department of Labor disclosure data](https://www.dol.gov/agencies/eta/foreign-labor/performance)

## Daily refresh

The feed refresh is scheduled for 01:17 UTC. Each independent repository is scheduled to publish its picks at 02:47 UTC. We use only source records checked on the snapshot date. If fewer than 85% of feeds succeed, or every feed returns empty, the previously dated edition stays online. Each CSV states when its postings were last checked. [Refresh history](https://github.com/Metix-AI-Lab/daily-job-lists/actions/workflows/refresh.yml)

Curated by [Metix AI](https://metix.ai/).
