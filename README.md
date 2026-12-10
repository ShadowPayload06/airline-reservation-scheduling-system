# AIRLINE · Airline Reservation and Scheduling System

MCA Advanced Database Management Systems project for 26CSA504, Amrita Mysuru. AIRLINE connects a local Flask application to PostgreSQL. Customers reserve named seats across an itinerary, staff schedule aircraft and crew, and administrators oversee operations and financial records.

## Launch on the prepared laptop

1. Apply the one-time owner migration in [Windows setup](docs/STARTUP.md#upgrade-the-existing-database). The runtime account on this installation cannot create tables.
2. Stop any previous AIRLINE server using Ctrl+C in its launcher console. Double-click **Start_Airline.bat** in the project folder. Leave the console open.
3. Sign in using the appropriate Customer, Staff or Administrator category. The launcher opens Flights and Database Workflow. Workflow access depends on the account's demo permission.

## Use the application

Search one-way, round-trip or multi-city itineraries for up to six travellers. Explore and the fare calendar share the same PostgreSQL inventory as search. Choose seats in each cabin, assign a name to every seat, review the itinerary and choose a simulated payment outcome. My Bookings provides the itinerary, seat assignments, refund status, printable invoice and XML/JSON tickets. My Profile supports personal details and a current-password-protected password change.

Operations manages flight schedules, crew duties and aircraft. The administration dashboard adds airport maintenance, routes, flight cancellation, reservation refunds, account permissions, occupancy, revenue and action history.

## Architecture and data

The browser loads HTML, CSS, Vanilla JavaScript and local Leaflet/GeoJSON from Flask. Same-origin JSON APIs call parameterized psycopg queries. PostgreSQL supplies authoritative fares, seat inventory, transaction locks, scheduling constraints and audit evidence. No map tiles, hosted fonts, payment gateways or internet services are required at runtime.

| Location | Responsibility |
| --- | --- |
| Start_Airline.bat, launcher.py | Start the visible localhost launcher and check database readiness |
| app.py, database.py | JSON endpoints, authentication, authorization, scheduling and refunds |
| inventory.py, journeys.py | Flight offers, fare validation, passenger assignment and atomic checkout |
| static/ | Search, Explore, cabin, checkout, My Bookings, profile, operations and workflow |
| sql/ | PostgreSQL schema, queries, views, functions, procedures, triggers and migration |
| offline-wheels/, requirements.txt | Offline Windows CPython 3.12 x64 application installation |
| docs/ | Installation, schema, coursework, implementation status and viva material |

## Academic documentation

- [Project explanation and viva guide](docs/AIRLINE_Final_Viva.pdf) and [editable source](docs/VIVA_GUIDE.md) cover architecture, ER relationships, functions, SQL, authentication, scheduling, payments, ACID and concurrency.
- [Implementation checklist](docs/IMPLEMENTATION_STATUS.md) records deployment and verification status.
- [SQL guide](docs/SQL_GUIDE.md) maps the original 19 faculty modules. The additive installation migration is [sql/20_travellers.sql](sql/20_travellers.sql).
- [Installation and recovery](docs/STARTUP.md) includes the offline commands and the existing-database upgrade.
- The existing project report, schema report, presentation, screenshots, output captures and AIRLINE_Submission.zip document the earlier build. Use this working directory for the updated application.

The final changes have source syntax checks only. Manual booking, scheduling and concurrency verification remains pending. Transactions represent academic simulations in whole INR. Individual names are available on bookings created with the traveller migration.
