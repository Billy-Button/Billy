# Enrolled occupancy: every current Owna enrolment (attending), including children not yet started.
# Source: semantic_v2.owna_child where attending. Refresh with the SQL in ENROLLED.md.
SNAP = "2026-12-04T03:09:47+11:00"
AS_AT = "2026-12-04"
# centre: (children, booked spots a week, not-yet-started children, their spots)
E = {'Craigieburn': (107, 323.0, 5, 16.0), 'South Morang': (150, 423.0, 4, 11.0)}
# casual days booked in the last full week (Mon-Fri), current_owna_occupancy_day.casual
CAS_WEEK = "23-27 Nov"
CAS = {'South Morang': 7, 'Craigieburn': 9}
