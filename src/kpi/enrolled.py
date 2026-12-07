# Enrolled occupancy: every current Owna enrolment (attending), including children not yet started.
# Source: semantic_v2.owna_child where attending. Refresh with the SQL in ENROLLED.md.
SNAP = "2026-12-08T03:08:49+11:00"
AS_AT = "2026-12-08"
# centre: (children, booked spots a week, not-yet-started children, their spots)
E = {'Craigieburn': (107, 321.0, 6, 19.0), 'South Morang': (144, 403.0, 3, 9.0)}
# casual days booked in the last full week (Mon-Fri), current_owna_occupancy_day.casual
CAS_WEEK = "30 Nov-4 Dec"
CAS = {'South Morang': 4, 'Craigieburn': 15}
