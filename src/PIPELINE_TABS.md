# Pipeline tabs: Yesterday · Week · Month (live from 13 Nov 26)

The Pipeline screen is built from two dashboard pulls. Run this every time Billy is built (weekday mornings and the Saturday issue):
1. Run SQL A and SQL B below on the Billy Button dashboard (run_sql). Save each result as JSON (the bare result, or the saved tool-result file).
2. python3 src/kpi/pipe_refresh.py events.json first_contact.json "<snapshot_completed_at>"
3. cd src && python3 pipeline_build.py   (prints the day's figures; must run without error)
Then build as usual: cd src && BILLY_OUT=/tmp/out python3 billy_build.py  -> /tmp/out/"261106 - Billy app - v<ISSUE>.html"
Checks: both centres have 13 weeks and the complete months; the Pipeline header reads "Week ending Fri <last Friday before the snapshot>"; screenshot #perf on each tab at 390px.

Definitions (back-tested 13 Nov 26: the five days of the week ending 6 Nov sum to the live weekly Pipeline figures for all nine rows at both centres):
- Yesterday = the last working day before the snapshot (weekend and closed days after it are added in and labelled).
- Direction = the day against last week's (Sat–Fri) total ÷ open days; level when within 0.5. No arrow on Enrolment complete, Started, Lost spots.
- A week runs Saturday to Friday (weekend enquiries count in the week that follows them). Week = 13 complete Sat–Fri weeks built from the daily events; dashed line = their average = the forecast; green line = target (TGT_W / TGT_M in pipeline_build.py).
- Tours follow the dashboard's Tours card rule: Tours Scheduled = families booking a tour, Tours Completed = families whose tour ran (view tour_giver); a family counts once in a Saturday-to-Friday week; tours ticked off after the fact (status runs) are left out of both.
- Added 12 Dec 26 for the home Pipeline card: daily kind ls = school leavers by Owna finish date (finish_kind school_leaver; Left, kind lo, is withdrawals only and never includes them); monthly kinds ls, xd (extra days), fd (fewer days), op (opening permanent spots) and cl (closing permanent spots) from owna_spot_movement, where opening + started + extra days − left − fewer days − school leavers = closing. Day changes exist by month only.
- Added 12 Dec 26, who left and why (home Pipeline card, More): daily kinds lr:<room>, lt:<time enrolled> and ly:<withdrawn reason in LineLeader for the family> for Owna withdrawals of the last 120 days (n = spots, x = children). No names; school leavers are not in it.
- Added 12 Dec 26 (restructure): daily and monthly kind o1 = families whose first orientation was completed (LineLeader task outcome, by the day it took place; the handover from enrolments to the centre); monthly cs = casual spots a week and ct = closing spots with casuals (owna_spot_movement); period 'now' rows: o1b = first orientations booked ahead, wp = applications pending today (families, spots asked) from pipeline_committed.
- Month = complete months only; dashed line = average of the last three.
- Charts: a bar above max(3 x median, median + 4) runs off the top with its number; the average still counts it. Week x-axis = Friday date under each bar, month beneath.
- First contact in 1 hour = share of the period's enquiries contacted by a person within 60 work minutes (FAST), uncontacted count as misses; target 80%; forecast = pooled share over the window. Work hours 8:30am–5:30pm Mon–Fri (assumption, to review); constants OPEN/CLOSE/CLOSED/FAST in pipeline_build.py.
- Waiting for first contact = no human contact yet AND still at New Enquiry, enquiries of the last 30 days.

## SQL A — events (daily from 1 Apr 26 to yesterday, monthly from Dec 25; the Pipeline screen uses Mar 26 on, the home Pipeline card the last 12 complete months)
```sql
with enq as (select f.centre_key, (f.enquired_at at time zone 'Australia/Melbourne')::date d, 'enq' k, count(*)::numeric n, 0::numeric x
  from semantic_v2.first_contact f left join semantic_v2.family_stage s on s.family_key=f.family_key left join semantic_v2.family_record_flags r on r.family_key=f.family_key
  where coalesce(s.effective_status,'')<>'rejected' and not coalesce(r.recorded_after_care,false) group by 1,2),
runs as (select family_key, tour_day from semantic_v2.tour_giver where status_run),
tsr as (select e.centre_key, e.family_key, (e.event_time at time zone 'Australia/Melbourne')::date d from semantic_v2.current_journey_event e where e.journey_stage='tour_scheduled'),
ts1 as (select t.centre_key, t.family_key, min(t.d) d from tsr t left join runs r on r.family_key=t.family_key and r.tour_day=t.d where r.family_key is null group by t.centre_key, t.family_key, date_trunc('week', t.d + 2)),
tc1 as (select centre_key, family_key, min(tour_day) d from semantic_v2.tour_giver where not status_run group by centre_key, family_key, date_trunc('week', tour_day + 2)),
j as (select centre_key, d, 'ts' k, count(*)::numeric n, 0::numeric x from ts1 group by 1,2
  union all select centre_key, d, 'tc', count(*)::numeric, 0::numeric from tc1 group by 1,2
  union all select centre_key, (event_time at time zone 'Australia/Melbourne')::date, 'of', count(distinct family_key)::numeric, 0::numeric from semantic_v2.current_journey_event where journey_stage='offered' group by 1,2),
pe as (select centre_key, submitted_on d, 'pe' k, count(*)::numeric n, coalesce(sum(requested_days),0)::numeric x from semantic_v2.owna_enrolment_submission group by 1,2),
ec as (select centre_key, added_on d, 'ec' k, count(*)::numeric n, 0::numeric x from semantic_v2.owna_child_pull where added_on is not null group by 1,2),
st as (select centre_key, active_from d, 'st' k, sum(booked_days_per_week)::numeric n, count(*)::numeric x from semantic_v2.owna_child_place where not finish_before_start group by 1,2),
lo as (select centre_key, finish_date d, 'lo' k, sum(booked_days_per_week)::numeric n, count(*)::numeric x from semantic_v2.owna_child_place where finish_kind='withdrawal' group by 1,2),
sl as (select centre_key, finish_date d, 'ls' k, sum(booked_days_per_week)::numeric n, count(*)::numeric x from semantic_v2.owna_child_place where finish_kind='school_leaver' group by 1,2),
wr as (select c.family_key, max(nullif(trim(sr.safe_attributes->'status_details'->>'withdrawn_reason'),'')) why from semantic_v2.current_source_record sr join semantic_v2.current_entity c on c.entity_key=sr.entity_key and c.entity_type='child' where sr.source_type='children' group by 1),
wd as (select p.centre_key, p.finish_date d, coalesce(p.room_label,'room not recorded') room, p.booked_days_per_week sp,
  case when p.active_from is null then 'start date not recorded' when p.finish_date - p.active_from < 183 then 'under 6 months' when p.finish_date - p.active_from < 365 then '6 to 12 months' else 'over a year' end ten,
  coalesce(wr.why,'not recorded') why
  from semantic_v2.owna_child_place p left join wr on wr.family_key=p.family_key where p.finish_kind='withdrawal' and p.finish_date >= (now() at time zone 'Australia/Melbourne')::date - 120),
wx as (select centre_key, d, 'lr:'||room k, sum(sp)::numeric n, count(*)::numeric x from wd group by 1,2,3
  union all select centre_key, d, 'lt:'||ten, sum(sp)::numeric, count(*)::numeric from wd group by 1,2,3
  union all select centre_key, d, 'ly:'||why, sum(sp)::numeric, count(*)::numeric from wd group by 1,2,3),
or1 as (select centre_key, (occurred_at at time zone 'Australia/Melbourne')::date d, 'o1' k, count(distinct family_key)::numeric n, 0::numeric x from semantic_v2.current_touchpoint where touchpoint_kind='task' and outcome_label='first orientation completed' and centre_key is not null group by 1,2),
u as (select centre_key,d,k,n,x from or1 union all select centre_key,d,k,n,x from wx union all select centre_key,d,k,n,x from enq union all select centre_key,d,k,n,x from j union all select centre_key,d,k,n,x from pe union all select centre_key,d,k,n,x from ec union all select centre_key,d,k,n,x from st union all select centre_key,d,k,n,x from lo union all select centre_key,d,k,n,x from sl),
mm as (select 'enq' k, centre_key, month m, enquiries::numeric v, 0::numeric x from semantic_v2.enquiry_month where not bulk_import and month>='2025-12'
union all select 'ts', centre_key, month, families_tour_booked::numeric, 0 from semantic_v2.tour_month where month>='2025-12'
union all select 'tc', centre_key, month, tours_completed::numeric, 0 from semantic_v2.tour_month where month>='2025-12'
union all select 'of', centre_key, to_char(event_time at time zone 'Australia/Melbourne','YYYY-MM'), count(distinct family_key)::numeric, 0 from semantic_v2.current_journey_event where journey_stage='offered' and event_time>=timestamptz '2025-12-01 00:00+11' group by 2,3
union all select 'pe', centre_key, to_char(submitted_on,'YYYY-MM'), count(*)::numeric, 0 from semantic_v2.owna_enrolment_submission where submitted_on>=date '2025-12-01' group by 2,3
union all select 'ec', centre_key, to_char(added_on,'YYYY-MM'), count(*)::numeric, 0 from semantic_v2.owna_child_pull where added_on>=date '2025-12-01' group by 2,3
union all select 'st', centre_key, month, new_children_spots::numeric, new_children::numeric from semantic_v2.owna_spot_movement where month>='2025-12'
union all select 'lo', centre_key, month, left_spots::numeric, left_children::numeric from semantic_v2.owna_spot_movement where month>='2025-12'
union all select 'ls', centre_key, month, graduation_spots::numeric, graduation_children::numeric from semantic_v2.owna_spot_movement where month>='2025-12'
union all select 'xd', centre_key, month, extra_days_spots::numeric, extra_days_children::numeric from semantic_v2.owna_spot_movement where month>='2025-12'
union all select 'fd', centre_key, month, fewer_days_spots::numeric, fewer_days_children::numeric from semantic_v2.owna_spot_movement where month>='2025-12'
union all select 'op', centre_key, month, opening_spots::numeric, 0 from semantic_v2.owna_spot_movement where month>='2025-12'
union all select 'cl', centre_key, month, closing_permanent_spots::numeric, 0 from semantic_v2.owna_spot_movement where month>='2025-12'
union all select 'cs', centre_key, month, casual_spots::numeric, casual_child_days::numeric from semantic_v2.owna_spot_movement where month>='2025-12'
union all select 'ct', centre_key, month, closing_spots::numeric, 0 from semantic_v2.owna_spot_movement where month>='2025-12'
union all select 'o1', centre_key, to_char(occurred_at at time zone 'Australia/Melbourne','YYYY-MM'), count(distinct family_key)::numeric, 0 from semantic_v2.current_touchpoint where touchpoint_kind='task' and outcome_label='first orientation completed' and centre_key is not null and occurred_at>=timestamptz '2025-12-01 00:00+11' group by 2,3
union all select 'o1b', centre_key, 'now', count(distinct family_key)::numeric, 0 from semantic_v2.current_touchpoint where touchpoint_kind='task' and type_label='first orientation' and outcome_label is null and centre_key is not null and occurred_at>=now() group by 2
union all select 'wp', centre_key, 'now', sum(families-pulled)::numeric, sum(days_requested-days_booked)::numeric from semantic_v2.pipeline_committed group by 2)
select 'D' g, u.centre_key c, u.d::text p, u.k, u.n, u.x from u where u.d between date '2026-04-01' and (now() at time zone 'Australia/Melbourne')::date - 1 and u.centre_key is not null
union all select 'M', mm.centre_key, mm.m, mm.k, mm.v, mm.x from mm where mm.centre_key is not null
order by 1,2,3,4
```
## SQL B — first contact
```sql
select f.centre_key c, to_char(f.enquired_at at time zone 'Australia/Melbourne','YYYY-MM-DD HH24:MI') e, to_char(f.first_contact_at at time zone 'Australia/Melbourne','YYYY-MM-DD HH24:MI') t, coalesce(s.effective_status,'') s
from semantic_v2.first_contact f left join semantic_v2.family_stage s on s.family_key=f.family_key left join semantic_v2.family_record_flags r on r.family_key=f.family_key
where f.enquired_at >= timestamptz '2025-10-01 00:00+11' and f.centre_key is not null and coalesce(s.effective_status,'')<>'rejected' and not coalesce(r.recorded_after_care,false)
order by 1,2
```
