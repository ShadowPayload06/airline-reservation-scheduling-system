"""Curated coursework and workflow explanations. SQL is display-only."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent
TITLES = [
"Schema, roles and transactions","Nested and correlated subqueries","Joins and set operations",
"Connections and crew hierarchy","Reporting views","Procedures and flight status","Exceptions and invoices",
"ACID and the last seat","Locks and recovery","Types and specialization","Inheritance and amenities",
"Plans and indexes","JSON documents","XML e-tickets","JSON and XML exchange","Triggers and scheduling",
"Itineraries, loyalty and fares","Partitioning and parallel execution","Regional databases"]
TASKS = {n:i+1 for i,n in enumerate([1,2,3,4,5,6,7,10,11,13,14,15])}
def modules():
    return [dict(id=n,title=title,task=TASKS.get(n),owner="All" if n==1 else "A" if n in [2,3,4,5,8,9] else "B" if n in [6,7,10,11,13,14,15] else "C",
                 file=next((ROOT/"sql").glob(f"{n:02d}_*.sql")).name) for n,title in enumerate(TITLES,1)]
EXPLANATIONS = {
 "Booking":(["Lock the flight row to order concurrent requests.","Check seat labels, cabin and fare in reserve.","Insert the booking and each active seat under one reference."],
             "-- Illustrative call; arguments are placeholders.\nCALL reserve(ref, passenger, flight, cabin, seats, bags);","flight.id → booking.flight_id · booking.ref → seat.ref · one_active_seat"),
 "Payment":(["Read the amount stored on the booking.","Settle the simulation or raise a payment exception.","On approval, the payment trigger writes a notification."],
            "-- Runs inside the same transaction as reserve.\nCALL settle(ref, approved);","booking.ref → payment.ref → notice.ref · payment_notice"),
 "Flight cancellation":(["Lock the flight before changing its status.","Cancel each confirmed reservation on the affected flight.","Release seats and record refunds in one transaction."],"UPDATE flight; CALL cancel_booking(...) ","flight.id → booking.flight_id · booking.ref → refund.ref"),
 "Cancellation":(["Lock the passenger’s booking and check its status.","Release each active seat and record the cancellation.","Insert one simulated refund and notify the passenger."],
                 "-- The refund primary key permits one refund per payment.\nCALL cancel_booking(ref, passenger);","booking.ref → seat.ref · payment.ref → refund.ref · refund_notice"),
 "Scheduling":(["Write the requested flight and assignment times.","Check aircraft and crew intervals for overlap.","Record the schedule only if every assignment is valid."],
               "-- PostgreSQL rejects intersecting time ranges for one resource.\nEXCLUDE USING gist (crew_id WITH =, slot WITH &&)","flight.id → duty.flight_id · aircraft_time · crew_time · reschedule")
}
