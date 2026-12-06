# Enrolled occupancy: every current Owna enrolment (attending), including children not yet started.
# Source: semantic_v2.owna_child where attending. Refresh with the SQL in ENROLLED.md.
SNAP = "2026-12-07T03:07:17+11:00"
AS_AT = "2026-12-07"
# centre: (children, booked spots a week, not-yet-started children, their spots)
E = {'Craigieburn': (106, 318.0, 5, 16.0), 'South Morang': (147, 409.0, 4, 11.0)}
# casual days booked in the last full week (Mon-Fri), current_owna_occupancy_day.casual
CAS_WEEK = "30 Nov-4 Dec"
CAS = {'South Morang': 4, 'Craigieburn': 15}
