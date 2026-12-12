"""New home screen (architecture v0.4). Run after billy_build.py: python3 home_build.py <built.html> <out.html>.
Replaces the home tiles with Yesterday, Enquiries, Pipeline, Occupancy, Wages and To fix; the detail screens stay as built."""
import sys, re, json, datetime as dt, pathlib
from collections import defaultdict
SRC = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(SRC)); sys.path.insert(0, str(SRC/'kpi'))
import wages_build as WB, pipe as P, enrolled as EN, pending_followup as PFm
FEED = json.load(open(SRC/'kpi/model_feed.json'))
built = open(sys.argv[1]).read()
CSS = re.search(r'<style[^>]*>(.*?)</style>', built, re.S).group(1)
INK, EARTH, SAGE, YEL, SKY, GREY = "#2b2622", "#A45823", "#6E8B57", "#FDC546", "#5E80A0", "#9b948c"
CEN = [("sm", "South Morang", 108), ("cb", "Craigieburn", 174)]
# ---------- events
EV = defaultdict(lambda: [0.0, 0.0])
for c, d, k, n, x in P.D:
    e = EV[(c, dt.date.fromisoformat(d), k)]; e[0] += n; e[1] += x
DAY = max(dt.date.fromisoformat(d) for _, d, *r in P.D)
while DAY.weekday() > 4: DAY -= dt.timedelta(1)
WK = [DAY - dt.timedelta(DAY.weekday()) + dt.timedelta(i) for i in range(DAY.weekday() + 1)]
def ev(c, days, k, j=0): return sum(EV[(c, d, k)][j] for d in days)
# ---------- yesterday
def yday(c):
    pe_f, pe_s = ev(c, [DAY], 'pe'), ev(c, [DAY], 'pd', 1)
    st_s, st_c = ev(c, [DAY], 'st'), ev(c, [DAY], 'st', 1)
    lo_s, lo_c = ev(c, [DAY], 'lo'), ev(c, [DAY], 'lo', 1)
    wk = ev(c, WK, 'pd', 1) + ev(c, WK, 'st') - ev(c, WK, 'lo')
    return dict(pe=(pe_f, pe_s), st=(st_c, st_s), lo=(lo_c, lo_s), net=pe_s + st_s - lo_s, wk=wk,
                enq=ev(c, [DAY], 'enq'), tc=ev(c, [DAY], 'tc'), ts=ev(c, [DAY], 'ts'), of=ev(c, [DAY], 'of'))
Yd = {k: yday(n) for k, n, _ in CEN}
def verdict(net, gains, losses):
    if gains == 0 and losses == 0: return "Quiet day", "#8a837b"
    if net > 0 and losses == 0: return "Good day", SAGE
    if net >= 0: return "Mixed day", "#b07d10"
    return "Tough day", "#a33a2a"
TODAY = dt.datetime.fromisoformat(P.SNAP).date()
BKT = {"tour": ("Tour", 0), "first orientation": ("First orientation", 1), "second orientation": ("Second orientation", 2)}
def bookings(name):
    """Tours and orientations booked ahead (LineLeader tasks with no outcome yet). No names: time, type, children and the start date wanted."""
    out = []
    for c, p_, k, n, x in P.M:
        if c != name or not p_.startswith("bk "): continue
        _, typ, ages, exp = k.split("|"); out.append((dt.datetime.fromisoformat(p_[3:]), typ, int(n), ages, exp))
    return sorted(out)
def who(n, ages, exp, when):
    a = [x.strip().replace("under_1", "under 1") for x in ages.split(",") if x.strip()]
    kid = "child details not recorded" if not n else (f'{n} child{"" if n == 1 else "ren"}' + (f', age{"" if len(a) == 1 else "s"} ' + (" and ".join(a) if len(a) < 3 else ", ".join(a)) if a else ""))
    st = ""
    if exp and exp >= "2026-01-01":
        e = dt.date.fromisoformat(exp); st = f' · start wanted {e.day} {e:%b}' + (" (passed)" if e < when.date() else "")
    return kid + st
def odd(w, n, exp):
    """What looks wrong in a booking record: returns a list of short reasons."""
    r = []
    if w.hour < 8 or w.hour >= 18: r.append("time outside opening hours")
    if not n: r.append("no child details")
    elif n > 4: r.append(f"{n} children on the record")
    if exp and (exp < "2026-01-01" or dt.date.fromisoformat(exp) < w.date()): r.append("start date wanted has passed")
    return r
def odd_counts(name):
    B = bookings(name)
    return (sum(1 for w, t, n, a, e in B if [x for x in odd(w, n, e) if not x.startswith("start date")]), sum(1 for w, t, n, a, e in B if any(x.startswith("start date") for x in odd(w, n, e))))
def mini(v, signed=False, col=None, W=120, H=20):
    n = len(v); hi = max(max(v), 1); lo = min(min(v), 0); bw = W / n
    Y = lambda x: 2 + (H - 4) * (hi - x) / (hi - lo)
    g = "".join(f'<rect x="{i*bw+bw*.15:.1f}" y="{min(Y(x), Y(0)):.1f}" width="{bw*.7:.1f}" height="{max(abs(Y(x)-Y(0)), 1):.1f}" rx="1.5" fill="{(SAGE if x > 0 else RED) if signed else (col or SAGE)}" opacity="{1 if i == n-1 else .5}"/>' for i, x in enumerate(v) if x)
    g += f'<line x1="0" y1="{Y(0):.1f}" x2="{W}" y2="{Y(0):.1f}" stroke="{INK}" stroke-width=".6" opacity=".35"/>'
    return f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" class="mk-mini">{g}</svg>'
PT_JS = "var c=this.closest('.mk-card'),g=this.parentNode.getAttribute('data-g'),v=this.getAttribute('data-v');c.querySelectorAll('.mk-pt[data-g='+g+'] button').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-v')===v)});c.querySelectorAll('.mk-pv[data-g='+g+']').forEach(function(p){p.hidden=p.getAttribute('data-v')!==v})"
def plural(n, w): return f'{n:g} {w}' + ("" if n == 1 else "s")
def brief_card():
    body = ""; ex = ""
    days_in = min(DAY.weekday() + 1, 5)
    usual = lambda name, k, j=0: sum(wk_tot(name, k, THISMON - dt.timedelta(7 * i), j) for i in range(1, 13)) / 12
    for k, name, _ in CEN:
        y = lambda code, j=0: ev(name, [DAY], code, j)
        net_y = y("st") - y("lo") - y("ls")
        status = (f'<b>{DAY:%a} {DAY.day} {DAY:%b}:</b> {plural(y("enq"), "enquiry").replace("enquirys", "enquiries")}, {y("tc"):g} toured, {plural(y("pe"), "application")}, {y("ec"):g} enrolled. '
                  f'Net <b>{sgn(net_y) if net_y else "0"} spots</b>.')
        # coming up: the next 5 working days as an agenda, then a week-by-week snapshot
        B = bookings(name); W5 = []; d_ = TODAY + dt.timedelta(1)
        while len(W5) < 5:
            if d_.weekday() < 5: W5.append(d_)
            d_ += dt.timedelta(1)
        in5 = [x for x in B if W5[0] <= x[0].date() <= W5[-1]]
        c5 = [sum(1 for x in in5 if x[1] == typ) for typ in BKT]
        up = (f'<div class="mk-status">Next 5 working days: <b>{plural(c5[0], "tour")}</b>, <b>{plural(c5[1], "first orientation")}</b>, {plural(c5[2], "second orientation")}.</div>')
        cal = ""
        for i, dd in enumerate(W5):
            evs = [x for x in B if x[0].date() == dd]; items = ""
            for w, typ, n, ages, exp in evs:
                o = odd(w, n, exp)
                items += (f'<div class="mk-ev t{BKT[typ][1]}"><div class="mk-et">{w:%-I:%M}<small>{"am" if w.hour < 12 else "pm"}</small></div>'
                          f'<div class="mk-ed"><b>{BKT[typ][0]}</b><span>{who(n, ages, exp, w)}</span>' + (f'<em>⚠️ Check in LineLeader: {", ".join(o)}</em>' if o else "") + '</div></div>')
            cal += (f'<div class="mk-cal{" first" if i == 0 else ""}"><div class="mk-cd"><span>{dd:%a}</span><b>{dd.day}</b><span>{dd:%b}</span></div>'
                    f'<div class="mk-ce">{items or "<div class=mk-nil>No bookings</div>"}</div></div>')
        leg = ('<div class="mk-leg sq"><span><i style="background:#6E8B57"></i>Tour</span><span><i style="background:#d9a400"></i>First orientation</span><span><i style="background:#A45823"></i>Second orientation</span></div>')
        # beyond the 5 days: bookings by week
        after = [x for x in B if x[0].date() > W5[-1]]; beyond = MSP.get((name, "now", "bkl"), (0, 0))[0]
        snap = ""
        if after or beyond:
            w0 = W5[-1] + dt.timedelta(1); w0 += dt.timedelta((7 - w0.weekday()) % 7)      # the Monday after the 5 days
            lastw = max((x[0].date() for x in after), default=w0); nw = max(((lastw - w0).days // 7) + 1, 1); nw = min(nw, 8)
            cnt = [[0, 0, 0] for _ in range(nw)]; early = [0, 0, 0]
            for w, typ, *_ in after:
                i = (w.date() - w0).days // 7
                if i < 0: early[BKT[typ][1]] += 1
                elif i < nw: cnt[i][BKT[typ][1]] += 1
            Wd, H, L, T, Bm = 340, 96, 4, 14, 26; cols = nw + (1 if beyond else 0); bw = (Wd - 2 * L) / max(cols, 4); hi = max([sum(c) for c in cnt] + [beyond, 1])
            COL = ["#6E8B57", "#d9a400", "#A45823"]; g = f'<line x1="{L}" y1="{H-Bm}" x2="{Wd-L}" y2="{H-Bm}" stroke="{INK}" stroke-width=".8" opacity=".3"/>'
            for i, c in enumerate(cnt):
                x = L + i * bw + bw * .18; yy = H - Bm; ws = w0 + dt.timedelta(7 * i)
                for j in range(3):
                    hgt = (H - T - Bm) * c[j] / hi
                    if c[j]: g += f'<rect x="{x:.1f}" y="{yy-hgt:.1f}" width="{bw*.64:.1f}" height="{hgt:.1f}" fill="{COL[j]}"/>'; yy -= hgt
                if sum(c): g += f'<text x="{x+bw*.32:.1f}" y="{yy-3:.1f}" font-size="10" font-weight="800" text-anchor="middle" fill="{INK}">{sum(c)}</text>'
                g += f'<text x="{x+bw*.32:.1f}" y="{H-13}" font-size="8.5" text-anchor="middle" fill="{INK}" opacity=".7">{ws.day} {ws:%b}</text>'
            if beyond:
                x = L + nw * bw + bw * .18; hgt = (H - T - Bm) * beyond / hi
                g += (f'<rect x="{x:.1f}" y="{H-Bm-hgt:.1f}" width="{bw*.64:.1f}" height="{hgt:.1f}" fill="{INK}" opacity=".25"/><text x="{x+bw*.32:.1f}" y="{H-Bm-hgt-3:.1f}" font-size="10" font-weight="800" text-anchor="middle" fill="{INK}">{beyond:g}</text>'
                      f'<text x="{x+bw*.32:.1f}" y="{H-13}" font-size="8.5" text-anchor="middle" fill="{INK}" opacity=".7">later</text>')
            g += f'<text x="{L}" y="{H-2}" font-size="8.5" fill="{INK}" opacity=".5">week starting</text>'
            tot = len(after) + beyond
            snap = (f'<div class="mk-sublbl">Beyond the next 5 working days: {plural(tot, "booking")} by week</div><svg viewBox="0 0 {Wd} {H}" class="mk-svg">{g}</svg>'
                    + (f'<p class="mk-foot">{sum(early)} more fall in the days before the first week shown.</p>' if sum(early) else ""))
        else:
            snap = '<p class="mk-foot">Nothing booked beyond these five days.</p>'
        ho = wk_tot(name, "o1", THISMON); hol = wk_tot(name, "o1", LASTMON)
        lst = snap + leg + up + cal; hand = f'<p class="mk-wait"><b>Handed to the centre:</b> {plural(ho, "family").replace("familys", "families")} completed a first orientation this week ({hol:g} last week). From there the centre owns the family.</p>'
        # day, week and trend
        D10 = []; d_ = DAY
        while len(D10) < 10:
            if d_.weekday() < 5: D10.append(d_)
            d_ -= dt.timedelta(1)
        D10 = D10[::-1]
        rows = ""
        for code, lab, j, lower in (("enq", "Enquiries", 0, False), ("tc", "Toured", 0, False), ("pe", "Applications", 0, False), ("ec", "Enrolled", 0, False), ("o1", "First orientations", 0, False),
                                    ("st", "Started (spots)", 0, False), ("lo", "Left (spots)", 0, True), ("ls", "Left for school (spots)", 0, True)):
            wk = wk_tot(name, code, THISMON, j); u = usual(name, code, j); exp_ = u * days_in / 5
            cls = "lvl" if abs(wk - exp_) <= 0.5 else ("up" if (wk > exp_) != lower else "dn")
            arr = "●" if cls == "lvl" else ("▲" if wk > exp_ else "▼")
            rows += f'<tr><td>{lab}</td><td>{mini([ev(name, [d_], code, j) for d_ in D10], col=RED if lower else SAGE, W=76)}</td><td>{y(code, j):g}</td><td><b>{wk:g}</b></td><td>{u:.1f}</td><td class="mk-tr {cls}">{arr}</td></tr>'
        nw = wk_tot(name, "st", THISMON) - wk_tot(name, "lo", THISMON) - wk_tot(name, "ls", THISMON); nu = usual(name, "st") - usual(name, "lo") - usual(name, "ls"); ne = nu * days_in / 5
        ncls = "lvl" if abs(nw - ne) <= 0.5 else "up" if nw > ne else "dn"
        netd = [ev(name, [d_], "st") - ev(name, [d_], "lo") - ev(name, [d_], "ls") for d_ in D10]
        rows += f'<tr class="tot"><td>Net movement (spots)</td><td>{mini(netd, True, W=76)}</td><td>{sgn(net_y) if net_y else "0"}</td><td>{sgn(nw) if nw else "0"}</td><td>{sgn(nu, ".1f")}</td><td class="mk-tr {ncls}">{"●" if ncls == "lvl" else "▲" if ncls == "up" else "▼"}</td></tr>'
        tbl = (f'<table class="mk-t mk-dwt"><tr><th></th><th>10 days</th><th>{DAY:%a}</th><th>Week so far</th><th>Usual week</th><th></th></tr>{rows}</table>')
        body += (f'<div class="mk-c {k}"><div class="mk-row"><div class="mk-status">{status}</div>' + tabs([("u", "Coming up"), ("t", "Trend")], "d")
                 + panes([("u", lst), ("t", tbl + hand)], "", "d") + '</div></div>')
        ex += f'<div class="mk-c {k}">' + notes(['<b>Coming up</b> shows every tour and orientation booked in LineLeader for the next 5 working days. Each booking shows the children’s ages and the start date the family asked for. The chart above it counts the bookings beyond those 5 days, by the week they fall in.',
                                                  'Billy holds no family or child names: it prompts, and the specifics are in LineLeader.',
                                                  f'The small bars beside each row are the last 10 working days, {D10[0].day} {D10[0]:%b} to {D10[-1].day} {D10[-1]:%b}, with the latest day solid.', '⚠️ marks a booking whose LineLeader record looks wrong. These are counted in Data fixes for Kirsty to fix.',
                                                  f'<b>Week so far</b> is Monday to {DAY:%A}. <b>Usual week</b> is the average of the 12 weeks before it. The arrow compares the week so far with the usual pace for {days_in} of 5 days.',
                                                  'Net movement is Started less Left less Left for school, in spots.',
                                                  'A quiet day can be a day the office did not enter records, not a day nothing happened.']) + '</div>'
    return card("Daily brief", f"Figures to {DAY:%a} {DAY.day} {DAY:%b} · bookings as at {TODAY:%a} {TODAY.day} {TODAY:%b}", body, expand=ex)
# ---------- occupancy
CL = {"sm": [76.8, 75.8, 79.1, 79.4], "cb": [33.4, 32.7, 33.3, 34.7]}   # closing week Jul–Oct 26, certified
def occ_svg(k, name, places, big):
    fc = FEED["centres"][name]["monthly_closing"]; bc = fc["occupancy_pct"]["base_case"]
    f_ = fc["occupancy_incl_sessional_pct"]["forecast"]; t_ = fc["occupancy_incl_sessional_pct"]["target"]
    now = 100 * (EN.E[name][1] + EN.CAS[name]) / (places * 5)
    labs = ["Jul", "Aug", "Sep", "Oct", "Today"] + FEED["months"][1:]
    act = CL[k] + [now]; n = len(labs)
    W, H, L, R, T, B = 340, (170 if big else 120), 26, 30, 14, 18
    allv = act + bc + f_ + t_; lo = max(0, min(allv) - 8); hi = max(allv) + 6
    X = lambda i: L + (W - L - R) * i / (n - 1); Yv = lambda v: T + (H - T - B) * (1 - (v - lo) / (hi - lo))
    def path(pts, col, w=2.2, dash=""):
        d = " ".join(f"{'M' if j==0 else 'L'}{X(i):.1f},{Yv(v):.1f}" for j, (i, v) in enumerate(pts))
        return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" {dash} stroke-linejoin="round"/>'
    i0 = 4
    g = f'<rect x="{X(i0):.1f}" y="{T}" width="{W-R-X(i0):.1f}" height="{H-T-B}" fill="{INK}" opacity=".035"/>'
    for v in range(int(lo // 10 * 10 + 10), int(hi), 10):
        g += f'<line x1="{L}" x2="{W-R}" y1="{Yv(v):.1f}" y2="{Yv(v):.1f}" stroke="{INK}" opacity=".08"/><text x="{L-4}" y="{Yv(v)+3:.1f}" font-size="8" text-anchor="end" fill="{INK}" opacity=".5">{v}%</text>'
    fut = list(range(i0 + 1, n))
    g += path([(i0, now)] + [(i, t_[i - i0]) for i in fut], SAGE, 2, 'stroke-dasharray="4 3"')
    g += path([(i0, now)] + [(i, f_[i - i0]) for i in fut], "#d9a400", 2, 'stroke-dasharray="4 3"')
    g += path([(i0, now)] + [(i, bc[i - i0]) for i in fut], EARTH, 2.2)
    g += path([(i, v) for i, v in enumerate(act)], INK, 2.6)
    g += f'<circle cx="{X(i0):.1f}" cy="{Yv(now):.1f}" r="3.5" fill="{INK}"/><text x="{X(i0):.1f}" y="{Yv(now)-7:.1f}" font-size="10" font-weight="800" text-anchor="middle" fill="{INK}">{now:.1f}</text>'
    for v, col in ((t_[-1], "#4d6b3c"), (f_[-1], "#9a7300"), (bc[-1], EARTH)):
        g += f'<text x="{X(n-1)+3:.1f}" y="{Yv(v)+3:.1f}" font-size="9" font-weight="800" fill="{col}">{v:.0f}</text>'
    jan = labs.index("Jan"); g += f'<text x="{X(jan):.1f}" y="{Yv(bc[jan-i0])+12:.1f}" font-size="8.5" text-anchor="middle" fill="{EARTH}">{bc[jan-i0]:.0f}</text>'
    for i, lab in enumerate(labs):
        if big or lab in ("Jul", "Today", "Jan", "Jun"):
            g += f'<text x="{X(i):.1f}" y="{H-4}" font-size="8.5" text-anchor="middle" fill="{INK}" opacity=".7" font-weight="{800 if lab=="Today" else 500}">{lab}</text>'
    return f'<svg viewBox="0 0 {W} {H}" class="mk-svg">{g}</svg>', now, bc, f_, t_
# ---------- pipeline
def wk_tot(c, k, monday, j=0): return sum(ev(c, [monday + dt.timedelta(i)], k, j) for i in range(7))
LASTMON = DAY - dt.timedelta(DAY.weekday() + 7)
THISMON = LASTMON + dt.timedelta(7)
SOFAR = f"{THISMON:%a} {THISMON.day}–{DAY:%a} {DAY.day} {DAY:%b}" if DAY > THISMON else f"{THISMON:%a} {THISMON.day} {THISMON:%b}"
ROWS = [("enq", "Enquiries", 0), ("tc", "Tours completed", 0), ("pe", "Pending (forms in)", 0), ("st", "Started (spots)", 0), ("lo", "Left (spots)", 0), ("ls", "Left for school (spots)", 0)]
def word(v, avg, lower=False):
    if avg == 0: return "steady", "lvl"
    r = v / avg
    up = r >= 1.15; dn = r <= 0.85
    if lower: return ("fewer than usual", "up") if dn else ("more than usual", "dn") if up else ("about usual", "lvl")
    return ("building", "up") if up else ("declining", "dn") if dn else ("steady", "lvl")
RED = "#a33a2a"
import occ as OC
MSP = {(c, p_, k): (n, x) for c, p_, k, n, x in P.M}
PROWS = [("enq", "Enquiries"), ("tc", "Toured"), ("pe", "Applications"), ("ec", "Enrolled"), ("o1", "Orientations"), ("st", "Started (spots)")]
def sgn(x, f="g"): return ("+" if x > 0.0001 else "−" if x < -0.0001 else "") + format(abs(x), f)
def trend(v, avg, tol=0.5): return "better than" if v > avg + tol else "worse than" if v < avg - tol else "in line with"
def kids(n): return f'{n:g} child{"" if n == 1 else "ren"}'
def notes(items, title="Notes"): return f'<div class="mk-notes"><div class="mk-sublbl">{title}</div><ul class="mk-ul">' + ''.join(f'<li>{i}</li>' for i in items) + '</ul></div>'
def spark(v, line, col, labs=None, W=160, H=26, solid=None, pale=()):
    """Bars for a list of values (one solid) with a dashed average line; goes below zero when any value does."""
    if labs: H += 11
    L, R, T, B = 4, 4, 3, (14 if labs else 3); n = len(v); bw = (W - L - R) / n
    solid = n - 1 if solid is None else solid
    hi = max(max(v), max(line), 1) * 1.15; lo = min(min(v), min(line), 0) * 1.15
    if lo < 0: lo = min(lo, -1)
    Y = lambda x: T + (H - T - B) * (hi - x) / (hi - lo)
    g = f'<line x1="{L}" y1="{Y(0):.1f}" x2="{W-R}" y2="{Y(0):.1f}" stroke="{INK}" stroke-width=".8" opacity=".45"/>' if lo < 0 else ""
    for i, x in enumerate(v):
        if not x: continue
        y0, y1 = sorted((Y(x), Y(0)))
        g += f'<rect x="{L+i*bw+bw*.15:.1f}" y="{y0:.1f}" width="{bw*.7:.1f}" height="{max(y1-y0,1):.1f}" rx="2" fill="{col if col else (SAGE if x > 0 else RED)}" opacity="{.2 if i in pale else 1 if i == solid else .55}"/>'
    d = " ".join(f"{'M' if i==0 else 'L'}{L+i*bw+bw/2:.1f},{Y(r):.1f}" for i, r in enumerate(line))
    g += f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.4" stroke-dasharray="3 2.5" opacity=".75"/>'
    if labs:
        for i, anc in ((0, "start"), (n // 2, "middle"), (n - 1, "end")):
            x = L if i == 0 else W - R if i == n - 1 else L + i * bw + bw / 2
            g += f'<text x="{x:.1f}" y="{H-2}" font-size="8.5" text-anchor="{anc}" fill="{INK}" opacity="{.9 if i == n-1 else .55}" font-weight="{700 if i == n-1 else 500}">{labs[i]}</text>'
    return f'<svg viewBox="0 0 {W} {H}" class="mk-svg">{g}</svg>'
def prow(lab, v, line, avg, lower=False, signed=False, col=None, labs=None):
    last = v[-1]
    if signed: cls = "up" if last > avg + 0.5 else "dn" if last < avg - 0.5 else "lvl"; arr = "▲" if cls == "up" else "▼" if cls == "dn" else "●"
    else:
        _, cls = word(last, avg, lower)
        arr = ("▼" if cls == "up" else "▲" if cls == "dn" else "●") if lower else ("▲" if cls == "up" else "▼" if cls == "dn" else "●")
    f = sgn if signed else (lambda x, ff="g": format(x, ff))
    return f'<tr><td>{lab}<div class="mk-spark">{spark(v, line, None if signed else col, labs)}</div></td><td><b>{f(last)}</b></td><td>{f(avg, ".1f")}</td><td class="mk-tr {cls}">{arr}</td></tr>'
def lvl(lab, spots, places, small=""): return f'<tr class="mk-lvl"><td>{lab}{" <small>"+small+"</small>" if small else ""}</td><td colspan="3"><b>{spots:.0f}</b> · {100*spots/(places*5):.1f}%</td></tr>'
def nolvl(lab): return f'<tr class="mk-lvl"><td>{lab}<div class="mk-none">by month only</div></td><td colspan="3">–</td></tr>'
def wlabs(wks): return [f"{(w_ + dt.timedelta(6)).day} {(w_ + dt.timedelta(6)):%b}" for w_ in wks]
def months12(name):
    cur = f"{DAY:%Y-%m}"
    return sorted({p_ for (c, p_, kk) in MSP if c == name and kk == "cl" and p_ < cur})[-12:]
def mget(name): return lambda m, kk, j=0: MSP.get((name, m, kk), (0, 0))[j] or 0
def mlabs(ms): return [f"{dt.date.fromisoformat(x + '-01'):%b %y}" for x in ms]
TBL = lambda first, col, rows: f'<table class="mk-t"><tr><th>{first}</th><th>{col}</th><th>Avg</th><th></th></tr>{rows}</table>'

# ---------- pipeline: families from enquiry to first day
def waiting(name):
    wp = MSP.get((name, "now", "wp"), (0, 0)); ob = MSP.get((name, "now", "o1b"), (0, 0))[0]; _, _, nn, ns = EN.E[name]
    return (f'<p class="mk-wait"><b>Waiting now:</b> {wp[0]:g} application{"" if wp[0] == 1 else "s"} pending · {nn:g} enrolled, not started ({ns:g} spots) · '
            f'{ob:g} first orientation{"" if ob == 1 else "s"} booked</p>')
PDEF = ['<b>Enquiries</b>: new families in LineLeader, counted as the Dashboard counts them; enquiries keyed in bulk are left out. <b>Toured</b>: families whose tour ran.',
        '<b>Applications</b>: families whose Owna enrolment form came in. <b>Enrolled</b>: families pulled into Owna, where the $50 is charged.',
        '<b>Orientations</b>: families whose first orientation was completed in LineLeader, the handover from enrolments to the centre.',
        '<b>Started</b>: booked days a week of children whose first day fell in the period.',
        '<b>Waiting now</b> is today’s position: applications not yet enrolled, children enrolled with a start date ahead, and first orientations booked.']
def pipe_week(name):
    rows = ""; S = {}
    for code, lab in PROWS:
        wks, v, roll = wseries(name, code); S[code] = v
        rows += prow(lab, v, roll, sum(v[:-1]) / 12, col=SAGE, labs=wlabs(wks))
    we = LASTMON + dt.timedelta(6); a = sum(S["st"][:-1]) / 12
    head = f'Started: <b>{S["st"][-1]:g} spots</b> last week, {trend(S["st"][-1], a)} the 12-week average of {a:.1f} a week.'
    return head, TBL(f'Week to {we.day} {we:%b}', 'Week', rows), notes(PDEF + ['Each row shows the last week and the 12 weeks before it. Avg and the dashed line are the 12-week average.'])
def pipe_month(name):
    ms = months12(name); g = mget(name); rows = ""; S = {}
    for code, lab in PROWS:
        v = [g(m, code) for m in ms]; S[code] = v; avg = sum(v) / len(v)
        rows += prow(lab, v, [avg] * len(v), avg, col=SAGE, labs=mlabs(ms))
    mo = dt.date.fromisoformat(ms[-1] + "-01"); m0 = dt.date.fromisoformat(ms[0] + "-01"); a = sum(S["st"]) / len(ms)
    head = f'Started: <b>{S["st"][-1]:g} spots</b> in {mo:%B}, {trend(S["st"][-1], a)} the 12-month average of {a:.1f} a month.'
    opened = ['The centre opened during these 12 months, so the first months are the opening intake and lift the averages.'] if g(ms[0], "op") == 0 else []
    return head, TBL(f'{mo:%B %y}', 'Month', rows), notes(PDEF + opened + [f'{m0:%b %y} to {mo:%b %y}, complete months. Avg and the dashed line are the 12-month average.',
                                                                          'LineLeader records begin in early 2026, so the first bars for Enquiries, Toured and Orientations are low or empty.'])
CSTEPS = [("Enquiry → Enrolled", 6, 2), ("Enquiry → Toured", 4, 2), ("Toured → Applied", 5, 4), ("Applied → Enrolled", 6, 5), ("Enrolled → Started", 7, 6)]
def cohort_table(name, FJ):
    """Cross-check: what each month's enquiries became (by month of enquiry). Months under 8 weeks old carry no rate."""
    R = [r for r in FJ["rows"] if r[0] == name and r[1] >= "2026-03" and r[2] > 0][-9:]
    tr = ""
    for _, m, enq, tb, tou, fp, ec, st, conv in R:
        mo = dt.date.fromisoformat(m + "-01")
        tr += f'<tr><td>{mo:%b}{"*" if conv else ""}</td><td>{enq}</td><td>{tou}</td><td>{fp}</td><td>{ec}</td><td>{st}</td><td><b>{"…" if conv else f"{100*ec/enq:.0f}%"}</b></td></tr>'
    return ('<div class="mk-sublbl">Cross-check: what each month’s enquiries became</div>'
            f'<table class="mk-t mk-src"><tr><th>Enquired</th><th>Enq</th><th>Toured</th><th>Applied</th><th>Enrolled</th><th>Started</th><th>Conv</th></tr>{tr}</table>'
            '<p class="mk-foot">Follows the families who enquired in each month through to today. *Under 8 weeks old and still converting, so no rate yet. This view lags but ties each enrolment to its enquiry; it will not match the rolling rate exactly.</p>')
RSTEPS = [("Enquiry → Enrolled", "ec", "enq"), ("Enquiry → Toured", "tc", "enq"), ("Toured → Applied", "pe", "tc"), ("Applied → Enrolled", "ec", "pe"), ("Enrolled → Started", "sf", "ec")]
def conv_block(name):
    """Rolling conversion: families reaching a stage in a period over families reaching the stage before it in the same period."""
    wks = [LASTMON - dt.timedelta(7 * i) for i in range(24)][::-1]
    W = {k: [wk_tot(name, k, w) for w in wks] for k in ("enq", "tc", "pe", "ec", "sf")}
    cur = f"{DAY:%Y-%m}"; g = mget(name)
    ms = [m for m in sorted({p_ for (c, p_, kk) in MSP if c == name and kk == "enq" and "2026-03" <= p_ < cur})][-12:]
    m0 = dt.date.fromisoformat(ms[0] + "-01"); longlab = "12 mths" if len(ms) >= 12 else f"Since {m0:%b}"; longtxt = "over 12 months" if len(ms) >= 12 else f"since {m0:%B}"
    pct = lambda n, d: 100 * n / d if d else 0
    rows = ""; head = None
    for lab, nk, dk in RSTEPS:
        v = [pct(sum(W[nk][i - 11:i + 1]), sum(W[dk][i - 11:i + 1])) for i in range(11, 24)]
        n12, d12 = sum(W[nk][12:]), sum(W[dk][12:]); nl, dl = sum(g(m, nk) for m in ms), sum(g(m, dk) for m in ms)
        p12, pl = pct(n12, d12), pct(nl, dl); cls = "up" if p12 > pl + 3 else "dn" if p12 < pl - 3 else "lvl"
        if head is None: head = (n12, d12, p12, pl)
        rows += (f'<tr><td>{lab}<div class="mk-spark">{spark(v, [pl] * 13, SAGE, wlabs(wks[11:]))}</div></td>'
                 f'<td><b>{p12:.0f}%</b><div class="mk-of">{n12:g} of {d12:g}</div></td><td>{pl:.0f}%<div class="mk-of">{nl:g} of {dl:g}</div></td><td class="mk-tr {cls}">{"▲" if cls=="up" else "▼" if cls=="dn" else "●"}</td></tr>')
    tw = {k: wk_tot(name, k, THISMON) for k in ("enq", "tc", "pe", "ec")}
    pl_ = lambda n, w: f'{n:g} {w}{"" if n == 1 else "s"}' if w != "enquiry" else f'{n:g} enquir{"y" if n == 1 else "ies"}'
    n12, d12, p12, pl = head
    status = (f'<b>This week so far</b> ({SOFAR}): {pl_(tw["enq"], "enquiry")}, {tw["tc"]:g} toured, {pl_(tw["pe"], "application")}, {tw["ec"]:g} enrolled.<br>'
              f'<b>Last 12 weeks:</b> {n12:g} of {d12:g} enquiries enrolled (<b>{p12:.0f}%</b>), {trend(p12, pl, 3)} {pl:.0f}% {longtxt}.')
    tbl = f'<table class="mk-t"><tr><th>Trend: rolling 12 weeks</th><th>12 wks</th><th>{longlab}</th><th></th></tr>{rows}</table>'
    nt = notes(['Each rate is the families who reached a stage in the period, over the families who reached the stage before it in the same period. It is current, but a family enrolling now may have enquired earlier.',
                'The bars are the 12-week rate at the end of each of the last 13 weeks, so they show the trend. The dashed line is the longer-run rate.',
                f'The longer-run column runs {longtxt}; a full 12 months of LineLeader records will exist from about March 2027.',
                'One week is too few families for a rate, so this week is shown as counts. A step can read over 100% when a backlog is cleared.',
                'Enquiries keyed into LineLeader in bulk are left out of the count, as the Dashboard does.'])
    return status, tbl, nt
def conv_card():
    FJ = json.load(open(SRC / "kpi/funnel.json")); body = ""; ex = ""
    for k, name, _ in CEN:
        st, tbl, nt = conv_block(name)
        body += f'<div class="mk-c {k}"><div class="mk-row"><div class="mk-status">{st}</div>{tbl}</div></div>'
        ex += f'<div class="mk-c {k}">' + tabs([("a", "Notes"), ("b", "Cross-check by month")], "x") + panes([("a", nt), ("b", cohort_table(name, FJ))], "", "x") + '</div>'
    return card("Conversion", "", body, expand=ex)
def tabs(labels, g="a"): return f'<div class="mk-pt" data-g="{g}" role="tablist" aria-label="View">' + "".join(f'<button type="button"{" class=on" if i == 0 else ""} data-v="{v}" onclick="{PT_JS}">{t}</button>' for i, (v, t) in enumerate(labels)) + '</div>'
def panes(parts, cls="", g="a"): return "".join(f'<div class="mk-pv {cls}" data-g="{g}" data-v="{v}"{"" if i == 0 else " hidden"}>{h}</div>' for i, (v, h) in enumerate(parts))
def pipe_card():
    body = ""; ex = ""
    for k, name, _ in CEN:
        hw, tw, nw = pipe_week(name); hm, tm, nm = pipe_month(name)
        ssvg, oth, all3 = src_svg(name)
        body += (f'<div class="mk-c {k}"><div class="mk-row">{panes([("w", hw), ("m", hm)], "mk-status")}'
                 + tabs([("w", "By week"), ("m", "By month")])
                 + panes([("w", tw + waiting(name)), ("m", tm + waiting(name))]) + '</div></div>')
        ex += f'<div class="mk-c {k}">{panes([("w", nw), ("m", nm)])}</div>'
    return card("Pipeline", "", body, expand=ex)

# ---------- sources: where families come from, and which sources turn into enrolments
SRC_MAP = {"signage": "Centre signage", "centre signage": "Centre signage", "unknown": "Not recorded", "not recorded": "Not recorded", "google": "Google", "facebook": "Facebook", "instagram": "Instagram",
           "billy button craigieburn": "Other Billy Button centre", "billy button south morang": "Other Billy Button centre"}
def src_rows(name):
    R = defaultdict(lambda: [0, 0, 0, 0])      # 12 weeks, the 12 before, old enough to judge, of them enrolled
    for (c, p_, k), (n, x) in MSP.items():
        if c != name or p_ != "now": continue
        if k.startswith("src|"): lab = SRC_MAP.get(k[4:], k[4:].capitalize()); R[lab][0] += n; R[lab][1] += x
        if k.startswith("srm|"): lab = SRC_MAP.get(k[4:], k[4:].capitalize()); R[lab][2] += n; R[lab][3] += x
    return R
DCOL = ["#A45823", "#6E8B57", "#d9a400", "#5B8FA8", "#a33a2a", "#C9A27E", "#b9b1aa"]
def donut(items, centre, sub):
    """Donut of shares with a legend beside it. items: (label, value, colour)."""
    import math
    tot = sum(v for _, v, _ in items) or 1; r = 38; C = 2 * math.pi * r; off = 0; g = ""; leg = ""
    for lab, v, col in items:
        if not v: continue
        ln = C * v / tot
        g += f'<circle cx="55" cy="55" r="{r}" fill="none" stroke="{col}" stroke-width="19" stroke-dasharray="{max(ln-1.2, .5):.2f} {C-max(ln-1.2, .5):.2f}" stroke-dashoffset="{-off:.2f}" transform="rotate(-90 55 55)"/>'
        off += ln; leg += f'<li><i style="background:{col}"></i><span>{lab}</span><b>{v:g}</b><em>{100*v/tot:.0f}%</em></li>'
    g += f'<text x="55" y="54" text-anchor="middle" font-size="21" font-weight="800" fill="{INK}" font-family="Fredoka,Nunito,sans-serif">{centre:g}</text><text x="55" y="67" text-anchor="middle" font-size="8.5" fill="{INK}" opacity=".65">{sub}</text>'
    return f'<div class="mk-dn"><svg viewBox="0 0 110 110" width="118" height="118">{g}</svg><ul>{leg}</ul></div>'
def sources_card():
    body = ""; ex = ""
    for k, name, _ in CEN:
        R = src_rows(name); named = {l: v for l, v in R.items() if l != "Not recorded"}
        top = max(named.items(), key=lambda kv: kv[1][0]); tot12 = sum(v[0] for v in R.values())
        judged = [(l, v) for l, v in named.items() if v[2] >= 8]
        best = max(judged, key=lambda kv: kv[1][3] / kv[1][2]) if judged else None
        worst = min([j for j in judged if j[1][2] >= 12], key=lambda kv: kv[1][3] / kv[1][2], default=None)
        st = f'<b>{top[0]}</b> brings the most enquiries: {top[1][0]:g} of {tot12:g} in the last 12 weeks.'
        if best: st += f' <b>{best[0]}</b> turns into enrolments best: {best[1][3]:g} of {best[1][2]:g} ({100*best[1][3]/best[1][2]:.0f}%).'
        if worst and (not best or worst[0] != best[0]): st += f' <b>{worst[0]}</b> is weakest: {worst[1][3]:g} of {worst[1][2]:g} ({100*worst[1][3]/worst[1][2]:.0f}%).'
        order = sorted(R.items(), key=lambda kv: (-kv[1][0], -kv[1][2])); shown = [o for o in order if o[1][0] or o[1][1]][:8]; rest = [o for o in order if o not in shown]
        rows = ""
        for lab, (n12, p12, mat, enr) in shown:
            cls = "up" if n12 > p12 * 1.15 + .5 else "dn" if n12 < p12 * .85 - .5 else "lvl"
            rate = f'<b>{100*enr/mat:.0f}%</b><div class="mk-of">{enr:g} of {mat:g}</div>' if mat >= 5 else f'<span class="mk-of">{enr:g} of {mat:g}</span>'
            rows += f'<tr><td>{lab}</td><td><b>{n12:g}</b></td><td>{p12:g}</td><td class="mk-tr {cls}">{"▲" if cls=="up" else "▼" if cls=="dn" else "●"}</td><td>{rate}</td></tr>'
        if rest: rows += f'<tr><td>Other sources ({len(rest)})</td><td><b>{sum(v[0] for _, v in rest):g}</b></td><td>{sum(v[1] for _, v in rest):g}</td><td></td><td><span class="mk-of">{sum(v[3] for _, v in rest):g} of {sum(v[2] for _, v in rest):g}</span></td></tr>'
        nm = [o for o in order if o[0] != "Not recorded" and o[1][0]]; top5 = nm[:5]; oth_ = sum(v[0] for _, v in nm[5:]); nrec_ = R.get("Not recorded", [0])[0]
        dn = donut([(l, v[0], DCOL[i]) for i, (l, v) in enumerate(top5)] + [("Other sources", oth_, DCOL[5]), ("Not recorded", nrec_, DCOL[6])], tot12, "enquiries")
        tbl = dn + f'<table class="mk-t mk-so"><tr><th>Where they heard of us</th><th>12 wks</th><th>12 before</th><th></th><th>Enrolled</th></tr>{rows}</table>'
        C = sorted(((kk[4:], v) for (c, p_, kk), v in MSP.items() if c == name and p_ == "now" and kk.startswith("ctm|")), key=lambda kv: -kv[1][1] / kv[1][0] if kv[1][0] else 0)
        crow = "".join(f'<tr><td>{lab}</td><td>{n:g}</td><td><b>{100*x/n:.0f}%</b><div class="mk-of">{x:g} of {n:g}</div></td></tr>' for lab, (n, x) in C if n)
        cj = [(lab, v) for lab, v in C if v[0] >= 8 and lab.lower() not in ("other", "not recorded", "unknown")]
        if cj:
            st += f' By contact, <b>{cj[0][0].lower()}</b> converts best: {cj[0][1][1]:g} of {cj[0][1][0]:g} ({100*cj[0][1][1]/cj[0][1][0]:.0f}%)' + (f', <b>{cj[-1][0].lower()}</b> least ({100*cj[-1][1][1]/cj[-1][1][0]:.0f}%).' if len(cj) > 1 else '.')
        cd = donut([(lab, v[0], DCOL[i % 7]) for i, (lab, v) in enumerate(sorted(C, key=lambda kv: -kv[1][0]))], sum(v[0] for _, v in C), "enquiries")
        ctbl = cd + f'<table class="mk-t mk-so"><tr><th>Contact type</th><th>Enquiries</th><th>Enrolled</th></tr>{crow}</table>'
        nr = R.get("Not recorded", [0, 0, 0, 0])
        body += (f'<div class="mk-c {k}"><div class="mk-row"><div class="mk-status">{st}</div>' + tabs([("m", "How they heard of us"), ("c", "How they got in touch")], "s") + panes([("m", '<p class="mk-cap">Which marketing brings families, and which of it enrols.</p>' + tbl), ("c", '<p class="mk-cap">Which door they used, and how well each one converts.</p>' + ctbl + '<p class="mk-foot">Enquiries since March that are old enough to judge, and the share enrolled today.</p>')], "", "s") + '</div></div>')
        ssvg, oth, all3 = src_svg(name)
        ex += (f'<div class="mk-c {k}">' + notes(['<b>How they heard of us</b> is the marketing source recorded in LineLeader: what brought the family to us. <b>12 wks</b> is enquiries in the last 12 weeks; <b>12 before</b> is the 12 weeks before that.',
                                                  '<b>Enrolled</b> is the share of that source’s enquiries, more than 8 weeks old and since March, that are enrolled today. Sources with fewer than 5 such enquiries show the count only.',
                                                  'These tables count every enquiry record, including ones keyed in bulk after an event or stall, so totals are higher than the Enquiries row in Pipeline.',
                                                  f'Source not recorded: {nr[0]:g} of {tot12:g} enquiries in the last 12 weeks.',
                                                  '<b>How they got in touch</b> is LineLeader’s contact type: the door the family used (web form, walk-in, phone, link). It covers enquiries since March that are old enough to judge. One family has both: they might see the centre signage, then walk in.', '“Other” means no real contact type was recorded; it is counted in Data fixes. “Link” is LineLeader’s own label, to be confirmed with Kirsty.'])
               + f'<div class="mk-sublbl">Contact type by month</div>{ssvg}<p class="mk-foot">Other or not recorded: {oth} of {all3} in the last three months. *Month to date.</p></div>')
    return card("Sources", "", body, expand=ex)

# ---------- occupancy: the next 12 weeks, the finance forecast, and history
OF = json.load(open(SRC / "kpi/occ_forecast.json"))
def fc_pct(name, d): 
    m = f"{d:%Y-%m}"; return OF["pct"][name][OF["months"].index(m)] if m in OF["months"] else None
def occ_card():
    body = ""; ex = ""
    for k, name, places in CEN:
        cap = places * 5; en, es, nn, ns = EN.E[name]; ca = EN.CAS[name]; today = 100 * (es + ca) / cap
        wk12 = [LASTMON - dt.timedelta(7 * i) for i in range(12)][::-1]; tot12, cas12 = occ_weeks(name, wk12)
        avg12 = 100 * (sum(tot12) / 12) / cap; casavg = sum(cas12) / 12
        yv = [100 * t / cap for t in tot12]; slope = sum((i - 5.5) * (v - sum(yv) / 12) for i, v in enumerate(yv)) / sum((i - 5.5) ** 2 for i in range(12))
        tr = "steady" if abs(slope) < 0.1 else f'{"rising" if slope > 0 else "falling"} {abs(slope):.1f} a week'
        fnow = fc_pct(name, TODAY); mo_now = dt.date.fromisoformat(OF["months"][0] + "-01")
        status = (f'<b>{today:.1f}% today</b> · 12-week average <b>{avg12:.1f}%</b>, {tr}' + (f' · finance forecast for {TODAY:%B} <b>{fnow:g}%</b>' if fnow is not None else '') + '.')
        # next 12 weeks from what Owna already holds
        m0 = TODAY + dt.timedelta((7 - TODAY.weekday()) % 7); W = [m0 + dt.timedelta(7 * i) for i in range(12)]
        F = defaultdict(lambda: [0.0, 0.0])
        for (c, p_, kk), (n, x) in MSP.items():
            if c == name and p_.startswith("fw "):
                w = max(dt.date.fromisoformat(p_[3:]), m0); F[(w, kk)][0] += n; F[(w, kk)][1] += x
        lsu = MSP.get((name, "now", "lsu"), (0, 0)); spots = es - ns; rows = ""; proj = []; early = []; sin = sout = ssch = 0
        feb1 = dt.date(TODAY.year + (1 if TODAY.month > 2 else 0), 2, 1); wfeb = feb1 - dt.timedelta(feb1.weekday())      # the week 1 February falls in
        for w in W:
            a_, b_, c_ = F[(w, "fst")][0], F[(w, "flo")][0], F[(w, "fls")][0]; u_ = lsu[0] if w == wfeb else 0
            spots += a_ - b_ - c_ - u_; sin += a_; sout += b_; ssch += c_ + u_; c_ += u_
            early.append(100 * (spots - (lsu[0] if w < wfeb else 0) + casavg) / cap)
            pc = 100 * (spots + casavg) / cap; proj.append(pc); f = fc_pct(name, w)
            z = lambda v, sg: "–" if not v else f"{sg}{v:g}"
            rows += f'<tr><td>{w.day} {w:%b}</td><td class="pos">{z(a_, "+")}</td><td class="neg">{z(b_, "−")}</td><td class="neg">{z(c_, "−")}{"*" if u_ else ""}</td><td><b>{pc:.0f}%</b></td><td>{"" if f is None else f"{f:g}%"}</td></tr>'
        end = proj[-1]; und = min(early) if lsu[0] else end; jan = [v for v, w in zip(proj, W) if w.month == 1]; janearly = [v for v, w in zip(early, W) if w.month == 1]
        Wd, H, L, R_, T, B = 340, 130, 26, 30, 10, 20
        fl = [fc_pct(name, w) for w in W]; vals = proj + early + [v for v in fl if v is not None] + [avg12]; lo = (min(vals) // 10) * 10; hi = -(-max(vals) // 10) * 10
        X = lambda i: L + (Wd - L - R_) * i / 11; Y = lambda v: T + (H - T - B) * (hi - v) / (hi - lo)
        g = "".join(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{Wd-R_}" y2="{Y(v):.1f}" stroke="{INK}" stroke-width=".5" opacity=".15"/><text x="{L-4}" y="{Y(v)+3:.1f}" font-size="8.5" text-anchor="end" fill="{INK}" opacity=".6">{v:.0f}%</text>' for v in range(int(lo), int(hi) + 1, 10))
        g += f'<line x1="{L}" y1="{Y(avg12):.1f}" x2="{Wd-R_}" y2="{Y(avg12):.1f}" stroke="{INK}" stroke-width="1.3" stroke-dasharray="3 2.5" opacity=".7"/>'
        pts = [(X(i), Y(v)) for i, v in enumerate(fl) if v is not None]
        if pts:
            d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}" + "".join(f" H{x:.1f} V{y:.1f}" for x, y in pts[1:])
            g += f'<path d="{d}" fill="none" stroke="#d9a400" stroke-width="2.2"/><text x="{Wd-R_+3}" y="{pts[-1][1] + (3 if abs(pts[-1][1] - Y(end)) > 10 else (-7 if pts[-1][1] <= Y(end) else 12)):.1f}" font-size="9" font-weight="800" fill="#b88a00">{fl[-1]:g}</text>'
        g += f'<path d="{" ".join(("M" if i == 0 else "L") + f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(proj))}" fill="none" stroke="{EARTH}" stroke-width="2.4"/><circle cx="{X(11):.1f}" cy="{Y(end):.1f}" r="3" fill="{EARTH}"/><text x="{Wd-R_+3}" y="{Y(end)-4:.1f}" font-size="9" font-weight="800" fill="{EARTH}">{end:.0f}</text>'
        if lsu[0]: g += f'<path d="{" ".join(("M" if i == 0 else "L") + f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(early))}" fill="none" stroke="{RED}" stroke-width="1.4" stroke-dasharray="2.5 2.5" opacity=".8"/>'
        for i in (0, 4, 8, 11): g += f'<text x="{X(i):.1f}" y="{H-5}" font-size="8.5" text-anchor="middle" fill="{INK}" opacity=".7">{W[i].day} {W[i]:%b}</text>'
        leg = (f'<div class="mk-leg"><span><i style="background:{EARTH}"></i>Booked now, no new enrolments</span><span><i style="background:#d9a400"></i>Finance forecast</span><span><i class="dash"></i>12-week average</span>'
               + (f'<span><i style="background:{RED}"></i>If undated school leavers go now</span>' if lsu[0] else '') + '</div>')
        n12 = (f'<div class="mk-status">With <b>no new enrolments</b>, occupancy is <b>{end:.0f}%</b> by {W[-1].day} {W[-1]:%b}: {sin:g} spots starting, {sout:g} leaving, {ssch:g} leaving for school.'
               + (f' That assumes the <b>{kids(lsu[1])} ({lsu[0]:g} spots)</b> leaving for school with no finish date stay for vacation care and go by {feb1.day} {feb1:%b}. If they go now, January is about <b>{sum(janearly)/len(janearly):.0f}%</b>, not {sum(jan)/len(jan):.0f}%.' if lsu[0] and jan else '')
               + ' New enrolments come on top of this.</div>'
               f'<svg viewBox="0 0 {Wd} {H}" class="mk-svg">{g}</svg>{leg}')
        wtab = (f'<table class="mk-t mk-fw"><tr><th>Week of</th><th>Starting</th><th>Leaving</th><th>School</th><th>Booked</th><th>Finance</th></tr>{rows}</table>'
               + (f'<p class="mk-foot">*Includes the {lsu[0]:g} spots of school leavers with no finish date in Owna, assumed gone by {feb1.day} {feb1:%b}.</p>' if lsu[0] else ''))
        # next 12 months: the finance forecast, in summary
        ms = [dt.date.fromisoformat(m + "-01") for m in OF["months"]]; fp = OF["pct"][name]; tg = OF["target_june"][name]
        allm = [dt.date(ms[0].year + (ms[0].month - 1 + i) // 12, (ms[0].month - 1 + i) % 12 + 1, 1) for i in range(12)]; ntbc = max(12 - len(fp), 0)
        lo2 = (min(fp + [avg12]) // 10) * 10; hi2 = -(-max(fp + [avg12, tg]) // 10) * 10; bw = (Wd - L - 8) / 12; Hh = 120
        Y2 = lambda v: T + (Hh - T - B) * (hi2 - v) / (hi2 - lo2)
        g2 = "".join(f'<line x1="{L}" y1="{Y2(v):.1f}" x2="{Wd-8}" y2="{Y2(v):.1f}" stroke="{INK}" stroke-width=".5" opacity=".15"/><text x="{L-4}" y="{Y2(v)+3:.1f}" font-size="8.5" text-anchor="end" fill="{INK}" opacity=".6">{v:.0f}%</text>' for v in range(int(lo2), int(hi2) + 1, 10))
        for i, v in enumerate(fp):
            x = L + i * bw + bw * .18
            g2 += (f'<rect x="{x:.1f}" y="{Y2(v):.1f}" width="{bw*.64:.1f}" height="{Y2(lo2)-Y2(v):.1f}" rx="2" fill="#d9a400" opacity="{1 if i == 0 else .7}"/><text x="{x+bw*.32:.1f}" y="{Y2(v)-3:.1f}" font-size="9.5" font-weight="800" text-anchor="middle" fill="{INK}">{v:g}</text>'
                   f'<text x="{x+bw*.32:.1f}" y="{Hh-5}" font-size="8.5" text-anchor="middle" fill="{INK}" opacity=".7">{ms[i]:%b}</text>')
        if ntbc:
            x0 = L + len(fp) * bw + bw * .18; x1 = L + 12 * bw - bw * .18; ymid = (Y2(lo2) + Y2(hi2)) / 2
            g2 += (f'<rect x="{x0:.1f}" y="{Y2(hi2):.1f}" width="{x1-x0:.1f}" height="{Y2(lo2)-Y2(hi2):.1f}" rx="4" fill="{INK}" fill-opacity=".05" stroke="{INK}" stroke-opacity=".3" stroke-dasharray="3 3"/>'
                   f'<text x="{(x0+x1)/2:.1f}" y="{ymid-2:.1f}" font-size="11" font-weight="800" text-anchor="middle" fill="{INK}" opacity=".55">FY28</text>'
                   f'<text x="{(x0+x1)/2:.1f}" y="{ymid+11:.1f}" font-size="9.5" text-anchor="middle" fill="{INK}" opacity=".55">to be confirmed</text>')
            for i in range(len(fp), 12):
                g2 += f'<text x="{L + i*bw + bw*.5:.1f}" y="{Hh-5}" font-size="8.5" text-anchor="middle" fill="{INK}" opacity=".45">{allm[i]:%b}</text>'
        g2 += f'<line x1="{L}" y1="{Y2(avg12):.1f}" x2="{Wd-8}" y2="{Y2(avg12):.1f}" stroke="{INK}" stroke-width="1.3" stroke-dasharray="3 2.5" opacity=".7"/>'
        xl = L + (len(fp) - 1) * bw + bw * .1; g2 += f'<line x1="{xl:.1f}" y1="{Y2(tg):.1f}" x2="{xl+bw*.8:.1f}" y2="{Y2(tg):.1f}" stroke="{SAGE}" stroke-width="2.4"/><text x="{xl+bw*.4:.1f}" y="{Y2(tg)-3:.1f}" font-size="9" font-weight="800" text-anchor="middle" fill="{SAGE}">{tg}</text>'
        low = min(fp); lowm = ms[fp.index(low)]
        m12 = (f'<div class="mk-status">Finance forecast: <b>{fp[0]:g}%</b> in {ms[0]:%B}, a low of <b>{low:g}%</b> in {lowm:%B}, then <b>{fp[-1]:g}%</b> by {ms[-1]:%B}, against a 12-week average of {avg12:.0f}% and a {ms[-1]:%B} target of {tg}%.</div>'
               f'<svg viewBox="0 0 {Wd} {Hh}" class="mk-svg">{g2}</svg>'
               f'<div class="mk-leg"><span><i style="background:#d9a400"></i>Finance forecast</span><span><i class="dash"></i>12-week average</span><span><i style="background:{SAGE}"></i>Target</span></div>'
               f'<p class="mk-foot">{OF["source"]}. It runs to {ms[-1]:%B %Y}. <b>FY28 is to be confirmed</b>: the finance team has not yet issued a month-by-month occupancy forecast beyond June.</p>')
        sb, sn = spots_block(name, places)
        body += (f'<div class="mk-c {k}"><div class="mk-row"><div class="mk-status">{status}</div>' + tabs([("n", "12 weeks"), ("w", "Week by week"), ("y", "12 months"), ("h", "History")], "o")
                 + panes([("n", n12), ("w", wtab), ("y", m12), ("h", sb)], "", "o") + '</div></div>')
        ex += (f'<div class="mk-c {k}">' + tabs([("a", "Occupancy"), ("b", "Spots in and out"), ("c", "Who left")], "x") + panes([("a", notes(['<b>Today</b> is every child enrolled in Owna, including those not yet started, plus last week’s casual days, over licensed places × 5.',
                                                  '<b>12-week average</b> is Owna booked days, casual included, over the last 12 complete weeks.',
                                                  '<b>Booked now, no new enrolments</b> starts from children enrolled and started today and applies only what Owna already holds for each week: start dates, finish dates and school-leaver finish dates, plus the usual casual days. It is a floor, not a forecast: it assumes no new enrolments and no new notices.', 'School leavers with no finish date in Owna are assumed to stay for vacation care and leave by 1 February. The dotted line shows occupancy if they left now.', 'The 12-week average is the level; "rising" or "falling" is the straight-line trend through those 12 weeks, in percentage points a week. The trend is not projected forward, because January’s school leavers break it every year.',
                                                  f'<b>Finance forecast</b> is the occupancy the finance team’s forecast uses to drive revenue ({OF["source"]}), % of long day care places by month. A reforecast is due after 14 December.',
                                                  'The two are measured slightly differently, so read the gap as a direction, not to the decimal.'], "Occupancy: notes")), ("b", sn[0]), ("c", sn[1])], "", "x") + '</div>')
    return card("Occupancy", "", body, expand=ex)

# ---------- occupancy: spots in and out
def occ_weeks(name, weeks):
    """Booked child-days and casual days, Monday to Friday, for each week (kpi/occ.py)."""
    B = defaultdict(float); C = defaultdict(float)
    for c, d, b, a, cas, h in OC.D:
        if c != name or b is None: continue
        dd = dt.date.fromisoformat(d)
        if dd.weekday() < 5: w = dd - dt.timedelta(dd.weekday()); B[w] += b or 0; C[w] += cas or 0
    return [B[w] for w in weeks], [C[w] for w in weeks]
def spots_week(name, places):
    rows = nolvl("Opening"); S = {}
    for code, lab, lower in (("st", "Started", False), ("lo", "Left", True), ("ls", "Left for school", True)):
        wks, v, roll = wseries(name, code); S[code] = v
        rows += prow(lab + " (spots)", v, roll, sum(v[:-1]) / 12, lower, col=RED if lower else SAGE, labs=wlabs(wks))
        if code == "st": rows += nolvl("Days added less dropped (spots)")
    wks, nv, nroll = netseries(name); n12 = sum(nv[:-1]) / 12
    rows += prow("Net movement (spots)", nv, nroll, n12, signed=True, labs=wlabs(wks)) + nolvl("Closing")
    wk24 = [LASTMON - dt.timedelta(7 * i) for i in range(24)][::-1]; tot, cas = occ_weeks(name, wk24)
    croll = [sum(cas[i - 11:i + 1]) / 12 for i in range(11, 24)]
    rows += prow("Casuals (days)", cas[11:], croll, sum(cas[11:-1]) / 12, col=SAGE, labs=wlabs(wks)) + lvl("Total booked", tot[-1], places, "incl. casuals")
    we = LASTMON + dt.timedelta(6); st, lo, ls = S["st"][-1], S["lo"][-1], S["ls"][-1]
    wk13 = wk24[11:]; lsk13 = sum(wk_tot(name, "ls", w_, 1) for w_ in wk13); lsnow = wk_tot(name, "ls", THISMON); lsknow = wk_tot(name, "ls", THISMON, 1)
    head = f'Net movement: <b>{sgn(nv[-1])} spots</b> last week, {trend(nv[-1], n12)} the 12-week average of {sgn(n12, ".1f")} a week.'
    nt = notes([f'<b>The maths, week to {we.day} {we:%b}:</b> +{st:g} started − {lo:g} left − {ls:g} left for school = <b>{sgn(st - lo - ls)} spots</b>.',
                f'<b>School leavers:</b> {sum(S["ls"]):g} spots ({kids(lsk13)}) have gone in the 13 weeks shown' + (f', and a further {lsnow:g} spots ({kids(lsknow)}) this week so far.' if lsnow else '.'),
                'Left is families leaving other than for school. School leavers are counted on their Owna finish date.',
                'Opening, Closing and Days added less dropped are shown by month only. By week they do not add up: a child who finishes on Friday is still booked all that week, so the fall shows the week after.',
                'Total booked is every Owna booked day Monday to Friday, casual days included, over licensed places × 5.',
                'Each row shows the last week and the 12 weeks before it. Avg and the dashed line are the 12-week average.'], "Spots in and out: notes")
    return head, TBL(f'Week to {we.day} {we:%b}', 'Week', rows), nt
def spots_month(name, places):
    ms = months12(name); g = mget(name); m = ms[-1]; L = mlabs(ms); S = {}
    def bar(code, lab, lower=False):
        v = [g(x, code) for x in ms]; S[code] = v; avg = sum(v) / len(v)
        return prow(lab, v, [avg] * len(v), avg, lower, col=RED if lower else SAGE, labs=L)
    dv = [g(x, "xd") - g(x, "fd") for x in ms]; davg = sum(dv) / len(dv)
    nv = [g(x, "st") - g(x, "lo") - g(x, "ls") + g(x, "xd") - g(x, "fd") for x in ms]; navg = sum(nv) / len(nv)
    rows = (lvl("Opening", g(m, "op"), places, "permanent spots") + bar("st", "Started (spots)")
            + prow("Days added less dropped (spots)", dv, [davg] * len(dv), davg, signed=True, labs=L)
            + bar("lo", "Left (spots)", True) + bar("ls", "Left for school (spots)", True)
            + prow("Net movement (spots)", nv, [navg] * len(nv), navg, signed=True, labs=L)
            + lvl("Closing", g(m, "cl"), places, "permanent spots") + bar("cs", "Casuals (spots)") + lvl("Total", g(m, "ct"), places, "incl. casuals"))
    mo = dt.date.fromisoformat(m + "-01"); m0 = dt.date.fromisoformat(ms[0] + "-01")
    lsk = sum(g(x, "ls", 1) for x in ms); lsum = sum(g(x, "ls") for x in ms if x[5:] in ("12", "01", "02"))
    summer = f', {lsum:g} of them in December to February' if sum(S["ls"]) and lsum / sum(S["ls"]) >= 0.5 else ''
    head = f'Net movement: <b>{sgn(nv[-1])} spots</b> in {mo:%B}, {trend(nv[-1], navg)} the 12-month average of {sgn(navg, ".1f")} a month.'
    nt = notes([f'<b>The maths, {mo:%B}:</b> {g(m,"op"):g} opening + {g(m,"st"):g} started {"+" if dv[-1] >= 0 else "−"} {abs(dv[-1]):g} days ({g(m,"xd"):g} added, {g(m,"fd"):g} dropped) − {g(m,"lo"):g} left − {g(m,"ls"):g} left for school = <b>{g(m,"cl"):g} closing</b>, a net {sgn(nv[-1])}.',
                f'Closing {g(m,"cl"):g} + {g(m,"cs"):g} casual = <b>{g(m,"ct"):g} total</b>. Percentages are of licensed places × 5 ({places * 5} spots).',
                f'<b>School leavers:</b> {sum(S["ls"]):g} spots ({kids(lsk)}) over the 12 months{summer}.']
               + (['The centre opened during these 12 months, so the first months are the opening intake and lift the averages.'] if g(ms[0], "op") == 0 else [])
               + ['Opening and Closing are permanent booked spots a week from Owna; casual days are added after Closing because they do not carry forward.',
                  f'{m0:%b %y} to {mo:%b %y}, complete months. Avg and the dashed line are the 12-month average.'], "Spots in and out: notes")
    return head, TBL(f'{mo:%B %y}', 'Month', rows), nt
def spots_block(name, places):
    hw, tw, nw = spots_week(name, places); hm, tm, nm = spots_month(name, places)
    body = (panes([("w", hw), ("m", hm)], "mk-status") + tabs([("w", "By week"), ("m", "By month")]) + panes([("w", tw), ("m", tm)]))
    return body, (panes([("w", nw), ("m", nm)]), who_left(name))
def who_left(name):
    """Non-school leavers of the 13 weeks shown: rooms, time enrolled and recorded reason. Counts only, no names."""
    d0 = LASTMON - dt.timedelta(7 * 12); d1 = LASTMON + dt.timedelta(6)
    def grp(prefix):
        o = defaultdict(lambda: [0.0, 0.0])
        for (c, d, k), v in list(EV.items()):
            if c == name and k.startswith(prefix) and d0 <= d <= d1: o[k[len(prefix):]][0] += v[0]; o[k[len(prefix):]][1] += v[1]
        return sorted(o.items(), key=lambda kv: -kv[1][1])
    rooms, ten, why = grp("lr:"), grp("lt:"), grp("ly:")
    n = sum(v[1] for _, v in rooms); sp = sum(v[0] for _, v in rooms)
    if not n: return notes([f'No children left in the 13 weeks to {d1.day} {d1:%b}, other than for school.'], "Who left and why")
    lst = lambda g, f=str: " · ".join(f"{f(k)} {v[1]:g}" for k, v in g)
    rec = [(k, v) for k, v in why if k not in ("not recorded", "unknown")]; nrec = sum(v[1] for _, v in rec)
    order = {"under 6 months": 0, "6 to 12 months": 1, "over a year": 2, "start date not recorded": 3}
    ten = sorted(ten, key=lambda kv: order.get(kv[0], 9))
    return notes([f'<b>{kids(n)}, {sp:g} spots</b> left in the 13 weeks to {d1.day} {d1:%b}, not counting school leavers.',
                  f'<b>Rooms:</b> {lst(rooms, lambda k: k.title())}.',
                  f'<b>Time with us:</b> {lst(ten, lambda k: k.capitalize())}.',
                  f'<b>Why:</b> a reason is recorded for <b>{nrec:g} of {n:g}</b>' + (f': {lst(rec, lambda k: k.capitalize())}.' if rec else '.'),
                  'Reasons are LineLeader’s withdrawn reason for the family, where the office entered one. Owna holds no reason.'], "Who left and why")

# ---------- weekly bars with 12-week rolling line
def wseries(c, code, j=0, n=13):
    lastmon = LASTMON
    weeks = [lastmon - dt.timedelta(7 * i) for i in range(n + 11)][::-1]
    v = [wk_tot(c, code, w, j) for w in weeks]
    roll = [sum(v[i - 11:i + 1]) / 12 for i in range(11, len(v))]
    return weeks[11:], v[11:], roll
def netseries(c, n=13):
    weeks = [LASTMON - dt.timedelta(7 * i) for i in range(n + 11)][::-1]
    v = [wk_tot(c, "st", w) - wk_tot(c, "lo", w) - wk_tot(c, "ls", w) for w in weeks]
    roll = [sum(v[i - 11:i + 1]) / 12 for i in range(11, len(v))]
    return weeks[11:], v[11:], roll
def netsvg(c, H=46, W=160):
    """Started less Left less Left for school, spots a week: green bars above the zero line, red below; dashed = 12-week average."""
    weeks, v, roll = netseries(c)
    L, R, T, B = 4, 4, 3, 3
    hi = max(max(v), max(roll), 1) * 1.15; lo = min(min(v), min(roll), -1) * 1.15; n = len(v); bw = (W - L - R) / n
    Y = lambda x: T + (H - T - B) * (hi - x) / (hi - lo)
    g = f'<line x1="{L}" y1="{Y(0):.1f}" x2="{W-R}" y2="{Y(0):.1f}" stroke="{INK}" stroke-width=".8" opacity=".45"/>'
    for i, x in enumerate(v):
        if not x: continue
        y0, y1 = sorted((Y(x), Y(0)))
        g += f'<rect x="{L+i*bw+bw*.15:.1f}" y="{y0:.1f}" width="{bw*.7:.1f}" height="{max(y1-y0,1):.1f}" rx="2" fill="{SAGE if x > 0 else "#a33a2a"}" opacity="{1 if i == n-1 else .55}"/>'
    d = " ".join(f"{'M' if i==0 else 'L'}{L+i*bw+bw/2:.1f},{Y(r):.1f}" for i, r in enumerate(roll))
    g += f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.2" stroke-dasharray="3 2.5" opacity=".75"/>'
    return f'<svg viewBox="0 0 {W} {H}" class="mk-svg" role="img" aria-label="Net movement in spots a week, last 13 weeks">{g}</svg>'
def wsvg(c, code, j=0, H=110, col=EARTH, lower=False, labels=True, W=340, cur=False):
    weeks, v, roll = wseries(c, code, j)
    L, R, T, B = 4, 4, (14 if labels else 3), (16 if labels else 2)
    cv = wk_tot(c, code, THISMON, j) if cur else None
    hi = max(max(v), max(roll), cv or 0, 1) * 1.15; n = len(v); bw = (W - L - R) / (n + (1 if cur else 0))
    Y = lambda x: T + (H - T - B) * (1 - x / hi)
    g = ""
    for i, x in enumerate(v):
        last = i == n - 1
        g += f'<rect x="{L+i*bw+bw*.15:.1f}" y="{Y(x):.1f}" width="{bw*.7:.1f}" height="{(H-B)-Y(x):.1f}" rx="2" fill="{col}" opacity="{1 if last else .55}"/>'
        if x and labels: g += f'<text x="{L+i*bw+bw/2:.1f}" y="{Y(x)-3:.1f}" font-size="8.5" text-anchor="middle" fill="{INK}" opacity="{1 if last else .6}" font-weight="{800 if last else 500}">{x:g}</text>'
    if cur:
        x0 = L + n * bw + bw * .15
        g += f'<rect x="{x0:.1f}" y="{Y(cv):.1f}" width="{bw*.7:.1f}" height="{max((H-B)-Y(cv),0):.1f}" rx="2" fill="{col}" fill-opacity=".18" stroke="{col}" stroke-width="1.2" stroke-dasharray="2.5 2"/>'
        if labels: g += f'<text x="{L+n*bw+bw/2:.1f}" y="{Y(cv)-3:.1f}" font-size="8.5" text-anchor="middle" fill="{col}" font-weight="800">{cv:g}</text>'
        if labels: g += f'<text x="{L+n*bw+bw/2:.1f}" y="{H-3}" font-size="8" text-anchor="middle" fill="{col}" font-weight="700">now</text>'
    d = " ".join(f"{'M' if i==0 else 'L'}{L+i*bw+bw/2:.1f},{Y(r):.1f}" for i, r in enumerate(roll))
    g += f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.6" stroke-dasharray="3 2.5" opacity=".75"/>'
    if labels:
        for i, w in enumerate(weeks):
            if i % 3 == 0 or i == n - 1:
                e = w + dt.timedelta(6); g += f'<text x="{L+i*bw+bw/2:.1f}" y="{H-3}" font-size="8" text-anchor="middle" fill="{INK}" opacity=".55">{e.day} {e:%b}</text>'
    return f'<svg viewBox="0 0 {W} {H}" class="mk-svg">{g}</svg>', v[-1], roll[-1], roll[-2] if len(roll) > 1 else roll[-1]
SRCJ = json.load(open(SRC/'kpi/enq_source.json'))
SRC_ORDER = [("Walk-in", "#A45823"), ("Web", "#5E80A0"), ("Phone", "#6E8B57"), ("Link", "#E2A23B"), ("Other", "#cfc8bf"), ("Not recorded", "#e6e1da")]
SRC_DESC = {"Walk-in": "came to the centre", "Web": "website enquiry form", "Phone": "rang the centre",
            "Link": "came through a link (exact meaning to confirm)", "Other": "recorded as other", "Not recorded": "no contact type entered"}
def src_svg(c):
    months = sorted({r[1] for r in SRCJ["rows"]})[-6:]
    M = {m: {} for m in months}
    for cc, m, s_, n in SRCJ["rows"]:
        if cc == c and m in M: M[m][s_] = M[m].get(s_, 0) + n
    used = [(s_, col) for s_, col in SRC_ORDER if any(M[m].get(s_, 0) for m in months)]
    hd = "".join(f'<th>{dt.date.fromisoformat(m + "-01"):%b}{"*" if m == months[-1] else ""}</th>' for m in months)
    rows = ""
    for s_, col in used:
        cells = "".join(f'<td>{M[m].get(s_, 0) or "–"}</td>' for m in months)
        rows += f'<tr><td><i class="mk-dot" style="background:{col}"></i>{s_}</td>{cells}</tr>'
    tot = [sum(M[m].values()) for m in months]
    rows += '<tr class="tot"><td>Total</td>' + "".join(f"<td>{t}</td>" for t in tot) + "</tr>"
    other = sum(M[m].get("Other", 0) + M[m].get("Not recorded", 0) for m in months[-3:]); all3 = sum(tot[-3:])
    desc = " · ".join(f"<b>{s_}</b> {SRC_DESC[s_]}" for s_, _ in used)
    return (f'<table class="mk-t mk-src"><tr><th></th>{hd}</tr>{rows}</table><p class="mk-foot">{desc}.</p>'), other, all3
def enq_card():
    body = ""; ex_parts = []
    for k, name, _ in CEN:
        svg, last, avg, avg_prev = wsvg(name, "enq", cur=True)
        w, cls = word(last, avg)
        ssvg, oth, all3 = src_svg(name)
        trend = "rising" if avg > avg_prev * 1.03 else "falling" if avg < avg_prev * 0.97 else "flat"
        body += (f'<div class="mk-c {k}"><div class="mk-status">Enquiries <b>{w}</b>: {last:g} last week against {avg:.1f} a week (12-week average, {trend}). This week so far ({SOFAR}): <b>{wk_tot(name, "enq", THISMON):g}</b>.</div>{svg}'
                 f'<div class="mk-leg"><span><i style="background:{EARTH}"></i>Enquiries a week</span><span><i class="dash"></i>12-week average</span><span><i style="background:{EARTH};opacity:.25"></i>This week so far</span></div>'
                 '</div>')
        ex_parts.append(f'<div class="mk-c {k}"><div class="mk-sublbl">How families made contact, by month</div>{ssvg}'
                 f'<p class="mk-foot">As recorded in LineLeader: contact type only, not the marketing source. Other or not recorded: {oth} of {all3} in the last three months. Recording discipline and source detail: for Judi Carr to review. *Month to date.</p></div>')
    return card("Enquiries", "The start of every enrolment in the Forecast", body, expand="".join(ex_parts))


# ---------- Wages screen (no tabs)
import w2r_xero as XW
WD = json.load(open(SRC / "kpi/wage_drivers.json"))
BANDS = {"South Morang": [(85, 1.75, "85%+"), (75, 1.85, "75–85%"), (65, 1.95, "65–75%"), (0, 2.05, "below 65%")],
         "Craigieburn": [(70, 1.85, "70%+"), (60, 1.90, "60–70%"), (50, 2.00, "50–60%"), (40, 2.15, "40–50%"), (0, 2.30, "below 40%")]}
OUTLIER = {("South Morang", "2026-07"): "1 July rate change, back pay and pay-run timing (provisional)",
           ("Craigieburn", "2026-08"): "back pay and agency staff $12,067 (Aman, Sep 26 Panel report)"}
def wrows(name, places):
    X = XW.SM if name == "South Morang" else XW.MR; out = []
    for m, h in WD["months"][name].items():
        if m not in X: continue
        x = X[m]; wages = x["hr"] + x["ag"] - x["wrgp"] - x["wrgi"]; ph = h["worked"] + h["leave"]
        occ = 100 * h["bcd"] / (places * h["open_days"])
        band = next(b for b in BANDS[name] if occ >= b[0])
        out.append(dict(m=m, hpc=ph / h["bcd"], cph=wages / ph, rpd=x["rev"] / h["bcd"], w2r=100 * wages / x["rev"], occ=occ, band=band))
    return out
def w2r_svg(R):
    W, H, L, B, T = 340, 150, 26, 18, 14; n = len(R); bw = (W - L - 4) / n; hi = max(80, max(r["w2r"] for r in R) + 5); lo = 40
    Y = lambda v: T + (H - T - B) * (1 - (v - lo) / (hi - lo)); g = ""
    for v, lab in ((55, "55%"), (60, "60%")):
        g += f'<line x1="{L}" x2="{W-4}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{"#b07d10" if v==55 else "#a33a2a"}" stroke-dasharray="4 3" opacity=".8"/><text x="{L-3}" y="{Y(v)+3:.1f}" font-size="8" text-anchor="end" fill="{INK}" opacity=".6">{lab}</text>'
    for i, r in enumerate(R):
        v = r["w2r"]; col = SAGE if v <= 55 else "#d9a400" if v <= 60 else "#a33a2a"
        g += f'<rect x="{L+i*bw+bw*.15:.1f}" y="{Y(min(v,hi)):.1f}" width="{bw*.7:.1f}" height="{H-B-Y(min(v,hi)):.1f}" rx="2" fill="{col}" opacity="{1 if i==n-1 else .75}"/>'
        g += f'<text x="{L+i*bw+bw/2:.1f}" y="{Y(min(v,hi))-3:.1f}" font-size="8" text-anchor="middle" fill="{INK}">{v:.0f}</text>'
        mo = dt.date.fromisoformat(r["m"] + "-01"); g += f'<text x="{L+i*bw+bw/2:.1f}" y="{H-4}" font-size="8" text-anchor="middle" fill="{INK}" opacity=".6">{mo:%b}</text>'
    return f'<svg viewBox="0 0 {W} {H}" class="mk-svg">{g}</svg>'
def wages_detail(k, name, places):
    R = wrows(name, places)
    a, b = R[:3], R[-2:]
    avg = lambda rs, key: sum(r[key] for r in rs) / len(rs)
    story = (f'Hours per child {avg(a,"hpc"):.2f} → {avg(b,"hpc"):.2f}; cost per paid hour ${avg(a,"cph"):.0f} → ${avg(b,"cph"):.0f}; '
             f'revenue per child-day ${avg(a,"rpd"):.0f} → ${avg(b,"rpd"):.0f} (first three months shown against the last two).')
    trs = ""
    for r in R:
        m2 = dt.date.fromisoformat(r["m"] + "-01"); okr = r["hpc"] <= r["band"][1] + 0.005
        flag = ' <span class="mk-fl">!</span>' if (name, r["m"]) in OUTLIER else ""
        trs += (f'<tr><td>{m2:%b %y}{flag}</td><td>{r["hpc"]:.2f}</td><td>${r["cph"]:.0f}</td><td>${r["rpd"]:.0f}</td>'
                f'<td><b>{r["w2r"]:.1f}%</b></td><td class="{"pos" if okr else "neg"}">{r["band"][1]:.2f}</td></tr>')
    notes = "".join(f'<li><span class="mk-fl">!</span> <b>{dt.date.fromisoformat(m+"-01"):%b %y}</b>: {t}</li>' for (c, m), t in OUTLIER.items() if c == name)
    FF = WB._FIN["centres"][name]; fm = WB._FIN["months"][4:]
    _fw = FF["wages"][4:]; _fi = FF["income"][4:]
    def _ft(a, z):
        return (f'<table class="mk-t mk-src"><tr><th></th>' + "".join(f'<th>{mm}</th>' for mm in fm[a:z]) + '</tr>'
                f'<tr><td>Wages</td>' + "".join(f'<td>${w/1000:.0f}k</td>' for w in _fw[a:z]) + '</tr>'
                f'<tr><td>W2R</td>' + "".join(f'<td><b>{100*w/i:.0f}%</b></td>' for w, i in zip(_fw[a:z], _fi[a:z])) + '</tr></table>')
    ftab = _ft(0, 4) + _ft(4, 8)
    bands = " · ".join(f'{lab} → {h:.2f}' for _, h, lab in BANDS[name])
    return (f'<div class="mk-c {k}">'
            f'<div class="mk-sublbl">Wage to revenue by month</div>{w2r_svg(R)}'
            f'<div class="mk-sublbl">The three drivers, month by month</div>'
            f'<table class="mk-t mk-src"><tr><th>Month</th><th>Hrs</th><th>$/hr</th><th>Rev/day</th><th>W2R</th><th>Band</th></tr>{trs}</table>'
            f'<p class="mk-status" style="margin-top:8px">{story}</p>'
            + (f'<ul class="mk-ul">{notes}</ul>' if notes else "") +
            f'<p class="mk-foot">Hrs = paid hours per booked child · $/hr = cost per paid hour · Rev/day = revenue per booked child-day. Band = the proposed paid-hours standard for that month’s occupancy (green if hours were at or under it): {bands}. Not yet adopted by the Panel.</p>'
            f'<div class="mk-sublbl">Finance team forecast, Nov to Jun</div>'
            f'{ftab}'
            f'<p class="mk-foot">{WB.FIN_TAG}: prepared by Aman and Mani with Robyn (email 1 Dec 26, 6:42 pm, FY26-27 basis sheet). Wages net of grant paid ÷ total income. Draft, for Robyn’s sign-off.</p>'
            f'<div class="mk-sublbl">How these are measured</div><p class="mk-foot">'
            f'<b>Wages</b>: Xero HR service fee + agency − grant paid − grant income (the Panel report definition). <b>Revenue</b>: Xero fee revenue. '
            f'<b>Paid hours</b>: Owna sign-in hours less unpaid breaks, plus paid leave, whole pay run. <b>Booked child-days</b>: Owna bookings incl. casuals, open days only (Mon–Fri less Victorian public holidays). '
            f'Cost per hour is not yet spread by pay-run dates, so months with three pay runs, back pay or grant catch-ups read high or low (provisional). '
            f'Still to come: the next two weeks from the roster (roster, not paid) and rooms by day.</p></div>')
# ---------- wages
WG = {"sm": dict(oct=54.8, hrs=1.83, band=(1.85, "75–85%"), occ=79.4), "cb": dict(oct=70.8, hrs=2.30, band=(2.30, "below 40%"), occ=34.7)}
def wages_card():
    body = ""
    for scope in ("sm", "cb"):
        items = CEN if scope == "both" else [c for c in CEN if c[0] == scope]
        inner = ""
        for k, name, _ in items:
            w = WG[k]; ok = w["hrs"] <= w["band"][0] + 0.005; md = WB.month_dollars(name)
            kk = lambda x: f"${x/1000:.0f}k"; ov = md["over"]
            mline = (f'<div class="mk-status"><b>{WB.MONTH} so far</b> ({md["nd"]} of {WB.OPEN_DAYS} open days): rostering {md["pace"]:.0f} hrs a day, heading for <b>{kk(md["heading"])}</b> '
                     f'against the finance team’s {kk(md["fw"])} — <b style="color:{"#a33a2a" if ov > 500 else "#6E8B57"}">{("+" if ov >= 0 else "−") + kk(abs(ov))}</b>. '
                     + (f'To land on forecast: {md["land"]:.0f} hrs a day for the {md["left"]} days left.' if md["left"] else "") + '</div>') if md["nd"] else ""
            icon = "✅" if w["oct"] <= 55 else "⚠️" if w["oct"] <= 60 else "⛔"
            inner += (f'<div class="mk-row"><div class="mk-status">{"<b>"+name+"</b> · " if scope=="both" else ""}{icon} October <b>{w["oct"]}%</b> against 55%. '
                      f'Paid hours {w["hrs"]:.2f} per child, {"on track" if ok else "off track"} for the {w["band"][1]} band ({w["band"][0]:.2f}). '
                      f'Finance team forecast: {WB.MON} {WB.F[name]["w2r"][WB.MI]:.0f}%.</div>{mline}</div>')
        body += f'<div class="mk-c {scope}">{inner}</div>'
    ex = "".join(wages_detail(k, name, pl_) for k, name, pl_ in CEN)
    return card("Wages", "Last full month · provisional", body + '<p class="mk-tag">Hours bands proposed, not yet adopted. This month = Owna roster hours × October’s Xero cost per hour, against the finance team’s forecast (1 Dec draft).</p>', expand=ex)
# ---------- funding
def fund_card():
    fl = FEED["funding"]; cl = FEED["caae_line"]["monthly"]["forecast"]["cumulative_principal"]
    over = next(FEED["months"][i] for i, v in enumerate(cl) if v > FEED["caae_line"]["loan_limit_principal"])
    body = (f'<div class="mk-status">Loan passes the $1.9m limit in <b>{"December" if over=="Dec" else over}</b>. '
            f'Peak funding need <b>${fl["forecast"]["peak_unfunded_capital_need"]:,.0f}</b> w/e {fl["forecast"]["peak_week_ending"]} (Forecast); '
            f'${fl["target"]["peak_unfunded_capital_need"]:,.0f} w/e {fl["target"]["peak_week_ending"]} (Target).</div>'
            '<p class="mk-tag">Model update pending: the register names v3.3; Billy still holds the v3.2 feed. Figures change when the v3.3 feed is loaded.</p>')
    return card("Funding", "group · owner only", body, "Drawdown by month: to come", owner=True)
# ---------- to fix
def bulk13(name):
    wk13 = [LASTMON - dt.timedelta(7 * i) for i in range(13)]
    return sum(max(wk_tot(name, "enqb", w) - wk_tot(name, "enq", w), 0) for w in wk13)
def reasons13(name):
    d0 = LASTMON - dt.timedelta(7 * 12); d1 = LASTMON + dt.timedelta(6); n = rec = 0
    for (c, d, k), v in list(EV.items()):
        if c == name and k.startswith("ly:") and d0 <= d <= d1:
            n += v[1]; rec += v[1] if k[3:] not in ("not recorded", "unknown") else 0
    return n, rec
def fix_card():
    body = ""; ex = ""
    for k, name, _ in CEN:
        pf = PFm.PF[name]; past, nodate, nodays = (pf.get(t, (0, 0))[0] for t in ("past", "no date", "no days"))
        n, rec = reasons13(name); bulk = bulk13(name)
        tno = MSP.get((name, "now", "tno"), (0, 0))[0]; ono = MSP.get((name, "now", "ono"), (0, 0))[0]
        oddn, stale = odd_counts(name)
        cto = sum(v[0] for (c, p_, kk), v in MSP.items() if c == name and p_ == "now" and kk.startswith("ctm|") and kk[4:].lower() in ("other", "not recorded", "unknown"))
        G = [("Kirsty", "LineLeader", "Bookings ahead with an odd time, child count or no child details", oddn),
             ("Kirsty", "LineLeader", "Booked families whose start date wanted has passed", stale),
             ("Kirsty", "LineLeader", "Tours past their date with no outcome, last 90 days", tno),
             ("Kirsty", "LineLeader", "Orientations past their date with no outcome, last 90 days", ono),
             ("Kirsty", "LineLeader", "Enquiries with contact type “Other”, since March", cto),
             ("Centre admin", "Owna", "Pending: start date passed, child not started", past),
             ("Centre admin", "Owna", "Pending: no start date recorded", nodate),
             ("Centre admin", "Owna", "Pending: no booked days recorded", nodays),
             ("Centre manager", "Owna", "Leavers with no reason recorded, last 13 weeks", n - rec)]
        tot = sum(g[3] for g in G); by = defaultdict(float)
        for o, _, _, v in G: by[o] += v
        body += (f'<div class="mk-c {k}"><div class="mk-status"><b>{tot:g}</b> record{"" if tot == 1 else "s"} to fix: '
                 + ", ".join(f'{v:g} for {"the centre manager" if o == "Centre manager" else o if o == "Kirsty" else "centre admin"}' for o, v in by.items()) + '.</div>'
                 '<table class="mk-t mk-adm"><tr><th>What is missing or late</th><th>Owner</th><th>Open</th></tr>'
                 + "".join(f'<tr><td>{lab}</td><td>{o}<div class="mk-of">{sysn}</div></td><td><b>{v:g}</b></td></tr>' for o, sysn, lab, v in G) + '</table>'
                 + (f'<p class="mk-wait"><b>Entered late:</b> {bulk:g} enquiries in the last 13 weeks were keyed in bulk, so they are left out of the trend and the conversion rates.</p>' if bulk else '') + '</div>')
        ex += (f'<div class="mk-c {k}">' + notes(['Entering each enquiry on the day keeps it in the trend and the conversion rates.'], "Entered late") + notes(['Starters with no orientation recorded (Kirsty for the first, the centre for the second).',
                                                  'Family feedback not entered after a tour or orientation (whoever ran it).', 'Applications not pulled through within 5 business days (centre admin, Owna).',
                                                  'School leavers with no finish date (centre admin, Owna).', 'Enquiries waiting for first contact (Kirsty).'], "Counts still to come")
               + notes(['Each line is something not yet recorded, or recorded late, with the person who owns it. Ownership is proposed and to be confirmed.',
                        f'Pending records are as at {PFm.SNAP}. Record numbers by family code are requested from Dima.']) + '</div>')
    return card("Data fixes", "", body, expand=ex)
def card(title, sub, body, more="", owner=False, go=None, expand=None):
    x = (f'<div class="mk-x" hidden><button class="mk-back" type="button">‹ Back</button>{expand}</div><button class="mk-tog" type="button">Notes</button>') if expand else ""
    m = f'<button class="mk-more" data-go="{go}">{more}</button>' if go else ""
    return (f'<div class="mk-card{" own" if owner else ""}"><button class="mk-hb" type="button"><h2>{title}</h2><i>▾</i></button>'
            f'<div class="mk-b" hidden>{"<div class=mk-subt>"+sub+"</div>" if sub else ""}<div class="mk-main">{body}</div>{x}{m}</div></div>')
EXTRA_CSS = f"""
.mk{{padding:0 16px 24px;color:{INK}}}
.mk-top{{display:flex;justify-content:space-between;align-items:baseline;margin:4px 2px 10px}} .mk-top h1{{font-size:26px;margin:0}} .mk-top span{{font-size:13px;opacity:.7}}
.mk-sw{{display:flex;gap:8px;margin:14px 0 16px}} .mk-sw button{{flex:1;border:2px solid {EARTH};background:transparent;color:{EARTH};border-radius:999px;padding:8px 4px;font-weight:800;font-size:14px;font-family:inherit}}
.mk-sw button.on{{background:{EARTH};color:#FBF6EE}}
.mk-card{{background:#fff;border-radius:16px;padding:16px 16px 10px;margin:0 0 14px;box-shadow:0 1px 3px rgba(0,0,0,.06)}} .mk-card.own{{border:1.5px dashed {SKY}}}
.mk-h{{margin:0 0 8px}} .mk-h h2{{font-size:20px;margin:0;color:{EARTH};line-height:1.15}} .mk-h span{{display:block;font-size:12px;opacity:.6;margin-top:2px}}
.mk-status{{font-size:14.5px;line-height:1.4;margin:2px 0 8px}} .mk-sub{{font-weight:400;opacity:.65;font-size:12px}}
.mk-row{{padding:4px 0 6px;border-top:1px solid rgba(0,0,0,.06)}} .mk-row:first-child{{border-top:0}}
.mk-t{{width:100%;border-collapse:collapse;font-size:13px;margin:2px 0 6px}} .mk-t th{{font-size:11px;font-weight:600;opacity:.6;text-align:right;padding:2px 4px}} .mk-t th:first-child{{text-align:left}}
.mk-t td{{padding:5px 4px;text-align:right;border-top:1px solid rgba(0,0,0,.06)}} .mk-t td:first-child{{text-align:left}} .mk-t small{{opacity:.55}}
.mk-t tr.tot td{{font-weight:800;border-top:1.5px solid rgba(0,0,0,.25)}} .mk-t .pos{{color:{SAGE};font-weight:800}} .mk-t .neg{{color:#a33a2a;font-weight:800}}
.mk-foot{{font-size:12.5px;opacity:.8;margin:2px 0 4px}} .mk-tag{{font-size:11px;background:#FDF0C8;border-radius:8px;padding:5px 8px;margin:6px 0 2px;color:#7a3f17;font-weight:700}}
.mk-more{{display:block;width:100%;background:none;border:0;font-family:inherit;cursor:pointer;text-align:right;font-size:13px;font-weight:800;color:{EARTH};padding:6px 0 2px}}
.mk-leg{{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:11px;margin:2px 0 6px;opacity:.85}} .mk-leg i{{display:inline-block;width:14px;height:3px;vertical-align:middle;margin-right:4px}}
.mk-svg{{width:100%;height:auto;display:block}} .pd-ar.up{{color:{SAGE}}} .pd-ar.dn{{color:#a33a2a}} .pd-ar.lvl{{opacity:.6}}
.mk .mk-c{{display:none}} .mk[data-c=both] .mk-c.both, .mk[data-c=sm] .mk-c.sm, .mk[data-c=cb] .mk-c.cb{{display:block}}
.mk-note{{font-size:11.5px;opacity:.6;text-align:center;margin-top:8px}}
"""

EXTRA_CSS += ".mk-more.off{opacity:.45} .mk-other{display:flex;gap:8px;justify-content:center;font-size:12.5px;margin:4px 0 0} .mk-other button{background:none;border:1px solid rgba(0,0,0,.15);border-radius:999px;padding:5px 10px;font-family:inherit;color:inherit}"
EXTRA_CSS += " .mk-tr{text-align:center!important;width:28px;font-size:12px} .mk-tr.up{color:#6E8B57} .mk-tr.dn{color:#a33a2a} .mk-tr.lvl{opacity:.4}"
EXTRA_CSS += " #home .hero{padding-top:18px;padding-bottom:18px;min-height:0} #home .hero .logo{height:84px;width:auto} #home .hello{font-size:26px}"
EXTRA_CSS += " .mk-so td:first-child{white-space:normal} .mk-so .mk-of{display:block} .mk-fw td,.mk-fw th{padding:4px 3px;font-variant-numeric:tabular-nums} .mk-fw td:first-child{white-space:nowrap} .mk-cal{display:flex;gap:12px;padding:10px 0;border-top:1px solid rgba(43,35,32,.1)} .mk-cal:first-of-type{border-top:0} .mk-cd{flex:0 0 46px;text-align:center;border-radius:12px;padding:6px 0;background:#f6efe4;align-self:flex-start} .mk-cd span{display:block;font-size:10.5px;font-weight:800;text-transform:uppercase;letter-spacing:.05em;color:#A45823;line-height:1.2} .mk-cd b{display:block;font-family:Fredoka,Nunito,sans-serif;font-size:22px;font-weight:600;line-height:1.05;color:#2B2320} .mk-cal.first .mk-cd{background:#A45823} .mk-cal.first .mk-cd span,.mk-cal.first .mk-cd b{color:#FBF6EE} .mk-ce{flex:1 1 auto;min-width:0} .mk-ev{display:flex;gap:10px;padding:6px 0 6px 10px;border-left:4px solid #6E8B57;border-radius:2px;margin:0 0 6px;background:rgba(110,139,87,.07)} .mk-ev.t1{border-left-color:#d9a400;background:rgba(217,164,0,.08)} .mk-ev.t2{border-left-color:#A45823;background:rgba(164,88,35,.07)} .mk-ev:last-child{margin-bottom:0} .mk-et{flex:0 0 48px;font-weight:800;font-size:14px;line-height:1.3} .mk-et small{font-weight:600;font-size:10.5px;opacity:.65;margin-left:1px} .mk-ed{flex:1 1 auto;min-width:0;font-size:13.5px;line-height:1.3;padding-right:6px} .mk-ed b{display:block} .mk-ed span{display:block;font-size:12px;opacity:.7} .mk-ed em{display:block;font-style:normal;font-size:11.5px;font-weight:700;color:#a33a2a;margin-top:2px} .mk-nil{font-size:13px;opacity:.45;padding:12px 0 0} .mk-mini{display:block;margin-top:3px} .mk-odd{font-size:11.5px;color:#a33a2a;font-weight:700;margin-top:2px} .mk-next{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:#A45823;margin-top:14px} .mk-day{font-weight:800;font-size:13px;margin:10px 0 2px;color:#2B2320} .mk-bk{list-style:none;margin:0 0 4px;padding:0;font-size:13.5px;line-height:1.35} .mk-bk li{padding:5px 0 5px 10px;border-left:3px solid #6E8B57;margin:3px 0} .mk-bk li.t1{border-left-color:#d9a400} .mk-bk li.t2{border-left-color:#A45823} .mk-bk li b{display:inline-block;min-width:62px} .mk-bk li span{opacity:.7} .mk-dwt td:nth-child(n+3),.mk-dwt th:nth-child(n+3){width:40px} .mk-dwt td:nth-child(2){width:80px;padding:3px 2px} .mk-dwt .mk-mini{margin:0} .mk-dwt th{white-space:normal;line-height:1.15} .mk-adm td:nth-child(2){font-size:11.5px;white-space:nowrap;opacity:.8} .mk-status br{display:block;margin-bottom:4px} .mk-sec{font-family:Fredoka,Nunito,sans-serif;font-weight:600;font-size:17px;color:#A45823;margin:18px 0 6px;padding-top:12px;border-top:1px solid rgba(43,35,32,.12)} .mk-lvl td{padding-top:9px;padding-bottom:9px} .mk-lvl td:first-child{font-weight:800} .mk-lvl small{font-weight:400;opacity:.6} .mk-of{font-size:10.5px;font-weight:400;opacity:.65;white-space:nowrap} .mk-wait{font-size:13px;line-height:1.4;background:#f6efe4;border-radius:10px;padding:8px 10px;margin:10px 0 2px} .mk-notes{margin:10px 0 2px} .mk-notes .mk-ul{font-size:12.5px;line-height:1.4;margin-top:4px;list-style:disc;padding-left:18px} .mk-notes .mk-ul li{margin:0 0 5px} .mk-pt{display:flex;margin:10px 0 4px;border:1.5px solid #A45823;border-radius:10px;overflow:hidden} .mk-pt button{flex:1 1 auto;font:inherit;font-weight:800;font-size:12.5px;padding:7px 3px;white-space:nowrap;border:0;background:transparent;color:#A45823;cursor:pointer} .mk-pt button.on{background:#A45823;color:#FBF6EE} .mk-none{font-size:11.5px;opacity:.6;margin-top:3px;font-weight:400} .mk-leg i.dash{background:none;border-top:2px dashed #2b2622;height:0;opacity:.75} .mk-leg.sq i{width:9px;height:9px;border-radius:2px} .mk-sublbl{font-size:12.5px;font-weight:800;margin:12px 0 2px;opacity:.8} .mk-spark{width:160px;margin-top:4px} .mk-src td,.mk-src th{padding:5px 3px;font-variant-numeric:tabular-nums} .mk-src td:first-child{white-space:nowrap} .mk-dot{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;vertical-align:0} .mk-t td{vertical-align:middle}"
EXTRA_CSS += " .mk-tog{display:block;width:100%;background:#f6efe4;border:0;border-radius:10px;padding:8px;margin:8px 0 2px;font-family:inherit;font-weight:800;color:#A45823;font-size:13.5px} .mk-tog.open span{display:inline-block;transform:rotate(180deg)} .mk-x{padding-top:4px} .mk-ul{margin:2px 0 6px;padding-left:4px;list-style:none;font-size:14px;line-height:1.6} body[data-c=sm] .wc.cb, body[data-c=cb] .wc.sm{display:none} .mk-fl{display:inline-block;background:#a33a2a;color:#fff;border-radius:999px;font-size:9px;width:13px;height:13px;line-height:13px;text-align:center;font-weight:800} .mk.wg{padding-top:4px}"
EXTRA_CSS += " .mk-hb{display:flex;width:100%;justify-content:space-between;align-items:center;background:none;border:0;padding:2px 0;font-family:inherit;cursor:pointer;text-align:left} .mk-hb h2{font-size:21px;margin:0;color:#A45823} .mk-hb i{font-style:normal;color:#A45823;font-size:16px;transition:transform .2s} .mk-hb.open i{transform:rotate(180deg)} .mk-b{padding-top:6px} .mk-subt{font-size:12px;opacity:.6;margin:0 0 8px} .mk-card{padding:14px 16px}"
EXTRA_CSS += " .mk-card{scroll-margin-top:8px} .mk-cap{font-size:12.5px;opacity:.75;margin:6px 0 2px} .mk-dn{display:flex;align-items:center;gap:12px;margin:6px 0 8px} .mk-dn svg{flex:0 0 118px} .mk-dn ul{flex:1 1 auto;min-width:0;list-style:none;margin:0;padding:0;font-size:12.5px;line-height:1.25} .mk-dn li{display:flex;align-items:center;gap:6px;padding:2.5px 0} .mk-dn li i{flex:0 0 10px;height:10px;border-radius:3px} .mk-dn li span{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap} .mk-dn li b{flex:0 0 auto} .mk-dn li em{flex:0 0 30px;text-align:right;font-style:normal;opacity:.6;font-size:11.5px} .mk-tog[hidden]{display:none} .mk-back{display:block;background:#f6efe4;border:0;border-radius:10px;padding:7px 14px;margin:2px 0 6px;font-family:inherit;font-weight:800;color:#A45823;font-size:13.5px} .mk-tog{padding:7px;margin:6px 0 0} .mk-days{border:0;gap:6px;overflow:visible;margin:6px 0 8px} .mk-days button{position:relative;flex:1 1 0;background:#f6efe4;border-radius:12px;padding:6px 0 5px;color:#2B2320} .mk-days button span{display:block;font-size:10.5px;font-weight:800;text-transform:uppercase;letter-spacing:.05em;color:#A45823;line-height:1.2} .mk-days button b{display:block;font-family:Fredoka,Nunito,sans-serif;font-size:21px;font-weight:600;line-height:1.1} .mk-days button em{display:flex;justify-content:center;gap:3px;font-style:normal;margin-top:3px;min-height:16px} .mk-days u{text-decoration:none;font-size:10.5px;font-weight:800;color:#fff;min-width:16px;height:16px;line-height:16px;border-radius:8px;background:#6E8B57} .mk-days u.c1{background:#d9a400} .mk-days u.c2{background:#A45823} .mk-days u.c9{background:none;color:#2B2320;opacity:.35} .mk-days s{position:absolute;top:-3px;right:-2px;text-decoration:none;background:#a33a2a;color:#fff;border-radius:999px;font-size:9px;font-weight:800;width:14px;height:14px;line-height:14px} .mk-days button.on{background:#A45823;color:#FBF6EE} .mk-days button.on span{color:#FBF6EE} .mk-dayp{min-height:96px} .mk-dh{font-size:12.5px;font-weight:800;opacity:.8;margin:0 0 6px} .mk-mev summary{font-size:13px;font-weight:800;color:#A45823;padding:4px 0;cursor:pointer;list-style:none} .mk-mev[open] summary{display:none} .mk-mev .mk-ev:first-of-type{margin-top:6px}"
HOME = (f'<div class="mk" id="mk" data-c="sm">'
        f'<div class="mk-sw"><button class="on" data-s="sm">South Morang</button><button data-s="cb">Craigieburn</button></div>'
        f'{brief_card()}{conv_card()}{sources_card()}{pipe_card()}{occ_card()}{fix_card()}'
        f'</div>')
i = built.find('<div class="tiles">'); depth = 0; j = i
for m in re.finditer(r'<div\b|</div>', built[i:]):
    depth += 1 if m.group() == '<div' else -1
    if depth == 0: j = i + m.end(); break
JS = """<script>(function(){var mk=document.getElementById('mk');var N={sm:'South Morang',cb:'Craigieburn'};
function set(k,sync){mk.dataset.c=k;document.body.dataset.c=k;document.querySelectorAll('.wsw button').forEach(function(b){b.classList.toggle('on',b.dataset.s===k)});mk.querySelectorAll('.mk-sw button').forEach(function(b){b.classList.toggle('on',b.dataset.s===k)});
try{localStorage.setItem('bbw-centre',k==='sm'?'south-morang':'craigieburn')}catch(e){}
if(sync)document.querySelectorAll('.toggle button').forEach(function(b){if(b.textContent.trim()===N[k]&&b.getAttribute('aria-selected')!=='true')b.click()});}
document.querySelectorAll('.mk-sw button').forEach(function(b){b.onclick=function(){set(b.dataset.s,true)}});var HB=document.querySelectorAll('.mk-hb');HB.forEach(function(h){h.onclick=function(){var b=h.nextElementSibling,op=b.hidden;HB.forEach(function(o){o.nextElementSibling.hidden=true;o.classList.remove('open')});if(op){b.hidden=false;h.classList.add('open');mk.style.paddingBottom='80vh';h.parentNode.scrollIntoView({block:'start'})}else{mk.style.paddingBottom=''}}});
function nt(c,on){c.querySelector('.mk-main').hidden=on;c.querySelector('.mk-x').hidden=!on;c.querySelector('.mk-tog').hidden=on;c.scrollIntoView({block:'start'})}
document.querySelectorAll('.mk-tog').forEach(function(t){t.onclick=function(){nt(t.closest('.mk-card'),true)}});document.querySelectorAll('.mk-back').forEach(function(t){t.onclick=function(){nt(t.closest('.mk-card'),false)}});
var c='sm';try{if(localStorage.getItem('bbw-centre')==='craigieburn')c='cb'}catch(e){}set(c,true);})();</script>"""
out = built[:i] + HOME + built[j:]

out = out.replace('</head>', f'<style>{EXTRA_CSS}</style></head>', 1).replace('</body>', JS + '</body>', 1)
open(sys.argv[2], 'w').write(out); print("ok", len(out), DAY, WK)
