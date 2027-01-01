# Enrolled occupancy: every current Owna enrolment (attending), including children not yet started.
# Source: semantic_v2.owna_child where attending. Refresh with the SQL in ENROLLED.md.
SNAP = "2027-01-02T03:07:07+11:00"
AS_AT = "2027-01-02"
# centre: (children, booked spots a week, not-yet-started children, their spots)
E = {'Craigieburn': (104, 308.0, 16, 43.0), 'South Morang': (125, 348.0, 6, 15.0)}
# casual days booked in the last full week (Mon-Fri), current_owna_occupancy_day.casual
CAS_WEEK = "28 Dec-1 Jan"
CAS = {'South Morang': 4, 'Craigieburn': 4}
