"""Grade imported leads so auto-apply can pick the good ones.

Bulk import (CSV, Excel, PDF, pasted text) adds leads with no grade, and
auto-apply only emails grade A/B. This step scores every ungraded imported lead
with the same scoring.py the scraper uses, then writes the grade back through
/api/companies/bulk — that endpoint replaces a grade only when the new score is
higher, and an imported row starts at 0, so contacts, notes and stage are never
touched.

    python grade_imports.py            # grade and save
    python grade_imports.py --dry-run  # print the grades; write nothing

What an import usually lacks is a job description, so scoring's "no JD" penalty
and qualify.py's cap (no A without a real JD) apply: a strong row — a title that
names your stack, an HR email, a tracked city — lands at B, which auto-apply
sends. A row with no job title cannot show a stack match and stays C/D.
"""
import argparse
import sys

import scoring
from models import Job
from pilot_client import Dashboard, load_creds

TAB_CITY = {"blr": "Bangalore", "pune": "Pune", "lko": "Lucknow", "noida": "Noida", "rem": "Remote"}


def to_job(c: dict) -> Job:
    job = c.get("job") or {}
    return Job(
        company=c["n"],
        role=job.get("t") or "",
        url=job.get("u") or "",
        platform="manual",            # hand- or AI-curated list: neutral trust, no bonus
        location_raw=TAB_CITY.get(c.get("tab"), c.get("city") or ""),
        jd_text=c.get("note") or "",
        emails=(c.get("hr") or []) + (c.get("em") or []),
        phones=c.get("wa") or [],
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    dash = Dashboard.from_creds(load_creds())
    todo = [c for c in dash.get("/api/companies")
            if c.get("source") == "import" and not c.get("grade")]
    if not todo:
        print("grade imports: nothing to grade")
        return 0

    rows, counts = [], {}
    for c in todo:
        job = to_job(c)
        scoring.score_job(job)
        counts[job.grade] = counts.get(job.grade, 0) + 1
        print(f"  {job.grade} {job.score:3d}  {c['n'][:40]:40s}  {job.role[:40]}")
        rows.append({"name": c["n"], "tab": c["tab"], "source": "import", "platform": "manual",
                     "grade": job.grade, "score": max(1, job.score), "reasons": job.reasons})

    if not args.dry_run:
        for i in range(0, len(rows), 100):
            dash.post("/api/companies/bulk", {"companies": rows[i:i + 100]})
    print("grade imports: graded " + str(len(rows)) + " — "
          + ", ".join(f"{g}:{counts[g]}" for g in "ABCD" if g in counts)
          + (" (dry run, nothing saved)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
