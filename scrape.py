"""Manual cross-platform scrape runner — same job as scrape.cmd, works on
Windows, macOS and Linux since it's plain Python instead of a batch file.

Usage:
    python scrape.py

Reads the same .push-credentials file as scrape.cmd (KEY=VALUE lines),
requires JO_URL, JO_EMAIL, JO_PASSWORD, and runs push.py with the same
flags scrape.cmd uses. Output is echoed to the console and appended to
scrape.log, same as the batch version.
"""
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CREDENTIALS_FILE = HERE / ".push-credentials"
LOG_FILE = HERE / "scrape.log"
REQUIRED = ["JO_URL", "JO_EMAIL", "JO_PASSWORD"]
LOG_MAX_BYTES = 2 * 1024 * 1024
LOG_KEEP_LINES = 2000


def load_credentials() -> dict:
    if not CREDENTIALS_FILE.exists():
        return {}
    env = {}
    for line in CREDENTIALS_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.strip().startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        env[key.strip()] = value.strip()
    return env


def log(message: str) -> None:
    print(message)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def trim_log() -> None:
    if not LOG_FILE.exists() or LOG_FILE.stat().st_size <= LOG_MAX_BYTES:
        return
    lines = LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
    LOG_FILE.write_text("\n".join(lines[-LOG_KEEP_LINES:]) + "\n", encoding="utf-8")


def main() -> int:
    if not CREDENTIALS_FILE.exists():
        log(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] .push-credentials missing - cannot run")
        return 1

    creds = load_credentials()
    missing = [key for key in REQUIRED if not creds.get(key)]
    if missing:
        log("")
        log(f"======== [{time.strftime('%Y-%m-%d %H:%M:%S')}] scrape aborted ========")
        log(f".push-credentials is missing: {' '.join(missing)}")
        log("Add the missing line(s) to .push-credentials, e.g. JO_EMAIL=you@example.com")
        log("(the dashboard is multi-tenant now - JO_EMAIL picks whose leads these become.)")
        return 1

    log("")
    log(f"======== [{time.strftime('%Y-%m-%d %H:%M:%S')}] scrape start ========")

    import os
    env = {**os.environ, **creds}

    # Settings > Scraper off (or paused): do nothing that costs credits. That means
    # push.py AND the Firecrawl website-email step. Reading balances is free, so
    # the Credits tab still refreshes. If the dashboard can't be read, run as usual.
    try:
        from pilot_client import Dashboard, scraper_gate
        allowed, why = scraper_gate(Dashboard.from_creds(creds).setting("scraper"))
    except (Exception, SystemExit) as e:
        allowed, why = True, ""
        log(f"(could not read the scraper switch: {e} - running as usual)")
    if not allowed:
        log(f"{why[0].upper()}{why[1:]} - skipping this run.")
        subprocess.run([sys.executable, "-u", str(HERE / "credits.py")], cwd=str(HERE), env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log(f"======== [{time.strftime('%Y-%m-%d %H:%M:%S')}] scrape skipped (switched off) ========")
        trim_log()
        return 0

    proc = subprocess.Popen(
        [sys.executable, "-u", str(HERE / "push.py"),
         "--min-grade", "B", "--require-contact", "--prune-days", "10", "--max-probes", "25"],
        cwd=str(HERE), env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
    )
    with LOG_FILE.open("a", encoding="utf-8") as f:
        for line in proc.stdout:
            print(line, end="")
            f.write(line)
    rc = proc.wait()

    def step(label, *argv):
        log(f"---- {label} ----")
        p = subprocess.Popen(
            [sys.executable, "-u", *argv], cwd=str(HERE), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
        )
        with LOG_FILE.open("a", encoding="utf-8") as f:
            for line in p.stdout:
                print(line, end="")
                f.write(line)
        return p.wait()

    # Same order as scrape.cmd. push.py reports its own handled failures; a
    # crash it could not report gets one here. Website emails and auto-apply
    # are no-ops unless due / switched on, and their exit codes are not the
    # scrape's.
    if rc != 0:
        step("notify", str(HERE / "notify.py"), "error", f"Scrape run failed (exit {rc})",
             "push.py stopped early - see scrape.log on the PC.")
    step("grade imports", str(HERE / "grade_imports.py"))   # bulk-imported leads, so auto-apply can send A/B
    step("website emails", str(HERE / "enrich_contacts.py"))
    step("credits", str(HERE / "credits.py"))        # balances for the dashboard's Credits tab
    # Auto-apply no longer runs here: cron runs it at 11:00 and 18:00 IST with
    # --batch morning / --batch evening, so a scrape never spends the day's quota.

    log(f"======== [{time.strftime('%Y-%m-%d %H:%M:%S')}] scrape end (exit {rc}) ========")
    trim_log()
    return rc


if __name__ == "__main__":
    sys.exit(main())
