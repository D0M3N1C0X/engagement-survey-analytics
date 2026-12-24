# Security

**engagement-survey-analytics** is a portfolio project: an analysis of a **synthetic** engagement survey, with a report, a workbook and a browser tool.
It holds no real personal data and runs no service.

## Reporting a problem

Please report it privately, not as a public issue:
**[Report a vulnerability](https://github.com/D0M3N1C0X/engagement-survey-analytics/security/advisories/new)** (the *Security* tab).
Say what you ran and what happened. It is maintained by one person: expect an answer within a week.

## What it is built to withstand

- **The browser tool keeps your file on your machine.** It runs in the page: a file you load is read in your browser and sent nowhere; the page fetches only its own files from the same site, and a content security policy enforces it. A saved working file is encrypted with your password (AES-GCM).
- **Answers stay apart from the staff list.** If another HR tool of the site keeps a staff list on the device, this page reads only its date and the number of people. It carries `web/shelf/peek.js`, which cannot open the list, and it never adds answers to it. A test in `tests/test_web.py` holds this.
- **The pipeline reads only its own files** and the official sources named in the docs, with the date they were read.
- **The pipeline needs only Python's standard library**; the workbook's two tools are pinned, and every output is
  rebuilt and compared in CI, so a change shows up as a changed file. CodeQL scans the code and the workflows on every change; Dependabot raises security fixes.

## What it does not try to do

- It is not a product to deploy for real employee data without a review of your own: the method is the point.
- It gives no legal, payroll or tax advice.
