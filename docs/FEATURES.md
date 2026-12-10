# Feature trace

The current source also includes these paths. Deployment and manual validation are tracked in [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md).

| User action | Source path | PostgreSQL result |
| --- | --- | --- |
| Assign a traveller to each seat | booking.js travellerStage and saveTravellers → app.purchase → journeys.settle_trip | trip_contact, trip_leg, traveller and traveller_seat commit with payment |
| View upcoming, completed or cancelled trips | trips.js bookings → app.bookings | Owner-scoped invoices and seat assignments, with historical unnamed bookings retained |
| Edit profile or change password | main.js profile → app.profile and change_password | Personal fields or password hash updated for the active account |
| Withdraw a scheduled flight | ops.js admin → app.withdraw → database.withdraw_flight | Flight status, releases, notices and refunds commit together |
| Cancel a reservation from administration | app.cancel_reservation → database.cancel | The administrator is the journal actor and the original booking account remains the owner |
| Inspect routes, revenue and schedules | ops.js admin and operations → app.admin and operations | Read invoices, revenue, physical inventory, duty assignments and action history |

Each row follows a click from its browser control to the table and the visible result. The prefix describes the business operation. Session reads can also occur for authorization.

| Feature and click | File and function | SQL, procedure or trigger | Rows changed | Visible result |
|---|---|---|---|---|
| Read · Flights | booking.js home → app.py home / discover → inventory.py offers | SELECT airport and future flight; count active seats by cabin | None | Available route, travel date and destination prices |
| Browser · One way / Round trip / Multi-city | booking.js click, syncSearch, searchCard | Search choices stay in memory until submitted; refreshed destination hints read offers | None | One departure, reversed return or two to four independently editable legs |
| Read · Explore → airport or map pin | booking.js explore, cheapestDest → discover | Compare available quoted fares by destination using flight, aircraft and seat | None | Airport map, lowest fares and matching results |
| Read · Fare calendar → priced day | booking.js calendar → discover → offers | Search available departures and group daily minimum totals in the browser | None | Priced dates, disabled unavailable dates and updated departure |
| Read · Search flights / Sort by | booking.js form, results → app.py search | Date and route filter; quote_fare and active-seat count | None | Eligible flights sorted by weighted Best, departure, time in air or total fare; apply a departure window and maximum total |
| Browser · Compare → Compare flights | booking.js change, compare | Reuse the fetched flight rows | None | Two or three flight cards with times, duration, seats and price |
| Read · Choose seats | booking.js seats → app.py seating | SELECT flight, aircraft and active seat labels | None | Numbered seat map with occupied seats disabled |
| Browser · Select a seat / Edit seats / Back | booking.js click, popstate | Choices stay in the draft; returning to seats rereads availability | None | Valid selections survive navigation; sold seats disappear |
| Read · Review fare | booking.js review → app.py quote | quote_fare applies cabin, bag charges and group discount per leg | None | Itemized fares and a combined trip total |
| Write · Pay → Approve payment | app.py purchase → journeys.py settle_trip | Lock flights; CALL reserve for each leg, then CALL settle; capture_change and payment_notice fire | booking, seat, payment, notice, action_log, evidence | Group reference, receipt and links to both action IDs |
| Write · Pay → Decline payment | journeys.py settle_trip, observations | settle raises; rollback to savepoint; record observed state before and after | Only action_log and evidence survive | Rollback reason; requested seats stay available |
| Read · Back or retry after payment | booking.js showReceipt; journeys.py receipt | A retry with the same key takes an advisory lock and reads the saved outcome | None on replay | Same reference, action IDs and charge |
| Read · My bookings → View invoice | trips.js bookings, renderTrips, invoice → app.py bookings, ticket | invoice joins payments and refunds; ticket_xml and ticket_json check owner | None | Upcoming, completed and cancelled itineraries with timings, seats, traveller and fare; a printable receipt and two ticket formats marked Not valid for travel |
| Write · Cancel booking → Confirm cancellation | database.py cancel → cancel_booking | Lock all owned legs; mark bookings cancelled, release seats, issue unique refunds and notices | booking, seat, refund, notice, action_log, evidence | Full simulated refund for each leg |
| Read · Database Workflow / Explain this action | workflow.js refresh, draw → app.py workflow | Fixed SELECTs on action_log and evidence filtered by actor; explicit action IDs pin history | None | Current outcome, captured rows, keys, steps and illustrative SQL |
| Read · Select coursework module | workflow.js showModule → app.py module, catalog.py modules | Authorized fixed file index; no SQL execution | None | Numbered script and faculty task |
| Write · Register / My profile → Save profile | app.py auth, profile | INSERT account with a password hash or UPDATE owned display name | One account | New passenger account or saved profile |
| Session · Sign in / Sign out | main.js auth → app.py auth, current | Check the password hash and enabled account; set or clear a signed session | None in PostgreSQL | Role-appropriate navigation and workflow access |
| Write · Operations → Save aircraft / Save crew | ops.js form → app.py fleet | Upsert aircraft or crew; lock crew and check recursive supervisor chain | aircraft or crew | Saved aircraft model or reporting line |
| Write · Operations → Save schedule | ops.js form → app.py timetable → database.py schedule | Update flight and duty; reschedule, crew and aircraft ranges recheck conflicts | Valid changes affect flight, duty and audit; rejected changes retain evidence only | Saved schedule or identified resource conflict |
| Write · Admin → Save permissions | ops.js form → app.py manage | UPDATE role, enabled and workflow access on a different account | One account | Updated permissions |
| Read · Admin → Net revenue by flight | ops.js admin → app.py admin | SELECT revenue; settled payments less refunds | None | Paid count and net rupees by departure |

The bookings tabs group real itinerary rows by trip reference and compare arrival time and cancellation status. Clock times are displayed in IST. Airport names come from the airport catalogue. Only future confirmed itineraries offer cancellation.
