# Conversion card: where families drop out, how long each step takes, what is waiting

Refresh each morning: run this on the Dashboard (run_sql), save the result as JSON, then from src:
python3 kpi/conv_refresh.py rows.json "<snapshot_completed_at>"

Everything follows the Dashboard's own Enrolments > Pipeline views, so the same families are followed from their enquiry month:
- c1..c4: semantic_v2.pipeline_enquiry_month by enquiry month (enquiries, tour booked, tours whose day has passed, toured, applied, enrolled, started, lost, lost after the tour, open after the tour, follow-up due and done within 2 business days, days to enrol, still converting).
- loss: semantic_v2.pipeline_loss_reason (the step a family was lost at and LineLeader's reason).
- spd: semantic_v2.pipeline_step_month (families completing each step in the month, on time, median days, median days against target).
- fc, fcm: semantic_v2.first_contact by enquiry month (enquiries, contacted, within 10 minutes, within 24 hours, median minutes), rejected records and records made after care began left out; days with 10 or more enquiry records keyed at one centre are treated as bulk entry and left out of first-contact timing (blk = how many, by month).
- me1, me2: semantic_v2.pipeline_month_end (waiting after the tour, in Pending, waiting to start, each with how many are past target; gone quiet).
- wait: semantic_v2.pipeline_waiting (families at each step now).

```sql
with pem as (select centre_key c, month m, sum(enquiries) enq, sum(tour_booked) tb, sum(tours_past) tp, sum(toured) tr, sum(form_paid) fp, sum(enrolment_complete) ec, sum(started) st, sum(lost) lost, sum(lost_after_tour) lat, sum(open_after_tour) oat, sum(follow_up_due) fud, sum(followed_up_in_time) fut, sum(enrolment_timed) et, sum(days_to_enrolment_total) dte, bool_or(still_converting) conv from semantic_v2.pipeline_enquiry_month where month>='2026-03' group by 1,2),
fb as (select f.centre_key, f.family_key, f.enquiry_month, f.first_contact_at, f.within_10_minutes, f.within_24_hours, f.minutes_to_first_contact, (f.enquired_at at time zone 'Australia/Melbourne')::date d
 from semantic_v2.first_contact f left join semantic_v2.family_stage s on s.family_key=f.family_key left join semantic_v2.family_record_flags r on r.family_key=f.family_key
 where coalesce(s.effective_status,'')<>'rejected' and not coalesce(r.recorded_after_care,false) and f.enquiry_month>='2026-03' and f.centre_key is not null),
bulk as (select centre_key, d from fb group by 1,2 having count(*) >= 10),
fc as (select fb.centre_key c, fb.enquiry_month m, count(*) n, count(fb.first_contact_at) contacted, count(*) filter (where fb.within_10_minutes) w10, count(*) filter (where fb.within_24_hours) w24, percentile_cont(0.5) within group (order by fb.minutes_to_first_contact) med
 from fb left join bulk on bulk.centre_key=fb.centre_key and bulk.d=fb.d where bulk.d is null group by 1,2),
fbk as (select fb.centre_key c, fb.enquiry_month m, count(*) n from fb join bulk on bulk.centre_key=fb.centre_key and bulk.d=fb.d group by 1,2)
select 'c1' g, c, m, '' k, enq::numeric a, tb::numeric b, tp::numeric x, tr::numeric d from pem
union all select 'c2', c, m, '', fp, ec, st, lost from pem
union all select 'c3', c, m, '', lat, oat, fud, fut from pem
union all select 'c4', c, m, '', et, dte, case when conv then 1 else 0 end, 0 from pem
union all select 'loss', centre_key, month, lost_at_step||'|'||reason, families, 0, 0, 0 from semantic_v2.pipeline_loss_reason where month>='2026-03'
union all select 'spd', centre_key, month, step, families, on_time, median_days, median_days_vs_target from semantic_v2.pipeline_step_month where month>='2026-03'
union all select 'fc', c, m, '', n, contacted, w10, w24 from fc
union all select 'fcm', c, m, '', coalesce(med,-1)::numeric, 0, 0, 0 from fc
union all select 'blk', c, m, '', n, 0, 0, 0 from fbk
union all select 'me1', centre_key, month, case when is_today then 'today' else '' end, after_tour_waiting, after_tour_past_target, pending_waiting, pending_past_target from semantic_v2.pipeline_month_end where month>='2026-03'
union all select 'me2', centre_key, month, '', waiting_to_start_waiting, waiting_to_start_past_target, gone_quiet, 0 from semantic_v2.pipeline_month_end where month>='2026-03'
union all select 'wait', centre_key, 'now', step, waiting, 0, 0, 0 from semantic_v2.pipeline_waiting
order by 1,2,3,4
```
