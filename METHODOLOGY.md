# How the job lists work

[Browse the job lists](README.md) · [Employer feed coverage](coverage.md) · [Source register](sources.csv)

## Internships and new grad jobs

The internship and new grad indexes cover 17 career fields in the United States and Canada. Each field page shows up to 100 openings posted in the last seven UTC calendar days, including today. Its CSV contains every matching posting in the latest available employer feeds with a usable publication date. It includes older open postings.

An internship, co-op, student placement or summer analyst role needs an employer-provided title or employment level that identifies the placement. New grad pages include graduate programs, entry-level and junior titles, level I roles and postings marked entry-level by the employer. A management or supervisory title needs a graduate or entry-level signal in its own title. Employers set the eligibility requirements on each posting. Roles with an unclear career field or location are omitted.

The job title determines the career field. The employer’s department or function helps when a title is generic. A job has one primary career field and career stage. A qualifying US job can also appear on the H-1B board. The two sets of numbers can overlap.

## Dates, links and work arrangements

| Source | Date used | Posting destination |
| --- | --- | --- |
| [Greenhouse](https://developers.greenhouse.io/job-board.html) | First publication date | Employer posting |
| [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) | Reported publication date, which can change when republished | Employer posting |
| [Lever](https://github.com/lever/postings-api) | Posting creation timestamp when exposed | Employer posting |
| [SmartRecruiters](https://developers.smartrecruiters.com/docs/endpoints) | Public release date | Employer posting |

The date on a row comes from the feed. A routine edit or collection date cannot substitute for a missing publication date. Rows with future publication dates and past application deadlines are excluded. Duplicate links are collapsed after removing tracking parameters. Distinct requisitions at the same company can have identical titles.

The work model comes from the employer’s workplace field or location text. An unstated model is shown as **Not stated**. A location must identify the United States or Canada. The H-1B table shows US locations only. A company link opens its careers board. A job link opens the posting. The arrow in the company column repeats the preceding company.

## H-1B evidence

The US board covers software engineering, product management, marketing and design. It shows openings posted in the past 30 UTC calendar days, at any seniority, newest first within each field.

| Label | Evidence |
| --- | --- |
| Posting mentions H-1B support | The employer’s posting explicitly connects H-1B to sponsorship or transfer support. Its link opens the posting for the conditions. |
| Historical LCA | A certified H-1B Labor Condition Application for the same employer and a matching occupation was decided within the past 730 days. The link opens the case. The employer must confirm the policy for the current vacancy. |

A posting that explicitly rules out sponsorship is excluded from both groups. A generic visa mention, screening question or missing job description cannot establish eligibility. The historical register is selective. Its employer boards, filing titles, decision dates, case identifiers and sources are available for review. SmartRecruiters summaries are used for the career-stage boards. Their list endpoint omits the full description, so they do not contribute sponsorship claims. [Case register](sponsorship.csv) · [Department of Labor disclosure data](https://www.dol.gov/agencies/eta/foreign-labor/performance)

## Daily refresh

GitHub Actions schedules a refresh at 01:17 UTC each day. Each successful run replaces the previous feed snapshot. Jobs removed from a responding feed disappear. When a feed fails, its rows can carry over from the preceding UTC day and the coverage report marks the delay. More than 15% of feeds failing, or a completely empty response across all feeds, stops publication and preserves the previous dated snapshot.

The CSV includes the last successful check per job. Opening the employer link is the final check before applying. [Refresh history](https://github.com/Metix-AI-Lab/daily-job-lists/actions/workflows/refresh.yml)
