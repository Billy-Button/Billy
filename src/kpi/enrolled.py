# Enrolled occupancy: every current Owna enrolment (attending), including children not yet started.
# Source: semantic_v2.owna_child where attending. Refresh with the SQL in ENROLLED.md.
SNAP = "2026-12-15T03:07:08+11:00"
AS_AT = "2026-12-15"
# centre: (children, booked spots a week, not-yet-started children, their spots)
E = {'Craigieburn': (114, 340.0, 13, 36.0), 'South Morang': (143, 399.0, 3, 9.0)}
# casual days booked in the last full week (Mon-Fri), current_owna_occupancy_day.casual
CAS_WEEK = "7-11 Dec"
CAS = {'South Morang': 14, 'Craigieburn': 9}
