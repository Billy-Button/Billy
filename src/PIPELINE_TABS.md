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
- Changed 12 Dec 26 (single source, Cameron): enq, ts, tc, of, pe, ec and sf (families started) now come from the Dashboard's daily step view semantic_v2.pipeline_activity_day (families who took each step on the day; bulk-keyed enquiries and rejected records left out), by day for the last 210 days and by month from Dec 25. enqb = every enquiry record by its LineLeader date (the old count): enqb less enq = enquiries keyed in bulk. pd = Owna forms received with days asked (the Yesterday spots). Daily rows are now a rolling 210 days so the pull stays under the 2,000-row limit.
- Added 12 Dec 26 (Daily brief): M rows with period 'bk YYYY-MM-DD HH:MI' = a tour, first orientation or second orientation booked in the next 60 days (LineLeader task with no outcome yet); kind 'bk|<type>|<child age bands>|<start date wanted>', n = children. No names or family codes. Period 'now': bkl = bookings beyond 60 days; tno = tours and ono = orientations whose date passed in the last 90 days with no outcome recorded.
- Added 12 Dec 26 (Sources and Occupancy next 12 weeks): period 'now' rows src|<marketing source> (n = enquiries in the last 12 weeks, x = the 12 weeks before), srm|<marketing source> (n = enquiries more than 8 weeks old since Mar 26, x = of them now enrolled), ctm|<contact type> (n = enquiries, x = enrolled, months old enough to judge); period 'fw <Monday>' rows fst, flo, fls = spots and children Owna has starting, leaving and leaving for school in each of the next 12 weeks; lsu = school leavers with no finish date.
- 12 Dec 26: tours booked (ts) and offered (of) are no longer pulled; no Billy screen uses them and it keeps the result under the 2,000-row limit (about 1,450 rows).
- Month = complete months only; dashed line = average of the last three.
- Charts: a bar above max(3 x median, median + 4) runs off the top with its number; the average still counts it. Week x-axis = Friday date under each bar, month beneath.
- First contact in 1 hour = share of the period's enquiries contacted by a person within 60 work minutes (FAST), uncontacted count as misses; target 80%; forecast = pooled share over the window. Work hours 8:30am–5:30pm Mon–Fri (assumption, to review); constants OPEN/CLOSE/CLOSED/FAST in pipeline_build.py.
- Waiting for first contact = no human contact yet AND still at New Enquiry, enquiries of the last 30 days.

## SQL A — events (daily from 1 Apr 26 to yesterday, monthly from Dec 25; the Pipeline screen uses Mar 26 on, the home Pipeline card the last 12 complete months)
```sql
with act as (select centre_key, day d, step, came_in from semantic_v2.pipeline_activity_day where came_in > 0),
j as (select centre_key, d, case step when 'new_enquiry' then 'enq' when 'tour_scheduled' then 'ts' when 'tour_completed' then 'tc' when 'offered' then 'of' when 'pending' then 'pe' when 'enrolment_complete' then 'ec' when 'started' then 'sf' end k, came_in::numeric n, 0::numeric x from act where step not in ('tour_scheduled','offered')),
enqb as (select f.centre_key, (f.enquired_at at time zone 'Australia/Melbourne')::date d, 'enqb' k, count(*)::numeric n, 0::numeric x
  from semantic_v2.first_contact f left join semantic_v2.family_stage s on s.family_key=f.family_key left join semantic_v2.family_record_flags r on r.family_key=f.family_key
  where coalesce(s.effective_status,'')<>'rejected' and not coalesce(r.recorded_after_care,false) group by 1,2),
pd as (select centre_key, submitted_on d, 'pd' k, count(*)::numeric n, coalesce(sum(requested_days),0)::numeric x from semantic_v2.owna_enrolment_submission group by 1,2),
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
u as (select centre_key,d,k,n,x from or1 union all select centre_key,d,k,n,x from wx union all select centre_key,d,k,n,x from j union all select centre_key,d,k,n,x from enqb union all select centre_key,d,k,n,x from pd union all select centre_key,d,k,n,x from st union all select centre_key,d,k,n,x from lo union all select centre_key,d,k,n,x from sl),
bkt as (select centre_key, family_key, type_label, (occurred_at at time zone 'Australia/Melbourne') at_local, occurred_at from semantic_v2.current_touchpoint
  where touchpoint_kind='task' and outcome_label is null and type_label in ('tour','first orientation','second orientation') and centre_key is not null),
bkk as (select c.family_key, count(*) kids, string_agg(distinct sr.safe_attributes->>'age_band', ', ') ages, min(sr.safe_attributes#>>'{status_details,expected_start_date}') exp_start
  from semantic_v2.current_source_record sr join semantic_v2.current_entity c on c.entity_key=sr.entity_key and c.entity_type='child' where sr.source_type='children' group by 1),
srcs as (select f.centre_key, lower(coalesce(nullif(trim(sr.safe_attributes->>'source'),''),'not recorded')) src, f.enquired_at, coalesce(s.effective_status,'') stage
  from semantic_v2.current_source_record sr join semantic_v2.current_entity e on e.entity_key=sr.entity_key and e.entity_type='family' join semantic_v2.first_contact f on f.family_key=e.entity_key
  left join semantic_v2.family_stage s on s.family_key=f.family_key left join semantic_v2.family_record_flags r on r.family_key=f.family_key
  where sr.source_type='families' and f.centre_key is not null and coalesce(s.effective_status,'')<>'rejected' and not coalesce(r.recorded_after_care,false) and f.enquired_at >= timestamptz '2026-03-01 00:00+11'),
mm as (select k, centre_key, to_char(d,'YYYY-MM') m, sum(n)::numeric v, 0::numeric x from j where d >= date '2025-12-01' group by 1,2,3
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
union all select 'bk|'||t.type_label||'|'||coalesce(b.ages,'')||'|'||coalesce(left(b.exp_start,10),''), t.centre_key, 'bk '||to_char(t.at_local,'YYYY-MM-DD HH24:MI'), coalesce(b.kids,0)::numeric, 0 from bkt t left join bkk b on b.family_key=t.family_key where t.occurred_at >= now() and t.occurred_at < now() + interval '60 days'
union all select 'bkl', centre_key, 'now', count(*)::numeric, 0 from bkt where occurred_at >= now() + interval '60 days' group by 2
union all select case when type_label='tour' then 'tno' else 'ono' end, centre_key, 'now', count(*)::numeric, 0 from bkt where occurred_at < now() and occurred_at >= now() - interval '90 days' group by 1,2
union all select 'src|'||src, centre_key, 'now', count(*) filter (where enquired_at >= now() - interval '84 days')::numeric, count(*) filter (where enquired_at < now() - interval '84 days' and enquired_at >= now() - interval '168 days')::numeric from srcs group by 1,2
union all select 'srm|'||src, centre_key, 'now', count(*) filter (where enquired_at < now() - interval '56 days')::numeric, count(*) filter (where enquired_at < now() - interval '56 days' and stage like 'enrolled%')::numeric from srcs group by 1,2
union all select 'ctm|'||source, centre_key, 'now', sum(enquiries)::numeric, sum(enrolment_complete)::numeric from semantic_v2.pipeline_enquiry_month where month >= '2026-03' and not still_converting group by 1,2
union all select 'fst', centre_key, 'fw '||date_trunc('week', active_from)::date::text, sum(booked_days_per_week)::numeric, count(*)::numeric from semantic_v2.owna_child_place where not finish_before_start and active_from >= (now() at time zone 'Australia/Melbourne')::date and active_from < (now() at time zone 'Australia/Melbourne')::date + 84 group by 2,3
union all select case when finish_kind='school_leaver' then 'fls' else 'flo' end, centre_key, 'fw '||date_trunc('week', finish_date)::date::text, sum(booked_days_per_week)::numeric, count(*)::numeric from semantic_v2.owna_child_place where on_books and finish_kind in ('withdrawal','school_leaver') and finish_date >= (now() at time zone 'Australia/Melbourne')::date and finish_date < (now() at time zone 'Australia/Melbourne')::date + 84 group by 1,2,3
union all select 'lsu', centre_key, 'now', sum(booked_days_per_week)::numeric, count(*)::numeric from semantic_v2.owna_child_place where on_books and finish_date is null and school_leaver_year = extract(year from now() + interval '300 days')::int group by 2
union all select 'wp', centre_key, 'now', sum(families-pulled)::numeric, sum(days_requested-days_booked)::numeric from semantic_v2.pipeline_committed group by 2)
select 'D' g, u.centre_key c, u.d::text p, u.k, u.n, u.x from u where u.d between (now() at time zone 'Australia/Melbourne')::date - 210 and (now() at time zone 'Australia/Melbourne')::date - 1 and u.centre_key is not null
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
