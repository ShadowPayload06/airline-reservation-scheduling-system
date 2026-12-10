# Final submission status

AIRLINE · 26CSA504 · MCA Semester 1 · Amrita Mysuru. Paths below are relative to the project folder. The live presentation example uses booking 3d9a3c8a-cbc6-4c0a-ad8b-9a7dd5b713e5. It was issued and refunded in the installed database by the demo account. Its action IDs remain queryable from Database Workflow.

| # | Faculty deliverable | File paths | Verification |
|---|---|---|---|
| 1 | Objectives | README.md; docs/AIRLINE_Project_Report.pdf | Objectives match the implemented passenger, staff and database workflows. |
| 2 | ER diagram and schema | docs/AIRLINE_Schema.pdf; docs/outputs/schema.json; sql/01_schema.sql | Read from PostgreSQL 19.0: 18 public tables, 19 foreign keys, one inheritance link. |
| 3 | SQL guide | docs/SQL_GUIDE.md; docs/notes/01.md–19.md; sql/01…19 | All 19 numbered scripts passed on a separate PostgreSQL test cluster. Raw SQL results are in docs/outputs/modules/. |
| 4 | Procedural scripts | sql/06_procedures.sql; 07_invoices.sql; 16_triggers.sql; sql/flight_guard.sql | Booking, decline, cancellation, single refund, last-seat competition, crew and aircraft conflict cases passed. |
| 5 | JSON and XML | sql/13_json.sql–15_exchange.sql; sql/ticket.dtd; sql/ticket.xsd; sql/tickets.xq; tools/xml_lab.py | PostgreSQL exchange queries, live ticket downloads, DTD, XSD and XPath checked. The external BaseX query is supplied; execution is unverified. |
| 6 | Application source | Start_Airline.bat; app.py; database.py; journeys.py; inventory.py; static/; setup.py | Live Flask/PostgreSQL passenger, account, staff and admin paths exercised on Windows. |
| 7 | Test results | tests/; docs/outputs/live-browser.json; live-integration.json; retries.json; access.json; bookings-ui.json | API, SQL and real Chrome tests passed. Browser external requests were blocked. |
| 8 | Screenshots | screenshots/live-*.png | Captured from Windows Chrome against real PostgreSQL. Showcase images use the installed example above. |
| 9 | Report and demo | docs/AIRLINE_Project_Report.pdf; docs/AIRLINE_Presentation.pdf; docs/STARTUP.md; AIRLINE_Submission.zip | Seven-page speaking guide, documented reference, Windows launcher and packaged source. See the accompanying PDF, launcher and package check logs. |

## Evidence and boundaries

- Browser checks covered Explore routes and prices, fare calendar, filtering, comparison, seat selection, Back, all three trip types, invoice exports, cancellation, workflow polling, cross-tab logout, rejected scheduling and admin reports.
- An approved request replay returned the original receipt. Two concurrent requests with the same key produced one payment. A conflict on the second leg rolled back the first leg as well.
- Driver and SQL modules use PostgreSQL 19.0 on Windows. Module 18 compared 240,000 benchmark rows. The serial plan ran in 190.873 ms and the parallel plan in 292.682 ms with four workers. Module 19 joined two rows from a separate regional database.
- Tests checked authenticated ownership, fixed role assignment on registration, session cookie flags, CSRF, escaped text, validated sort options and parameterized input. Security review covers the listed application paths.
- Screens and actions were tested at 606 CSS pixels and 1.25 device scale. Physical Windows 125% settings and independent screen-reader testing remain unverified.
- Payments and refunds are simulated. There is one passenger account per trip with a seat per traveller on each leg. Companion names and real card details are not collected.
- PL/pgSQL and PostgreSQL object-type alternatives require faculty agreement for Oracle-specific task sheets. External BaseX execution remains unverified.
- The UI uses local database fares, original artwork and installed system fonts. Windows CPython 3.12 x64 runtime wheels are included for offline pip installation. PostgreSQL itself must be installed separately.
- The existing project database was retained. Additional schedules were inserted and the documented passenger transaction created new rows. SQL benchmark and access-control fixtures live in a separate test cluster.

## Project tree

```text
AirlineProject/
  Start_Airline.bat, launcher.py, README.md
  app.py, database.py, journeys.py, inventory.py, catalog.py
  setup.py, requirements.txt, offline-wheels/
  static/          booking, trips, workflow, operations, styles, icons, map and landscape
  sql/             19 modules, schedule fixtures, XML schemas and XQuery
  tests/           Windows browser, access, transaction, lab and extracted-copy checks
  tools/           schema capture, XML lab, document builds, packaging and verification
  screenshots/     live browser captures
  docs/            three PDFs, setup, features, SQL guide and status
    notes/         one note and three viva answers per module
    outputs/       live evidence, schema and test logs
  AIRLINE_Submission.zip
  .local/, .venv/  private settings and installed runtime, excluded from archive
```

## Recovery during development

Windows pg_ctl could not create a restricted token for a new lab server. The lab ran the PostgreSQL server directly as the existing unprivileged Windows user on loopback. The frontend acceptance run also exposed navigation/render timing failures and a staff form ID shadowed by a named input. Both were corrected and the affected journeys passed on rerun. Windows denied permission to stop an older project process on 5054. The launcher now validates the backend fingerprint and uses an available loopback port. It preserves that process and reuses only the current application.

The reviewed server on this laptop is http://127.0.0.1:5055/. The Windows launcher dispatched flight search and /database-demo to the default browser. Chrome displayed the refunded itinerary, its invoice and the original stored payment in a second tab. See docs/outputs/launcher-final.txt and docs/outputs/review.json.
