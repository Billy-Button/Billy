# Enrolled occupancy: every current Owna enrolment (attending), including children not yet started.
# Source: semantic_v2.owna_child where attending. Refresh with the SQL in ENROLLED.md.
SNAP = "2026-12-24T03:09:52+11:00"
AS_AT = "2026-12-24"
# centre: (children, booked spots a week, not-yet-started children, their spots)
E = {'Craigieburn': (107, 312.0, 16, 43.0), 'South Morang': (135, 378.0, 6, 15.0)}
# casual days booked in the last full week (Mon-Fri), current_owna_occupancy_day.casual
CAS_WEEK = "14-18 Dec"
CAS = {'South Morang': 18, 'Craigieburn': 10}
