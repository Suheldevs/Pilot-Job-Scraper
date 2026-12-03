# Import file formats

**Import & export → Bulk import** in the dashboard takes **CSV, Excel (.xlsx/.xls),
PDF, JSON, or text pasted into the box**. Download
[sample-leads.csv](sample-leads.csv) for a working example (it opens in Excel too).

## Bulk import (any lead list)

Every row is shown in a preview table before anything is saved. You can untick
rows and change the city there. Companies already in the pipeline are flagged
and unticked.

* **CSV / Excel / a pasted table** are read in the browser, exactly. Column
  names are forgiving, so `Company`, `Company Name` and `name` all work. The
  first sheet of a workbook is used.

  | Field | Header names it recognises |
  |---|---|
  | company (required) | Company, Company Name, Name, Organisation, Employer |
  | city | City, Location, Place, Region, Office, tab |
  | HR email | HR Email, Careers Email, Recruiter Email, hr |
  | email | Email, Email ID, Mail, Contact Email, em |
  | WhatsApp | WhatsApp, Phone, Mobile, Contact Number, wa |
  | LinkedIn | LinkedIn, LinkedIn URL, li |
  | role | Role, Job Title, Position, Title, Opening, Designation |
  | job link | Job Link, Apply Link, Job URL, Link, URL |
  | website, notes | Website, Domain · Notes, Remarks, Description |
  | stage | Stage, Status |

  A cell can hold several emails or numbers separated by `,` `;` or `/`. Any
  email that looks like a hiring inbox (careers@, hr@, jobs@, talent@ …) is
  filed as an HR email, whichever column it was in. 10-digit Indian mobiles get
  `91` added. Columns it does not recognise are listed and ignored.
* **PDF or free text** (a list from an AI chat, notes, a forwarded message) is
  read by the AI. It copies emails and numbers exactly, and drops any it cannot
  find in the source. A PDF can be up to about 7 MB, which is a few hundred rows.
* **City**: Bangalore, Pune, Lucknow, Noida and Remote map to their tabs.
  Delhi, Gurgaon, Ghaziabad and Faridabad go to Noida / NCR. Any other named
  city goes to **Other**, with the name kept. A row with no city uses the
  "City when not given" picker.
* **After import**: the next scrape run grades the imported leads
  (`grade_imports.py`) with the same scoring the scraper uses. Auto-apply then
  emails the grade A/B ones that have an HR email and a job title naming your
  stack. With no job description, a strong row tops out at B. A row with no job
  title cannot show a stack match, so it stays at C/D and is not auto-emailed.

The strict format below still works through the same box.

Nothing is ever overwritten by an import — existing companies are left as they
are, and only new ones get added. Progress (stage/notes) merges newest-wins.

## CSV

One company per row. Only `name` and `tab` are required.

| Column | Required | Values / notes |
|---|---|---|
| `name` | **yes** | Company name. Also its identity — re-importing the same name in the same city does nothing. |
| `tab` | **yes** | `blr` · `pune` · `lko` · `noida` · `rem` |
| `section` | no | Contact-quality tier within the city. Auto-assigned if blank (HR email → tier 1, WhatsApp/live opening → tier 2, else last tier). `blr`: `s1,s2,s3` · `pune`: `p1,p2,p3` · `lko`: `l1,l2,l3` · `noida`: `n1,n2` · `rem`: `r1` |
| `hr` | no | HR inbox email(s). **Multiple values separated by `;`** (not commas — commas are the CSV delimiter). |
| `em` | no | General email(s), `;`-separated. |
| `wa` | no | WhatsApp number(s), `;`-separated, digits only with country code, e.g. `919611738802`. |
| `li` | no | LinkedIn company handle (e.g. `zethic-tech`) or a full URL. |
| `land` | no | Landline, free text. |
| `note` | no | Why they're worth contacting. Wrap in `"` if it contains a comma. Since migration 011 this lands on **your profile's** note for the lead, not on the shared company row — importing the same file as two different users gives each their own copy. |
| `job_url` | no | Link to a live opening. |
| `job_title` | no | Title of that opening. |
| `stage` | no | `none` (default) · `contacted` · `replied` · `interviewing` · `offer` · `rejected` |

Example:

```csv
name,tab,section,hr,em,wa,li,land,note,job_url,job_title,stage
Zethic Technologies,blr,s1,careers@zethic.com,hello@zethic.com,919611738802;919036910024,zethic-tech,,"Small team, founded 2019.",,,none
```

## JSON

Two shapes are accepted.

**Current export shape** (what the Export button produces — use this for backups):

```json
{
  "companies": [
    {
      "tab": "blr",
      "section": "s1",
      "n": "Zethic Technologies",
      "hr": ["careers@zethic.com"],
      "em": ["hello@zethic.com"],
      "wa": ["919611738802"],
      "li": "zethic-tech",
      "note": "Small team, founded 2019.",
      "job": { "u": "https://...", "t": "Full Stack Developer" },
      "stage": "contacted",
      "stage_note": "Emailed, no reply yet."
    }
  ],
  "template": "Hello, I am {name} …"
}
```

**Legacy hey.html shape** (the old localStorage export) is also accepted, so
old backups still load:

```json
{
  "state":  { "zethic-technologies": { "stage": "contacted", "at": 1788500000000, "note": "" } },
  "custom": { "s1": [ { "n": "Zethic Technologies", "hr": ["careers@zethic.com"] } ] },
  "tpl": "Hello, I am {name} …"
}
```

Note `custom` there is keyed by **section** (`s1`, `p2`, `r1`…), not by city.

## Pushing straight from the scraper

The scraper skips files entirely and posts to the API:

```
python push.py --url https://<your-site>.pages.dev --password '<passphrase>'
```

See [README.md](README.md).
