# SQL guide

The database workflow page serves the 19 numbered scripts from a fixed catalogue. Expand the index while signed in as an authorized demo user. The browser displays SQL text. Use a local SQL client for execution.

Run setup.py once for the core schema, constraints, views, procedures and synthetic rows. It executes Module 01 before dependent objects. The extra write guard is in sql/flight_guard.sql. Run read-only Modules 02–04 after seeding. Run Modules 08 and 09 in separate connections so their BEGIN and ROLLBACK statements have their intended scope.

SQL files 10–17 extend the same database. Run Module 18 explicitly in psql under the coursework owner. Save both EXPLAIN ANALYZE plans. Inspect Workers Launched and elapsed time. The application never reads airline_bench.sales.

For Module 19, create a separate regional database and run sql/region_fixture.sql there. Grant SELECT on regional_departures to the remote role. At a local interactive psql prompt on the main database, set region_host, region_port, region_db and region_user using psql variables. Use the psql prompt command for the password and run the script from the project directory. Keep the local session private and avoid statement logging of the mapping password.

```
\prompt 'Regional password: ' region_password
\i sql/19_regions.sql
\unset region_password
```

The starter seed targets ten airports, ten accounts, ten aircraft, ten crew, ten departures and ten example reservations. Refund and event counts follow actual operations. Event history is populated by user actions. The benchmark lives in a separate schema.

## Faculty task mapping

Tasks 1 through 7 map to Modules 01 through 07, respectively. Task 8 maps to 10, Task 9 to 11, Task 10 to 13, Task 11 to 14 and Task 12 to 15. Each module has a short note and three viva questions under docs/notes/.

## Dialect and evidence

PostgreSQL PL/pgSQL handles procedures and exceptions. The project uses composite types, subtype tables, arrays and JSONB. An Oracle PL/SQL package, Oracle object type implementation or native Oracle XQuery requirement needs faculty approval for these alternatives, or a separate Oracle port. The original task sheets were unavailable beyond the supplied task mapping.

PostgreSQL uses XPath for its XML query functions. Validate exported XML with the project DTD and XSD and run the external XQuery with BaseX. Traditional table inheritance has distinct constraint semantics. The project uses a dedicated subtype table for operational integrity. FDW credentials belong in a user mapping.

- [PostgreSQL XML functions](https://www.postgresql.org/docs/current/functions-xml.html)
- [PostgreSQL table inheritance](https://www.postgresql.org/docs/current/ddl-inherit.html)
- [PostgreSQL foreign-data wrapper](https://www.postgresql.org/docs/current/postgres-fdw.html)

## Final verification

All 19 numbered scripts executed on the isolated PostgreSQL 19 cluster. Inspect docs/outputs/modules/index.json and each per-module text output. External XQuery remains separate and unverified. SQL service_dates.sql adds free aircraft and crew assignments for the Explore map, calendar and multi-leg departures.

## Named travellers and itinerary integrity

The installation also runs sql/20_travellers.sql. Existing installations use the owner upgrade in STARTUP.md. trip_contact stores the contact once. trip_leg stores ordered booking references. traveller identifies a person by trip and position, and traveller_seat relates that person to a real reserved label on the same itinerary. The following parameterized query illustrates an owner-scoped manifest.

```sql
SELECT b.ref, t.position, t.first_name, t.last_name, a.label
FROM booking AS b
JOIN traveller_seat AS a ON a.ref = b.ref
JOIN traveller AS t ON (t.trip_ref, t.position) = (a.trip_ref, a.position)
WHERE b.account_id = %s AND b.ref = %s
ORDER BY t.position;
```

journeys.settle_trip writes these records under the same savepoint as reserve and settle. Rollback removes the entire manifest for that attempt. Completed bookings retain assignments after cancellation while seat.active releases their inventory. See VIVA_GUIDE.md for the relational model, fare rule and transaction walkthrough.
