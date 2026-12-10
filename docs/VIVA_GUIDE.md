# AIRLINE
## Reservation and scheduling on localhost

AIRLINE is an MCA Advanced Database Management Systems project for 26CSA504 at Amrita Mysuru. A customer selects flights and seats, identifies each traveller and submits one simulated payment decision. A staff member schedules the aircraft and crew. Administrators supervise reservations, permissions and finances. PostgreSQL decides whether competing requests can commit.

### Objectives
Keep physical seats unique across concurrent sessions. Keep bookings, passenger assignments and money movements consistent across an itinerary. Give staff immediate feedback on scheduling conflicts and give authorized users a database record that explains each outcome.

### Application architecture
The browser loads HTML, CSS, JavaScript, Leaflet and geographical boundaries from Flask. JavaScript sends JSON to same-origin /api routes. Flask validates the session, role and input, then sends parameterized queries through psycopg. PostgreSQL returns inventory, prices and transaction receipts. CSS and JavaScript render those records in the browser.

### Project directory
- Start_Airline.bat and launcher.py start a loopback server and open the booking and workflow tabs.
- app.py handles HTTP, identity, role checks and API input. database.py opens database connections and coordinates scheduling, cancellation and audit transactions.
- inventory.py reads saleable inventory. journeys.py submits an itinerary as one unit of work.
- static/ contains the interface, including the local Leaflet library and countries.geojson. sql/ contains the installation objects and coursework examples.
- docs/ contains installation instructions, the SQL guide and this explanation. offline-wheels/ supplies the pinned Windows Python packages.

> Viva question — Which component decides whether a booking succeeds? The browser records intent. Flask validates and orchestrates the request. PostgreSQL locks the flight, checks its inventory and commits the complete transaction or rolls it back.

---
## From flight search to fare review

### Search and Explore
One-way, round-trip and two-to-four-leg multi-city searches use inventory.offers. It joins flight and aircraft, counts active seats for the selected cabin, and calls quote_fare for the group. It excludes departures that have passed, cancelled flights and flights with insufficient seats. Fare calendar and Explore use the same query. Round-trip Explore pairs an outbound offer with a later reverse flight. Multi-city Explore quotes the first flight.

### Sorting
Cheapest compares the actual group quote. Best adds a ranking weight of INR 10 per traveller per scheduled minute to that quote, then uses price and flight ID to break ties. The weight changes the order only. Departure and duration sorting, time filters, maximum fare and comparison work on the matching offers.

### Seats and passenger assignment
Business occupies rows 1 and 2. Economy starts at row 3 and stops at the aircraft's stored seat_rows. Each row has seats A, B, C and D. The aircraft diagram shows booked active labels as occupied. The customer selects exactly one seat per traveller on every leg, and the traveller form can reassign those seats by name.

### The fare rule
Economy base is flight.fare multiplied by passenger count. Business doubles that base. Each extra checked bag adds INR 600 per leg, with zero to four bags. Groups of three to six receive a discount equal to the integer part of base divided by 20. All amounts are whole rupees. Adults and children use the same fare rule.

> Worked example — For a hypothetical Economy fare of INR 4,500, three travellers and one extra bag, the base is INR 13,500. The discount is INR 675 and baggage is INR 600. The payable total is INR 13,425. PostgreSQL computes each real quote from its flight record.

---
## Relational model and constraints

### Flight operations
An airport code can occur on many flights, once as origin and once as destination. Each flight has one aircraft. The duty table joins flights and crew in a many-to-many relationship. A crew member can reference another crew member as supervisor. Route reports group actual flight origins and destinations.

### Account, itinerary and traveller
An account owns zero or more bookings. Each booking UUID identifies one leg on one flight. For new checkouts, trip_contact identifies the itinerary using the first booking reference and stores one contact email. trip_leg relates every booking reference to that itinerary and preserves leg order. traveller stores one identity per itinerary and passenger position. Historical bookings retain their original records.

### Seat assignments
seat has primary key (ref, label). A partial unique index covers (flight_id, label) for active seats. traveller_seat has primary key (ref, position) and a unique (ref, label). Composite foreign keys link the assignment to the same trip's traveller, the same trip's leg, and the actual seat on that booking. One traveller can have different seats on different legs.

### Financial and audit relationships
A booking has at most one payment. A refund references that payment and can occur once. The invoice view joins bookings to paid records and optional refunds. A notice belongs to a booking. An action_log row records a transaction outcome and can have many evidence rows carrying old and new record images.

### Other integrity checks
Foreign keys require real airports, aircraft and accounts. Checks enforce different endpoints, positive fares and arrival after departure. GiST exclusion constraints prevent overlapping aircraft or crew time ranges. The sold-route guard protects aircraft and route assignments on confirmed bookings.

> Viva question — Why keep traveller_seat separate? Passenger identity belongs to the itinerary. Seat choice belongs to one passenger on one leg. The assignment table expresses both relationships without copying names and dates of birth for each flight.

---
## Checkout, isolation and recovery

### Order of writes
app.purchase validates the payload, contact, leg count and distinct seat choices. journeys.settle_trip acquires a transaction-scoped advisory lock for the account and checkout key. It checks the saved request and locks all selected flight rows in ID order. For each leg it checks chronology, quotes the current fare, calls reserve, validates ages against the local departure date and writes the contact, traveller and assignment records. It calls settle for each leg under one savepoint.

### Commit and rollback
An approved simulation inserts payment rows and triggers notices. A declined payment raises a database exception. Rolling back the savepoint removes the booking, people, assignments, active seats and payment writes together. The enclosing transaction can retain the failed action and its evidence. A repeated checkout key with the same payload returns the recorded outcome. A changed payload under that key is rejected.

### Four ACID properties in this project
- Atomicity. Every leg, named assignment and payment succeeds together.
- Consistency. Foreign keys, cabin limits, stored totals, unique seats and schedule exclusions constrain the committed state.
- Isolation. Flight row locks serialize competing sales. The active-seat index is the final check against two transactions claiming the same seat.
- Durability. The committed PostgreSQL data and write-ahead log persist independently of the Flask process. Refreshing the browser reads the stored result.

### Cancellation and refunds
Customer cancellation locks the owner's records and calls cancel_booking for the remaining confirmed legs. The procedure checks the departure cutoff, releases active seats and inserts a refund against a settled payment. An administrator can withdraw a future flight, refund its confirmed reservations and notify those accounts in one transaction. Other flights in a partially cancelled trip retain their own status.

> Viva question — Does selecting a seat reserve it? Selection is a browser draft. Two sessions may see the same free seat. Only the transaction that satisfies the locked checks and unique index commits. The other session must select again.

---
## SQL, identity and operations

### Joins, subqueries and views
sql/03_joins.sql joins flight to aircraft and left-joins active seats so empty flights still appear in an occupancy report. sql/02_subqueries.sql compares a flight with its route's average fare using a correlated subquery. The revenue view subtracts refunds from payments per flight. ticket_json and ticket_xml provide export documents for owner-scoped downloads.

~~~sql
SELECT origin, destination, COUNT(*) AS departures
FROM flight
GROUP BY origin, destination
ORDER BY origin, destination;
~~~

### Functions, procedures and triggers
quote_fare returns base, baggage, discount and total. reserve validates row labels and cabin boundaries before inserting booking and seat rows. settle records payment. cancel_booking records a refund and releases seats. duty_slot and sync_roster maintain crew intervals. Payment and refund triggers write notices. capture_change records changes from audited business tables. sql/20_travellers.sql adds a booking guard on withdrawn flights.

### Authentication and authorization
Registration stores a Werkzeug password hash. Login checks the selected category and enabled state. Flask signs the session cookie and checks a session-bound CSRF token for JSON POST requests. Protected endpoints read the current account from PostgreSQL. Booking, cancellation and ticket reads scope customer records by account ID. Profile edits whitelist personal fields. Changing a password requires the current password.

### Staff and administrator access
Staff and administrators use the existing scheduler to create and reschedule departures, select crew and maintain aircraft and crew records. The admin-only control desk shows inventory, duty rosters, routes, payments, refunds, account permissions and recent action history. Airport coordinates are editable by administrators. Workflow access is a separate account permission.

> Viva question — What enforces a scheduling conflict? PostgreSQL tests the requested time range against existing assignments. A conflicting aircraft or crew interval raises a constraint error and the scheduling transaction rolls back.

---
## Installation and viva walkthrough

### Start an existing installation
From the project root, use the owner migration command in docs/STARTUP.md before the first checkout on this version. Stop a previous AIRLINE console with Ctrl+C, then double-click Start_Airline.bat. Leave its visible console open. The launcher chooses a loopback port from 5054 through 5056 and checks PostgreSQL before opening the application.

### Install offline on a clean machine
Install Windows x64 Python 3.12 and PostgreSQL with btree_gist available. From the updated project directory create .venv, install requirements using --no-index and --find-links offline-wheels, then run setup.py only for that fresh installation. Setup creates the dedicated database and runtime login, installs the schema and prepares sample schedules. Keep the project-local connection settings and signing key private.

### Suggested demonstration
1. Use a passenger account to search a scheduled route. Switch between Best and Cheapest, then compare results or open the local map.
2. Select a seat for each traveller and leg. Enter dates of birth that match the selected categories. Review baggage, passenger names, seat labels and the database quote.
3. Approve a simulated payment. Open My Bookings, check the invoice and passenger assignments, and show the workflow evidence if the account has permission.
4. Demonstrate rollback using a separate checkout with Decline selected. Use an eligible booking to demonstrate a simulated refund.
5. Use Staff Operations to show the schedule and duty editor. Use an Administrator account to show occupancy, net revenue, the reservation ledger and action history.

### Scope and verification
Payments, refunds and tickets are academic simulations. Selection does not create a temporary seat hold. Children aged under two are outside the supported booking categories. Historical bookings can lack names. Cancelled schedules retain aircraft and duty intervals for audit and can continue to block overlapping assignments. Geographical detail is limited to the bundled boundaries and airport records.

The final implementation received source syntax checks. Browser workflows, multi-user contention, migration on the prepared machine, rendering on the user's browser and complete booking/refund scenarios require manual verification. See docs/IMPLEMENTATION_STATUS.md for the latest deployment status. Earlier reports, screenshots and the existing ZIP describe the earlier build.
