# Enrolled occupancy: every current Owna enrolment (attending), including children not yet started.
# Source: semantic_v2.owna_child where attending. Refresh with the SQL in ENROLLED.md.
SNAP = "2026-12-30T03:09:38+11:00"
AS_AT = "2026-12-30"
# centre: (children, booked spots a week, not-yet-started children, their spots)
E = {'Craigieburn': (104, 308.0, 16, 43.0), 'South Morang': (129, 359.0, 6, 15.0)}
# casual days booked in the last full week (Mon-Fri), current_owna_occupancy_day.casual
CAS_WEEK = "21-25 Dec"
CAS = {'South Morang': 12, 'Craigieburn': 7}
