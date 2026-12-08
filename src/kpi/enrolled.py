# Enrolled occupancy: every current Owna enrolment (attending), including children not yet started.
# Source: semantic_v2.owna_child where attending. Refresh with the SQL in ENROLLED.md.
SNAP = "2026-12-09T03:10:04+11:00"
AS_AT = "2026-12-09"
# centre: (children, booked spots a week, not-yet-started children, their spots)
E = {'Craigieburn': (114, 337.0, 12, 34.0), 'South Morang': (144, 403.0, 3, 9.0)}
# casual days booked in the last full week (Mon-Fri), current_owna_occupancy_day.casual
CAS_WEEK = "30 Nov-4 Dec"
CAS = {'South Morang': 4, 'Craigieburn': 14}
