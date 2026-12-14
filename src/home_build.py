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
def sowhat(head, dots=()): return f'<div class="mk-status mk-h1">{head}</div>' + (('<ul class="mk-pts">' + "".join(f"<li>{d}</li>" for d in dots[:3]) + '</ul>') if dots else "")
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
        odd5 = sum(1 for w, typ, n, ages, exp in in5 if odd(w, n, exp)); per = [(sum(1 for x in in5 if x[0].date() == dd), dd) for dd in W5]; top = max(per, key=lambda t: t[0])
        up = f'<b>Next 5 working days:</b> {plural(len(in5), "booking")}.' if in5 else '<b>Next 5 working days:</b> nothing booked.'
        updots = ([f'{plural(c5[0], "tour")}, {c5[1]:g} first and {c5[2]:g} second orientations.'] if in5 else []) + ([f'Busiest day: {top[1]:%a} {top[1].day} {top[1]:%b}, {plural(top[0], "booking")}.'] if top[0] > 1 else []) + ([f'⚠️ {plural(odd5, "booking")} to check in LineLeader.'] if odd5 else [])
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
            snap = ''; tot = 0
        ho = wk_tot(name, "o1", THISMON); hol = wk_tot(name, "o1", LASTMON)
        updots += [f'Beyond that: {tot:g} more booked.' if tot else 'Nothing booked beyond these 5 days.']
        lst = sowhat(up, updots) + snap + leg + cal
        # day, week and trend
        D10 = []; d_ = DAY
        while len(D10) < 10:
            if d_.weekday() < 5: D10.append(d_)
            d_ -= dt.timedelta(1)
        D10 = D10[::-1]
        rows = ""; tdots = []
        for code, lab, j, lower in (("enq", "Enquiries", 0, False), ("tc", "Toured", 0, False), ("pe", "Applications", 0, False), ("ec", "Enrolled", 0, False), ("o1", "First orientations", 0, False),
                                    ("st", "Started (spots)", 0, False), ("lo", "Left (spots)", 0, True), ("ls", "Left for school (spots)", 0, True)):
            wk = wk_tot(name, code, THISMON, j); u = usual(name, code, j); exp_ = u * days_in / 5
            cls = "lvl" if abs(wk - exp_) <= 0.5 else ("up" if (wk > exp_) != lower else "dn")
            arr = "●" if cls == "lvl" else ("▲" if wk > exp_ else "▼")
            if cls != "lvl": tdots.append((cls == "up", -abs(wk - exp_), f'{lab.replace(" (spots)", "")}: {wk:g}, {"above" if wk > exp_ else "below"} the usual {u:.1f}.'))
            rows += f'<tr><td>{lab}</td><td>{mini([ev(name, [d_], code, j) for d_ in D10], col=RED if lower else SAGE, W=76)}</td><td>{y(code, j):g}</td><td><b>{wk:g}</b></td><td>{u:.1f}</td><td class="mk-tr {cls}">{arr}</td></tr>'
        nw = wk_tot(name, "st", THISMON) - wk_tot(name, "lo", THISMON) - wk_tot(name, "ls", THISMON); nu = usual(name, "st") - usual(name, "lo") - usual(name, "ls"); ne = nu * days_in / 5
        ncls = "lvl" if abs(nw - ne) <= 0.5 else "up" if nw > ne else "dn"
        netd = [ev(name, [d_], "st") - ev(name, [d_], "lo") - ev(name, [d_], "ls") for d_ in D10]
        rows += f'<tr class="tot"><td>Net movement (spots)</td><td>{mini(netd, True, W=76)}</td><td>{sgn(net_y) if net_y else "0"}</td><td>{sgn(nw) if nw else "0"}</td><td>{sgn(nu, ".1f")}</td><td class="mk-tr {ncls}">{"●" if ncls == "lvl" else "▲" if ncls == "up" else "▼"}</td></tr>'
        tbl = (f'<table class="mk-t mk-dwt"><tr><th></th><th>10 days</th><th>{DAY:%a}</th><th>Week so far</th><th>Usual week</th><th></th></tr>{rows}</table>')
        thead = f'<b>Week so far:</b> net {sgn(nw) if nw else "0"} spots; usual {sgn(nu, ".1f")}.'
        tmsg = sowhat(thead, [t for *_, t in sorted(tdots)[:3]] or ['Every step is at its usual pace.'])
        # yesterday: the last working day before the snapshot, step by step against a usual day
        YD = TODAY - dt.timedelta(1)
        while YD.weekday() > 4: YD -= dt.timedelta(1)
        yv = lambda code, j=0: ev(name, [YD], code, j)
        ynet = yv("st") - yv("lo") - yv("ls"); yrows = ""; anyy = False
        for code, lab, lower in (("enq", "Enquiries", False), ("tc", "Toured", False), ("pe", "Applications", False), ("ec", "Enrolled", False), ("o1", "First orientations", False),
                                 ("st", "Started (spots)", False), ("lo", "Left (spots)", True), ("ls", "Left for school (spots)", True)):
            v = yv(code); u = usual(name, code) / 5; anyy = anyy or bool(v)
            cls = "lvl" if abs(v - u) <= 0.5 else ("up" if (v > u) != lower else "dn")
            yrows += f'<tr><td>{lab}</td><td><b>{v:g}</b></td><td>{u:.1f}</td><td class="mk-tr {cls}">{"●" if cls == "lvl" else "▲" if v > u else "▼"}</td></tr>'
        yrows += f'<tr class="tot"><td>Net movement (spots)</td><td><b>{sgn(ynet) if ynet else "0"}</b></td><td>{sgn(nu / 5, ".1f")}</td><td></td></tr>'
        yhead = f'<b>{YD:%a} {YD.day} {YD:%b}:</b> ' + (f'net {sgn(ynet) if ynet else "0"} spots.' if anyy else 'nothing recorded.')
        ydots = [f'Enquiries {yv("enq"):g}, toured {yv("tc"):g}.', f'Applications {yv("pe"):g}, enrolled {yv("ec"):g}, orientations {yv("o1"):g}.',
                 f'Started {yv("st"):g} spots, left {yv("lo") + yv("ls"):g}.'] if anyy else ['A quiet day may mean nothing was entered.']
        ytbl = f'<table class="mk-t mk-ydt"><tr><th></th><th>{YD:%a} {YD.day}</th><th>Usual day</th><th></th></tr>{yrows}</table>'
        body += (f'<div class="mk-c {k}"><div class="mk-row">' + tabs([("y", "Yesterday"), ("u", "Coming up"), ("t", "Trend")], "d")
                 + panes([("y", sowhat(yhead, ydots) + ytbl), ("u", lst), ("t", tmsg + tbl)], "", "d") + '</div></div>')
        ex += f'<div class="mk-c {k}">' + notes([
                                                  
                                                  '⚠️ Record looks wrong; counted in Data fixes.',
                                                  '<b>Usual week:</b> average of the 12 weeks before.',
                                                  '<b>Usual day:</b> the usual week divided by 5.',
                                                  '<b>Yesterday:</b> the last working day before today.',
                                                  
                                                  'A quiet day may mean nothing was entered.']) + '</div>'
    return card("Daily brief", "", body, expand=ex)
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
    if lo >= 0: g += f'<line x1="{L}" y1="{Y(0)+.6:.1f}" x2="{W-R}" y2="{Y(0)+.6:.1f}" stroke="{INK}" stroke-width=".7" opacity=".3"/>'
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
def nolvl(lab): return ""   # weekly view: Opening, Closing and day changes exist by month only, so the row is left out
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
PDEF = ['Enquiries keyed in bulk are left out.', 
        '<b>Applications:</b> Owna enrolment forms received.', '<b>Enrolled:</b> pulled into Owna; $50 charged.',
        '<b>Orientations:</b> first orientation completed.', 
        '<b>Started:</b> booked days a week of new starters.',
        ]
def pipe_week(name):
    rows = ""; S = {}
    for code, lab in PROWS:
        wks, v, roll = wseries(name, code); S[code] = v
        rows += prow(lab, v, roll, sum(v[:-1]) / 12, col=SAGE, labs=wlabs(wks))
    we = LASTMON + dt.timedelta(6); a = sum(S["st"][:-1]) / 12
    u_ = lambda c: sum(S[c][:-1]) / 12
    head = sowhat(f'<b>Started: {S["st"][-1]:g} spots</b> last week; usual {a:.1f}.', [f'{l_}: {S[c][-1]:g}; usual {u_(c):.1f}.' for c, l_ in (("enq", "Enquiries"), ("tc", "Toured"), ("ec", "Enrolled"))])
    return head, TBL(f'Week to {we.day} {we:%b}', 'Week', rows), notes(PDEF)
def pipe_month(name):
    ms = months12(name); g = mget(name); rows = ""; S = {}
    for code, lab in PROWS:
        v = [g(m, code) for m in ms]; S[code] = v; avg = sum(v) / len(v)
        rows += prow(lab, v, [avg] * len(v), avg, col=SAGE, labs=mlabs(ms))
    mo = dt.date.fromisoformat(ms[-1] + "-01"); m0 = dt.date.fromisoformat(ms[0] + "-01"); a = sum(S["st"]) / len(ms)
    u_ = lambda c: sum(S[c]) / len(ms)
    head = sowhat(f'<b>Started: {S["st"][-1]:g} spots</b> in {mo:%B}; usual {a:.1f}.', [f'{l_}: {S[c][-1]:g}; usual {u_(c):.1f}.' for c, l_ in (("enq", "Enquiries"), ("tc", "Toured"), ("ec", "Enrolled"))])
    opened = ['Opening intake lifts the early averages.'] if g(ms[0], "op") == 0 else []
    return head, TBL(f'{mo:%B %y}', 'Month', rows), notes(PDEF + opened + [
                                                                          'Early bars are low: LineLeader began in 2026.'])
CSTEPS = [("Enquiry → Enrolled", 6, 2), ("Enquiry → Toured", 4, 2), ("Toured → Applied", 5, 4), ("Applied → Enrolled", 6, 5), ("Enrolled → Started", 7, 6)]
def cohort_table(name, FJ, keep=lambda m: True):
    """Cross-check: what each month's enquiries became (by month of enquiry). Months under 8 weeks old carry no rate."""
    R = [r for r in FJ["rows"] if r[0] == name and r[1] >= "2026-03" and r[2] > 0 and keep(r[1])][-9:]
    tr = ""
    for _, m, enq, tb, tou, fp, ec, st, conv in R:
        mo = dt.date.fromisoformat(m + "-01")
        tr += f'<tr><td>{mo:%b}{"*" if conv else ""}</td><td>{enq}</td><td>{tou}</td><td>{fp}</td><td>{ec}</td><td>{st}</td><td><b>{"…" if conv else f"{100*ec/enq:.0f}%"}</b></td></tr>'
    if not R: return '<div class="mk-sublbl">What each month’s enquiries became</div><p class="mk-foot">No enquiries in this period yet.</p>'
    return ('<div class="mk-sublbl">What each month’s enquiries became</div>'
            f'<table class="mk-t mk-src"><tr><th>Enquired</th><th>Enq</th><th>Toured</th><th>Applied</th><th>Enrolled</th><th>Started</th><th>Conv</th></tr>{tr}</table>'
            + ('<p class="mk-foot">*Under 8 weeks old: still deciding, so no rate yet.</p>' if any(r[8] for r in R) else ''))
# ---------- conversion: timing between steps, where families drop out, what is waiting (kpi/conv.json, CONVERSION.md)
CV = json.load(open(SRC / "kpi/conv.json"))
CVD = defaultdict(dict)
for g_, c_, m_, k_, a_, b_, x_, d_ in CV["rows"]: CVD[(c_, g_)][(m_, k_)] = (a_ or 0, b_ or 0, x_, d_)
SINCE = "2026-12"   # the enrolment team restructure took effect 1 Dec 26: everything is read as since then against the six months before
MIN_BASE, MIN_GAP = 20, 3   # no arrow unless the recent period has 20 families and the gap is worth 3 of them
def cv_flag(nr, dr, nb, db, lower=False):
    if dr < MIN_BASE or not db: return "lvl", "●"
    gap = (nr / dr - nb / db) * dr
    if abs(gap) < MIN_GAP: return "lvl", "●"
    good = (gap > 0) != lower
    return ("up", "▲") if good else ("dn", "▼")
def cv_bars(vals, solid=0, cur=None, W=160, H=24, labs=None):
    """Monthly bars, the recent months solid; an outlined bar for the month to date."""
    allv = [v for v in vals + ([cur] if cur is not None else []) if v is not None]
    hi = max(allv + [1]) * 1.1; n = len(vals) + (1 if cur is not None else 0); bw = (W - 8) / n; g = ""
    for i, v in enumerate(vals + ([cur] if cur is not None else [])):
        if v is None: continue
        h = max((H - 4) * v / hi, 1.2); x = 4 + i * bw + bw * .15; last = cur is not None and i == n - 1
        g += (f'<rect x="{x:.1f}" y="{H-1-h:.1f}" width="{bw*.7:.1f}" height="{h:.1f}" rx="2" fill="{EARTH}" fill-opacity=".25" stroke="{EARTH}" stroke-width="1.2" stroke-dasharray="2 1.5"/>' if last else
              f'<rect x="{x:.1f}" y="{H-1-h:.1f}" width="{bw*.7:.1f}" height="{h:.1f}" rx="2" fill="{EARTH if i >= len(vals) - solid else SAGE}" opacity="{1 if i >= len(vals) - solid else .5}"/>')
    if labs:
        g += f'<text x="4" y="{H+9}" font-size="8.5" fill="{INK}" opacity=".55">{labs[0]}</text><text x="{W-4-(bw if cur is not None else 0):.0f}" y="{H+9}" font-size="8.5" text-anchor="end" fill="{INK}" opacity=".9" font-weight="700">{labs[1]}</text>'
        return f'<svg viewBox="0 0 {W} {H+11}" class="mk-svg">{g}</svg>'
    return f'<svg viewBox="0 0 {W} {H}" class="mk-svg">{g}</svg>'
def dur(mins):
    if mins is None or mins < 0: return "–"
    if mins < 90: return f"{mins:.0f} min"
    if mins < 36 * 60: return f"{mins/60:.0f} hrs"
    return f"{mins/1440:.1f} days"
def dys(d): return "–" if d is None else "same day" if d < 0.5 else f"{d:g} day{'' if d == 1 else 's'}"
def conv_block(name):
    cur = f"{TODAY:%Y-%m}"; G = lambda g_: CVD[(name, g_)]
    allm = sorted({m for (m, k) in G("c1")}); done = [m for m in allm if m < cur]
    rec = [m for m in allm if m >= SINCE]; bef = [m for m in done if m < SINCE][-6:]; NP = len([m for m in done if m >= SINCE])
    ml = lambda m: f"{dt.date.fromisoformat(m + '-01'):%b}"
    since = f"Since 1 {ml(SINCE)}"; d0 = [m for m in done if m >= bef[0]]
    span = lambda ms: ml(ms[0]) if len(ms) == 1 else f"{ml(ms[0])} to {ml(ms[-1])}"
    curl = ml(cur) + " so far"; LB = (ml(d0[0]), ml(d0[-1]))
    pct = lambda n, d: f"{100*n/d:.0f}%" if d else "–"
    def row(lab, cap, bars, nr, dr, nb, db, lower=False, unit="on time"):
        cls, ar = cv_flag(nr, dr, nb, db, lower)
        few = '<div class="mk-of">too few to judge</div>' if dr < MIN_BASE else ""
        return (f'<tr><td>{lab}<div class="mk-of mk-cap1">{cap}</div></td>'
                f'<td><b>{pct(nr, dr)}</b><div class="mk-of">{nr:g} of {dr:g}</div></td><td>{pct(nb, db)}<div class="mk-of">{nb:g} of {db:g}</div></td><td class="mk-tr {cls}">{ar}</td></tr>')
    # ---- timing
    fc = G("fc"); fcm = G("fcm"); c3 = G("c3"); sp = G("spd")
    S = lambda d, ms, i, k="": sum((d.get((m, k)) or (0, 0, 0, 0))[i] or 0 for m in ms)
    fcs = lambda m: (100 * fc[(m, "")][3] / fc[(m, "")][0]) if fc.get((m, "")) and fc[(m, "")][0] else None
    last = done[-1]
    trows = row("First reply within 24 hours", f'<b>{dur(fcm.get((rec[-1], ""), (None,))[0])}</b> now · {dur(sorted(fcm.get((m, ""), (0,))[0] for m in bef)[len(bef) // 2])} before',
                cv_bars([fcs(m) for m in d0], solid=NP, cur=fcs(cur), labs=LB), S(fc, rec, 3), S(fc, rec, 0), S(fc, bef, 3), S(fc, bef, 0), unit="in time")
    def step(lab, code, target):
        md = lambda m: (sp.get((m, code)) or (0, 0, None, None))[2]
        pv = sorted(x for x in (md(m) for m in bef) if x is not None); pre_t = pv[len(pv) // 2] if pv else None
        qv = [x for x in (md(m) for m in rec) if x is not None]; post_t = qv[-1] if qv else None
        cap = f'<b>{dys(post_t)}</b> now · {dys(pre_t)} before'
        return row(lab, cap, cv_bars([md(m) for m in d0], solid=NP, cur=md(cur), labs=LB), S(sp, rec, 1, code), S(sp, rec, 0, code), S(sp, bef, 1, code), S(sp, bef, 0, code))
    trows += step("Enquiry → tour booked", "enquiry_m1", "next working day")
    fus = lambda m: (100 * c3[(m, "")][3] / c3[(m, "")][2]) if c3.get((m, "")) and c3[(m, "")][2] else None
    trows += row("Follow-up after the tour", "within 2 working days", cv_bars([fus(m) for m in d0], solid=NP, cur=fus(cur), labs=LB), S(c3, rec, 3), S(c3, rec, 2), S(c3, bef, 3), S(c3, bef, 2))
    trows += step("Tour → application", "m1_m2", "2 working days after the tour")
    trows += step("Application → enrolled", "m2_m3", "5 working days")
    trows += step("Enrolled → started", "m3_m4", "the start date the family asked for")
    spm = lambda code: (sp.get((rec[-1], code)) or (0, 0, None, None))[2]
    timing = (sowhat(f'<b>{since}:</b> {S(fc, rec, 3):g} of {S(fc, rec, 0):g} replies within 24 hours.', [f'Before: {S(fc, bef, 3):g} of {S(fc, bef, 0):g} ({pct(S(fc, bef, 3), S(fc, bef, 0))}), {span(bef)}.',
                     f'Tour follow-up: {S(c3, rec, 3):g} of {S(c3, rec, 2):g}; before {pct(S(c3, bef, 3), S(c3, bef, 2))}.', f'Application to enrolled: {dys(spm("m2_m3"))} typical since.'])
              + f'<table class="mk-t mk-cv"><tr><th>Done within target</th><th>{since}</th><th>{span(bef)}</th><th></th></tr>{trows}</table>')
    # ---- drop-outs: the same families, by the month they enquired, months old enough to judge
    c1, c2, c4, ls = G("c1"), G("c2"), G("c4"), G("loss")
    judged = [m for m in done if not (c4.get((m, "")) or (0, 0, 1))[2]]
    jr = rec; jb = [m for m in judged if m < SINCE][-6:]; early = any((c4.get((m, "")) or (0, 0, 1))[2] for m in jr)
    lost_at = lambda ms, stp: sum(v[0] for (m, k), v in ls.items() if m in ms and k.startswith(stp + "|"))
    blk = G("blk"); bk = S(blk, jr, 0); enq_r = S(c1, jr, 0)
    def drow(lab, nr, dr, nb, db, lost=None, open_=None, noflag=False, extra=""):
        cls, ar = cv_flag(nr, dr, nb, db); 
        if noflag or early: cls, ar = "lvl", "●"
        bits = ([f"{lost:g} lost"] if lost is not None else []) + ([f"{open_:g} still open"] if open_ is not None and open_ > 0 else []) + ([extra] if extra else [])
        return (f'<tr><td>{lab}<div class="mk-of mk-wrap">{" · ".join(bits)}</div></td><td><b>{pct(nr, dr)}</b><div class="mk-of">{nr:g} of {dr:g}</div></td>'
                f'<td>{pct(nb, db)}<div class="mk-of">{nb:g} of {db:g}</div></td><td class="mk-tr {cls}">{ar}</td></tr>')
    A = lambda d, i: (S(d, jr, i), S(d, jb, i))
    enq, tb, tp, tr = A(c1, 0), A(c1, 1), A(c1, 2), A(c1, 3); fp, ec, st = A(c2, 0), A(c2, 1), A(c2, 2); lat, oat = A(c3, 0), A(c3, 1)
    l0 = lost_at(jr, "enquiry_m1"); l2 = lost_at(jr, "m2_m3")
    bulky = bk >= 0.2 * enq[0] if enq[0] else False
    drows = (drow("Enquiry → tour booked", tb[0], enq[0], tb[1], enq[1], l0, enq[0] - tb[0] - l0, noflag=bulky, extra=(f"{bk:g} keyed in bulk" if bk else ""))
             + drow("Tour booked → toured", tr[0], tp[0], tr[1], tp[1])
             + drow("Toured → applied", fp[0], tr[0], fp[1], tr[1], lat[0], oat[0])
             + drow("Applied → enrolled", ec[0], fp[0], ec[1], fp[1], l2, fp[0] - ec[0] - l2)
             + drow("Enrolled → started", st[0], ec[0], st[1], ec[1], None, ec[0] - st[0])
             + drow("<b>Enquiry → enrolled</b>", ec[0], enq[0], ec[1], enq[1], noflag=bulky))
    steps_ = [("enquiry to tour booked", tb[0], enq[0]), ("tour booked to toured", tr[0], tp[0]), ("toured to applied", fp[0], tr[0]), ("applied to enrolled", ec[0], fp[0])]
    wk_ = min([t for t in steps_ if t[2] >= 10], key=lambda t: t[1] / t[2], default=None)
    drops = (sowhat(f'<b>{ec[0]:g} of {enq[0]:g}</b> enquiries enrolled {since[0].lower() + since[1:]}, so far.', (['Too early to judge: families are still deciding.', f'Before: {ec[1]:g} of {enq[1]:g} enrolled ({pct(ec[1], enq[1])}), {span(jb)}.'] if early else ([f'Weakest: {wk_[0]}, {wk_[1]:g} of {wk_[2]:g}.'] if wk_ else []) + [f'After a tour: {lat[0]:g} lost, {oat[0]:g} still open.'])
                    + ([f'{bk:g} of the enquiries were keyed in bulk.'] if bk else []))
             + f'<table class="mk-t mk-cv"><tr><th>Moved on</th><th>{since}{"*" if early else ""}</th><th>{span(jb)}</th><th></th></tr>{drows}</table>' + (f'<p class="mk-foot">*So far: these families are still deciding, so no arrows yet.</p>' if early else ''))
    # ---- waiting now
    me1, me2 = G("me1"), G("me2"); tm = next((m for (m, k) in me1 if k == "today"), cur)
    now1 = me1.get((tm, "today")) or (0, 0, 0, 0); now2 = me2.get((tm, "")) or (0, 0, 0, 0)
    back = bef[-1]; was1 = me1.get((back, "")) or (0, 0, 0, 0); was2 = me2.get((back, "")) or (0, 0, 0, 0)
    def wrow(lab, n, late, was, series, cur_v):
        return (f'<tr><td>{lab}</td><td><b>{n:g}</b></td>'
                f'<td>{("<b style=color:" + RED + ">" + f"{late:g}" + "</b>") if late else "0"}</td><td>{was:g}</td></tr>')
    ser = lambda d, i: [(d.get((m, "")) or (0, 0, 0, 0))[i] for m in d0]
    wrows = (wrow("Toured, no application yet", now1[0], now1[1], was1[0], ser(me1, 0), now1[0])
             + wrow("Applied, not yet enrolled", now1[2], now1[3], was1[2], ser(me1, 2), now1[2])
             + wrow("Enrolled, waiting to start", now2[0], now2[1], was2[0], ser(me2, 0), now2[0])
             + f'<tr><td>Gone quiet, not closed</td><td><b>{now2[2]:g}</b></td><td></td><td>{was2[2]:g}</td></tr>')
    waiting = (sowhat(f'<b>{now1[0]:g} toured</b>, no application; {now1[1]:g} past target.', [f'Applied, not yet enrolled: {now1[2]:g} ({now1[3]:g} past target).',
                      f'Enrolled, waiting to start: {now2[0]:g}.', f'Gone quiet, never closed: {now2[2]:g}.'])
               + f'<table class="mk-t mk-cv mk-cw"><tr><th>Waiting today</th><th>Families</th><th>Past target</th><th>End {ml(back)}</th></tr>{wrows}</table>')
    # ---- why families were lost (enquiries of the last six months)
    six = allm[-6:]; names = [("enquiry_m1", "Before a tour was booked"), ("m1_m2", "After the tour"), ("m2_m3", "After applying"), ("m3_m4", "Before starting")]
    why = ""; tot = norec = 0
    for code, lab in names:
        r = defaultdict(float)
        for (m, k), v in ls.items():
            if m in six and k.startswith(code + "|"): r[k.split("|", 1)[1]] += v[0]
        if not r: continue
        n = sum(r.values()); tot += n; norec += r.get("no reason given", 0)
        why += notes([f'{k.capitalize()}: {v:g}' for k, v in sorted(r.items(), key=lambda kv: -kv[1])], f"{lab}: {n:g} lost")
    allr = defaultdict(float); bystep = []
    for code, lab in names:
        n_ = 0
        for (m, k2), v in ls.items():
            if m in six and k2.startswith(code + "|"): allr[k2.split("|", 1)[1]] += v[0]; n_ += v[0]
        if n_: bystep.append((n_, lab))
    named = sorted(((v, k2) for k2, v in allr.items() if k2 != "no reason given"), reverse=True)
    why = (sowhat(f'<b>{tot:g} families lost</b>, enquiries {span(six)}.', ([f'Most: {max(bystep)[1].lower()}, {max(bystep)[0]:g}.'] if bystep else [])
                  + ([f'Top reason: {named[0][1]}, {named[0][0]:g}.'] if named else []) + ([f'No reason given: {norec:g} of {tot:g}.'] if tot else []))
           + (why or notes(["No families closed as lost."], "Lost")))
    status = (f'<b>First reply:</b> {S(fc, rec, 3):g} of {S(fc, rec, 0):g} enquiries answered within 24 hours, {span(rec)}.<br>'
              f'<b>After a tour:</b> {S(c3, rec, 3):g} of {S(c3, rec, 2):g} families followed up within 2 working days.<br>'
              f'<b>Waiting today:</b> {now1[0]:g} toured with no application, {now1[1]:g} of them past target.')
    # ---------- pictures first; the tables and lists sit behind More
    PAL = "#b9c8ab"; sl = since[0].lower() + since[1:]
    def fmtd(d):
        if d is None: return "–"
        if d < 0.02: return "same day"
        if d < 0.96: return f"{d*24:.0f} hrs"
        if abs(d - 1) < 0.05: return "1 day"
        return f"{d:.0f} days" if d >= 10 else f"{d:.1f}".rstrip("0").rstrip(".") + " days"
    def pair_svg(rows_, hb, hn):
        """Before and after side by side: rows of (label, small print, before value, now value, before text, now text, red text)."""
        Wd, RH, LX, HD = 340, 40, 94, 24; CW = (Wd - LX) / 2; BW = CW - 70
        mx = max([v for r_ in rows_ for v in r_[2:4] if v is not None] + [1e-9])
        g = (f'<rect x="{LX-4}" y="0" width="{CW-2:.1f}" height="{HD + len(rows_)*RH}" rx="8" fill="{PAL}" opacity=".22"/><rect x="{LX+CW-2:.1f}" y="0" width="{CW+2:.1f}" height="{HD + len(rows_)*RH}" rx="8" fill="{EARTH}" opacity=".1"/>'
             f'<text x="{LX+4}" y="16" font-size="11.5" font-weight="800" fill="#55683f">{hb}</text><text x="{LX+CW+6:.1f}" y="16" font-size="11.5" font-weight="800" fill="{EARTH}">{hn}</text>')
        for i, (lab, sub_, vb, vn, tb_, tn_, red) in enumerate(rows_):
            y = HD + i * RH
            if i: g += f'<line x1="0" y1="{y}" x2="{Wd}" y2="{y}" stroke="{INK}" stroke-width=".5" opacity=".12"/>'
            g += f'<text x="0" y="{y+(17 if sub_ else 23)}" font-size="12.5" font-weight="700" fill="{INK}">{lab}</text>' + (f'<text x="0" y="{y+30}" font-size="9.5" fill="{INK}" opacity=".6">{sub_}</text>' if sub_ else "")
            for v, t_, x0, col, tc, bold in ((vb, tb_, LX + 4, "#9fb38d", INK, False), (vn, tn_, LX + CW + 6, EARTH, EARTH, True)):
                if v is None: g += f'<text x="{x0}" y="{y+24}" font-size="10.5" fill="{tc}" opacity=".6">none yet</text>'; continue
                w = max(BW * v / mx, 2)
                g += (f'<rect x="{x0}" y="{y+13}" width="{w:.1f}" height="13" rx="2.5" fill="{col}"/><text x="{x0+w+5:.1f}" y="{y+24}" font-size="{12 if bold else 11.5}" font-weight="{800 if bold else 600}" fill="{tc}">{t_}'
                      + (f'<tspan fill="{RED}" font-size="10" font-weight="800"> {red}</tspan>' if bold and red else "") + '</text>')
        return f'<svg viewBox="0 0 {Wd} {HD + len(rows_)*RH}" class="mk-svg">{g}</svg>'
    fmed = lambda ms: (lambda v: v[len(v) // 2] if v else None)(sorted(x for x in (fcm.get((m, ""), (None,))[0] for m in ms) if x is not None and x >= 0))
    smed = lambda code, ms: (lambda v: v[len(v) // 2] if v else None)(sorted(x for x in ((sp.get((m, code)) or (0, 0, None))[2] for m in ms) if x is not None))
    snow = lambda code: next((x for x in ((sp.get((m, code)) or (0, 0, None))[2] for m in rec[::-1]) if x is not None), None)
    fnow_ = fcm.get((rec[-1], ""), (None,))[0]
    fb_ = None if fmed(bef) is None else fmed(bef) / 1440; fn_ = None if fnow_ is None or fnow_ < 0 else fnow_ / 1440
    trw = [("First reply", "target 24 hours", fb_, fn_, fmtd(fb_), fmtd(fn_), "")]
    for lab_, code_, tg_ in (("Tour booked", "enquiry_m1", "target next day"), ("Application", "m1_m2", "target 2 days"), ("Enrolled", "m2_m3", "target 5 days"), ("Started", "m3_m4", "date asked for")):
        vb_, vn_ = smed(code_, bef), snow(code_); trw.append((lab_, tg_, vb_, vn_, fmtd(vb_), fmtd(vn_), ""))
    leg2 = f'<div class="mk-leg sq"><span><i style="background:{PAL}"></i>{span(bef)}</span><span><i style="background:{EARTH}"></i>{since}</span></div>'
    timing_t = timing[timing.index("<table"):]; drops_t = drops[drops.index("<table"):]; why_l = why[why.index('<div class="mk-notes"'):] if 'class="mk-notes"' in why else ""
    timing = (sowhat(f'<b>{since}:</b> {S(fc, rec, 3):g} of {S(fc, rec, 0):g} replies within 24 hours.', [f'Before: {S(fc, bef, 3):g} of {S(fc, bef, 0):g} ({pct(S(fc, bef, 3), S(fc, bef, 0))}).',
                     f'Tour follow-up in 2 days: {S(c3, rec, 3):g} of {S(c3, rec, 2):g}; before {pct(S(c3, bef, 3), S(c3, bef, 2))}.'])
              + '<div class="mk-sublbl">Typical wait to reach each step</div>' + pair_svg(trw, f"Before 1 {ml(SINCE)}", since) + f'<p class="mk-foot">Before is {span(bef)}. Replies count only if logged.</p>')
    frw = [(lab_, "", (b_ / enq[1] if enq[1] else 0), (n_ / enq[0] if enq[0] else 0), f"{pct(b_, enq[1])} · {b_:g}", f"{pct(n_, enq[0])} · {n_:g}", "")
           for lab_, b_, n_ in (("Tour booked", tb[1], tb[0]), ("Toured", tr[1], tr[0]), ("Applied", fp[1], fp[0]), ("Enrolled", ec[1], ec[0]), ("Started", st[1], st[0]))]
    drops = (sowhat(f'<b>Before:</b> {ec[1]:g} of {enq[1]:g} enquiries enrolled ({pct(ec[1], enq[1])}).', [f'{since}: {ec[0]:g} of {enq[0]:g} so far' + ('; too early to judge.' if early else '.')])
             + '<div class="mk-sublbl">Share of enquiries reaching each step</div>' + pair_svg(frw, f"Before 1 {ml(SINCE)}", since + ("*" if early else ""))
             + f'<p class="mk-foot">Before is {span(jb)}.' + (' *So far: still deciding.' if early else '') + '</p>')
    waiting_t = waiting[waiting.index("<table"):]
    late_ = lambda n: f"{n:g} late" if n else ""
    wrw = [("After tour", "no application", was1[0], now1[0], f"{was1[0]:g}", f"{now1[0]:g}", late_(now1[1])), ("Applied", "not yet enrolled", was1[2], now1[2], f"{was1[2]:g}", f"{now1[2]:g}", late_(now1[3])),
           ("Enrolled", "waiting to start", was2[0], now2[0], f"{was2[0]:g}", f"{now2[0]:g}", late_(now2[1])), ("Gone quiet", "never closed", was2[2], now2[2], f"{was2[2]:g}", f"{now2[2]:g}", "")]
    waiting = (sowhat(f'<b>{now1[0] + now1[2] + now2[0]:g} families</b> are waiting today.', [f'{now1[1] + now1[3] + now2[1]:g} of them are past the target for their step.'])
               + '<div class="mk-sublbl">Families waiting at each step</div>' + pair_svg(wrw, f"End {ml(back)}", "Today"))
    top = sorted(allr.items(), key=lambda kv: -kv[1])[:6]; mx = max([v for _, v in top] + [1])
    whybars = "".join(f'<div class="mk-hb2"><span>{k_.capitalize()}</span><u><i style="width:{100*v/mx:.0f}%;background:{"#b7b0a8" if k_ == "no reason given" else EARTH}"></i></u><b>{v:g}</b></div>' for k_, v in top)
    why = (sowhat(f'<b>{tot:g} families lost</b>, enquiries {span(six)}.', ([f'Most were lost {max(bystep)[1].lower()}: {max(bystep)[0]:g}.'] if bystep else []))
           + '<div class="mk-sublbl">Reason the office recorded</div>' + (whybars or '<p class="mk-foot">None recorded.</p>'))
    body = tabs([("t", "Timing"), ("d", "Drop-outs"), ("w", "Waiting"), ("y", "Why lost")], "cv") + panes([("t", timing), ("d", drops), ("w", waiting), ("y", why)], "", "cv")
    nt = notes(['A reply counts only if logged in LineLeader.', 'Days with 10+ enquiries keyed at once are left out.', 'Step targets are proposed, not yet confirmed.', '“Typical” is the middle family: half waited longer.'])
    def ptab(ms):
        med_ = lambda vals: (lambda v: v[len(v) // 2] if v else None)(sorted(x for x in vals if x is not None and x >= 0))
        def pr(lab, n_, d_, typ):
            return f'<tr><td>{lab}</td><td><b>{pct(n_, d_)}</b><div class="mk-of">{n_:g} of {d_:g}</div></td><td>{typ}</td></tr>'
        fm_ = med_([fcm.get((m, ""), (None,))[0] for m in ms]); rws = pr("First reply in 24 hours", S(fc, ms, 3), S(fc, ms, 0), "–" if fm_ is None else fmtd(fm_ / 1440))
        rws += pr("Tour booked next day", S(sp, ms, 1, "enquiry_m1"), S(sp, ms, 0, "enquiry_m1"), fmtd(med_([(sp.get((m, "enquiry_m1")) or (0, 0, None))[2] for m in ms])))
        rws += pr("Follow-up in 2 days", S(c3, ms, 3), S(c3, ms, 2), "–")
        for lab_, code_ in (("Application in 2 days", "m1_m2"), ("Enrolled in 5 days", "m2_m3"), ("Started on the date asked", "m3_m4")):
            rws += pr(lab_, S(sp, ms, 1, code_), S(sp, ms, 0, code_), fmtd(med_([(sp.get((m, code_)) or (0, 0, None))[2] for m in ms])))
        return f'<div class="mk-sublbl">Targets met, {span(ms)}</div><table class="mk-t mk-cv mk-pd"><tr><th>Step and target</th><th>Met</th><th>Typical wait</th></tr>{rws}</table>'
    pre_all = [m for m in done if m < SINCE]
    return (ptab(rec), ptab(pre_all)), body, nt
def conv_card():
    FJ = json.load(open(SRC / "kpi/funnel.json")); body = ""; ex = ""
    for k, name, _ in CEN:
        st, tbl, nt = conv_block(name)
        body += f'<div class="mk-c {k}"><div class="mk-row">{tbl}</div></div>'
        ex += f'<div class="mk-c {k}">' + tabs([("n", f"Since 1 {dt.date.fromisoformat(SINCE + '-01'):%b %y}"), ("p", f"Before 1 {dt.date.fromisoformat(SINCE + '-01'):%b}")], "x") + panes([("n", st[0] + cohort_table(name, FJ, lambda m: m >= SINCE)), ("p", st[1] + cohort_table(name, FJ, lambda m: m < SINCE))], "", "x") + nt + '</div>'
    return card("Conversion", "", body)
def tabs(labels, g="a"): return f'<div class="mk-pt" data-g="{g}" role="tablist" aria-label="View">' + "".join(f'<button type="button"{" class=on" if i == 0 else ""} data-v="{v}" onclick="{PT_JS}">{t}</button>' for i, (v, t) in enumerate(labels)) + '</div>'
def panes(parts, cls="", g="a"): return "".join(f'<div class="mk-pv {cls}" data-g="{g}" data-v="{v}"{"" if i == 0 else " hidden"}>{h}</div>' for i, (v, h) in enumerate(parts))
def pipe_card():
    body = ""; ex = ""
    for k, name, _ in CEN:
        hw, tw, nw = pipe_week(name); hm, tm, nm = pipe_month(name)
        ssvg, oth, all3 = src_svg(name)
        body += (f'<div class="mk-c {k}"><div class="mk-row">' + tabs([("w", "By week"), ("m", "By month")]) + panes([("w", hw), ("m", hm)])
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
        mhead = f'Most enquiries: <b>{top[0]}</b>, {top[1][0]:g} of {tot12:g}.'; mdots = []
        if best: mdots.append(f'Enrols best: {best[0]}, {best[1][3]:g} of {best[1][2]:g} ({100*best[1][3]/best[1][2]:.0f}%).')
        if worst and (not best or worst[0] != best[0]): mdots.append(f'Enrols least: {worst[0]}, {worst[1][3]:g} of {worst[1][2]:g} ({100*worst[1][3]/worst[1][2]:.0f}%).')
        nr_ = R.get("Not recorded", [0])[0]
        if nr_: mdots.append(f'Source not recorded: {nr_:g} of {tot12:g}.')
        chead = 'Contact type: too few enquiries to compare.'; cdots = []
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
            chead = f'Converts best: <b>{cj[0][0]}</b>, {cj[0][1][1]:g} of {cj[0][1][0]:g} ({100*cj[0][1][1]/cj[0][1][0]:.0f}%).'
            if len(cj) > 1: cdots.append(f'Converts least: {cj[-1][0]}, {cj[-1][1][1]:g} of {cj[-1][1][0]:g} ({100*cj[-1][1][1]/cj[-1][1][0]:.0f}%).')
            un_ = sum(v[0] for lab, v in C if lab.lower() in ("other", "not recorded", "unknown")); al_ = sum(v[0] for _, v in C)
            if un_: cdots.append(f'No contact type recorded: {un_:g} of {al_:g}.')
        cd = donut([(lab, v[0], DCOL[i % 7]) for i, (lab, v) in enumerate(sorted(C, key=lambda kv: -kv[1][0]))], sum(v[0] for _, v in C), "enquiries")
        ctbl = cd + f'<table class="mk-t mk-so"><tr><th>Contact type</th><th>Enquiries</th><th>Enrolled</th></tr>{crow}</table>'
        nr = R.get("Not recorded", [0, 0, 0, 0])
        body += (f'<div class="mk-c {k}"><div class="mk-row">' + tabs([("m", "How they heard of us"), ("c", "How they got in touch")], "s") + panes([("m", sowhat(mhead, mdots) + tbl), ("c", sowhat(chead, cdots) + ctbl)], "", "s") + '</div></div>')
        ssvg, oth, all3 = src_svg(name)
        ex += (f'<div class="mk-c {k}">' + notes([
                                                  '<b>Enrolled:</b> share enrolled today, since March.', 'Only enquiries over 8 weeks old are judged.', 
                                                  'Bulk-keyed enquiries included; totals run higher.',
                                                  
                                                  '“Other”: no contact type recorded; in Data fixes.'])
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
        ohead = f'<b>{today:.1f}% today</b>; 12-week average {avg12:.1f}%.'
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
        Wd, H, L, R_, T, B = 340, 150, 26, 62, 16, 20
        fl = [fc_pct(name, w) for w in W]; vals = proj + [v for v in fl if v is not None] + [avg12]; lo = (min(vals) // 10) * 10; hi = -(-max(vals) // 10) * 10
        X = lambda i: L + (Wd - L - R_) * i / 11; Y = lambda v: T + (H - T - B) * (hi - v) / (hi - lo)
        g = "".join(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{Wd-R_}" y2="{Y(v):.1f}" stroke="{INK}" stroke-width=".5" opacity=".15"/><text x="{L-4}" y="{Y(v)+3:.1f}" font-size="8.5" text-anchor="end" fill="{INK}" opacity=".6">{v:.0f}%</text>' for v in range(int(lo), int(hi) + 1, 10))
        g += f'<path d="M{X(0):.1f},{Y(lo):.1f} ' + " ".join(f"L{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(proj)) + f' L{X(11):.1f},{Y(lo):.1f} Z" fill="{EARTH}" opacity=".12"/>'
        g += f'<line x1="{L}" y1="{Y(avg12):.1f}" x2="{Wd-R_}" y2="{Y(avg12):.1f}" stroke="{INK}" stroke-width="1.1" stroke-dasharray="3 2.5" opacity=".6"/><text x="{L+3}" y="{Y(avg12)-4:.1f}" font-size="9" fill="{INK}" opacity=".75">12-week average {avg12:.0f}%</text>'
        pts = [(X(i), Y(v)) for i, v in enumerate(fl) if v is not None]
        if pts:
            d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}" + "".join(f" H{x:.1f} V{y:.1f}" for x, y in pts[1:])
            yf = pts[-1][1]; ye = Y(end); off = 0 if abs(yf - ye) > 22 else (11 if yf >= ye else -11) - (yf - ye) / 2
            g += f'<path d="{d}" fill="none" stroke="#d9a400" stroke-width="2.2"/><text x="{Wd-R_+5}" y="{yf+off+1:.1f}" font-size="9.5" fill="#9a7400"><tspan font-weight="800" font-size="11.5">{fl[-1]:g}%</tspan><tspan x="{Wd-R_+5}" dy="10">finance</tspan></text>'
        yf_ = pts[-1][1] if pts else -99; ye = Y(end); off = 0 if abs(yf_ - ye) > 22 else (-11 if yf_ >= ye else 11) + (yf_ - ye) / 2
        g += f'<path d="{" ".join(("M" if i == 0 else "L") + f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(proj))}" fill="none" stroke="{EARTH}" stroke-width="2.6"/><circle cx="{X(11):.1f}" cy="{ye:.1f}" r="3.2" fill="{EARTH}"/><text x="{Wd-R_+5}" y="{ye+off+1:.1f}" font-size="9.5" fill="{EARTH}"><tspan font-weight="800" font-size="11.5">{end:.0f}%</tspan><tspan x="{Wd-R_+5}" dy="10">booked</tspan></text>'
        pass
        for i in (0, 4, 8, 11): g += f'<text x="{X(i):.1f}" y="{H-5}" font-size="8.5" text-anchor="middle" fill="{INK}" opacity=".7">{W[i].day} {W[i]:%b}</text>'
        leg = '<div class="mk-sublbl" style="margin-top:0">Next 12 weeks if nobody new enrols</div>'
        n12 = (sowhat(ohead, [f'12-week trend: {tr}.' if tr == "steady" else f'12-week trend: {tr.replace(" a week", " points a week")}.', f'No new enrolments: <b>{end:.0f}%</b> by {W[-1].day} {W[-1]:%b}.', f'{sin:g} spots starting, {sout:g} leaving, {ssch:g} for school.'])
               + f'{leg}<svg viewBox="0 0 {Wd} {H}" class="mk-svg">{g}</svg>')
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
        m12 = (sowhat(f'<b>Finance forecast: {fp[-1]:g}%</b> by {ms[-1]:%B}; target {tg}%.', [f'{ms[0]:%B} {fp[0]:g}%; low of {low:g}% in {lowm:%B}.', f'12-week average today: {avg12:.0f}%.'])
               +
               f'<svg viewBox="0 0 {Wd} {Hh}" class="mk-svg">{g2}</svg>'
               f'<div class="mk-leg"><span><i style="background:#d9a400"></i>Finance forecast</span><span><i class="dash"></i>12-week average</span><span><i style="background:{SAGE}"></i>Target</span></div>'
               f'<p class="mk-foot">{OF["source"]}, to {ms[-1]:%B %Y}. FY28 to be confirmed.</p>')
        sb, sn = spots_block(name, places)
        body += (f'<div class="mk-c {k}"><div class="mk-row">' + tabs([("n", "12 weeks"), ("w", "Week by week"), ("y", "12 months"), ("h", "History")], "o")
                 + panes([("n", n12), ("w", sowhat(ohead) + wtab), ("y", m12), ("h", sb)], "", "o") + '</div></div>')
        ex += (f'<div class="mk-c {k}">' + tabs([("a", "Occupancy"), ("b", "Spots in and out"), ("c", "Who left")], "x") + panes([("a", notes(['<b>Today:</b> all enrolled in Owna, started or not.',
                                                  
                                                  
                                                  '<b>Booked now:</b> only what Owna holds by week.', 'A floor, not a forecast: no new enrolments.', 'Undated school leavers: assumed gone by 1 Feb.', 
                                                  f'<b>Finance forecast:</b> {OF["source"].replace(" forecast", "")}.', 
                                                  'Measured differently: read the gap as direction.'], "Occupancy: notes")), ("b", sn[0]), ("c", sn[1])], "", "x") + '</div>')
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
    head = sowhat(f'<b>Net {sgn(nv[-1])} spots</b> last week; usual {sgn(n12, ".1f")}.', [f'Started {st:g}, left {lo:g}, left for school {ls:g}.'])
    nt = notes([f'<b>{we.day} {we:%b}:</b> +{st:g} started −{lo:g} left −{ls:g} school = <b>{sgn(st - lo - ls)}</b>.',
                f'School leavers, 13 wks: {sum(S["ls"]):g} spots ({kids(lsk13)}).']
               + ([f'This week so far: {lsnow:g} more ({kids(lsknow)}).'] if lsnow else [])
               + ['Left: families leaving other than for school.', 
                'Opening, Closing, day changes: by month only.', 
                
                ], "Spots in and out: notes")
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
    head = sowhat(f'<b>Net {sgn(nv[-1])} spots</b> in {mo:%B}; usual {sgn(navg, ".1f")}.', [f'Started {g(m,"st"):g}, left {g(m,"lo"):g}, left for school {g(m,"ls"):g}.'])
    nt = notes([f'<b>{mo:%B}:</b> opening {g(m,"op"):g}, closing <b>{g(m,"cl"):g}</b>, net {sgn(nv[-1])}.',
                f'+{g(m,"st"):g} started {"+" if dv[-1] >= 0 else "−"}{abs(dv[-1]):g} days −{g(m,"lo"):g} left −{g(m,"ls"):g} school.',
                f'Day changes: {g(m,"xd"):g} added, {g(m,"fd"):g} dropped.',
                f'Closing {g(m,"cl"):g} + {g(m,"cs"):g} casual = <b>{g(m,"ct"):g} total</b>.',
                
                f'School leavers, 12 mths: {sum(S["ls"]):g} spots ({kids(lsk)}).']
               + ([f'{lsum:g} of those spots went in Dec to Feb.'] if summer else [])
               + (['Opening intake lifts the early averages.'] if g(ms[0], "op") == 0 else [])
               + [
                  ], "Spots in and out: notes")
    return head, TBL(f'{mo:%B %y}', 'Month', rows), nt
def spots_block(name, places):
    hw, tw, nw = spots_week(name, places); hm, tm, nm = spots_month(name, places)
    body = (tabs([("w", "By week"), ("m", "By month")]) + panes([("w", hw), ("m", hm)]) + panes([("w", tw), ("m", tm)]))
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
    if not n: return notes([f'No one left in the 13 weeks to {d1.day} {d1:%b}.', 'School leavers are not counted here.'], "Who left and why")
    rec = [(k, v) for k, v in why if k not in ("not recorded", "unknown")]; nrec = sum(v[1] for _, v in rec)
    order = {"under 6 months": 0, "6 to 12 months": 1, "over a year": 2, "start date not recorded": 3}
    ten = sorted(ten, key=lambda kv: order.get(kv[0], 9))
    each = lambda g, f: [f'{f(k)}: {v[1]:g}' for k, v in g]
    return (notes([f'<b>{kids(n)}, {sp:g} spots</b>, 13 weeks to {d1.day} {d1:%b}.', 'School leavers are not counted here.'], "Who left and why")
            + notes(each(rooms, lambda k: k.title()), "Rooms") + notes(each(ten, lambda k: k.capitalize()), "Time with us")
            + notes([f'Reason recorded for <b>{nrec:g} of {n:g}</b>.'] + each(rec, lambda k: k.capitalize())
                    + ['Reasons come from LineLeader, where entered.'], "Why"))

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
        body += (f'<div class="mk-c {k}">' + sowhat(f'<b>{tot:g} record{"" if tot == 1 else "s"} to fix.</b>', [f'{o}: {v:g}.' for o, v in by.items()]) + '<table class="mk-t mk-adm"><tr><th>What is missing or late</th><th>Owner</th><th>Open</th></tr>'
                 + "".join(f'<tr><td>{lab}</td><td>{o}<div class="mk-of">{sysn}</div></td><td><b>{v:g}</b></td></tr>' for o, sysn, lab, v in G) + '</table>'
                 + (f'<p class="mk-foot">Entered late: {bulk:g} enquiries keyed in bulk, last 13 weeks.</p>' if bulk else '') + '</div>')
        ex += (f'<div class="mk-c {k}">' + notes(['Same-day entry keeps the trend and rates true.'], "Entered late") + notes(['No orientation recorded (Kirsty; centre).',
                                                  'Feedback not entered after a tour (who ran it).', 'Applications not pulled in 5 days (admin).',
                                                  'School leavers, no finish date (centre admin).', 'Enquiries awaiting first contact (Kirsty).'], "Counts still to come")
               + notes(['Ownership is proposed, to be confirmed.',
                        ]) + '</div>')
    return card("Data fixes", "", body, expand=ex)
def card(title, sub, body, more="", owner=False, go=None, expand=None, tog="Notes"):
    x = (f'<div class="mk-x" hidden><button class="mk-back" type="button">‹ Back</button>{expand}</div><button class="mk-tog" type="button">{tog}</button>') if expand else ""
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
EXTRA_CSS += " .mk-tr{text-align:center!important;width:28px;font-size:12px} .mk-cv .mk-of{font-size:12px;opacity:.75} .mk-tiles{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:8px 0 4px} .mk-tile{background:#f6efe4;border-radius:12px;padding:10px 12px} .mk-tile b{display:block;font-family:Fredoka,Nunito,sans-serif;font-weight:600;font-size:30px;line-height:1.05;color:#2B2320} .mk-tile span{display:block;font-size:12.5px;line-height:1.25;margin-top:2px} .mk-tile em{display:block;font-style:normal;font-size:11.5px;margin-top:4px;opacity:.7} .mk-tile em.late{color:#a33a2a;opacity:1;font-weight:800} .mk-hb2{display:grid;grid-template-columns:128px 1fr 24px;gap:8px;align-items:center;font-size:13px;margin:7px 0} .mk-hb2 u{display:block;text-decoration:none;background:#f3ede3;border-radius:3px} .mk-hb2 i{display:block;height:11px;border-radius:3px} .mk-hb2 b{text-align:right} .mk-pd td:nth-child(n+2),.mk-pd th:nth-child(n+2){width:76px} .mk-cap1{white-space:nowrap} .mk-cv th{white-space:nowrap} .mk-cv td{font-size:14px} .mk-cv th{font-size:12px} .mk-h1{margin-bottom:2px} .mk-pts{font-size:13.5px;line-height:1.4;margin:4px 0 10px;list-style:disc;padding-left:18px} .mk-pts li{margin:0 0 3px} .mk-wrap{white-space:normal!important;line-height:1.25} .mk-cv td:first-child{white-space:normal} .mk-cv th:first-child{text-align:left} .mk-cw td:nth-child(n+2),.mk-cw th:nth-child(n+2){width:58px} .mk-tr.up{color:#6E8B57} .mk-tr.dn{color:#a33a2a} .mk-tr.lvl{opacity:.4}"
EXTRA_CSS += " #home .hero{padding-top:18px;padding-bottom:18px;min-height:0} #home .hero .logo{height:84px;width:auto} #home .hello{font-size:26px}"
EXTRA_CSS += " .mk-so td:first-child{white-space:normal} .mk-so .mk-of{display:block} .mk-fw td,.mk-fw th{padding:4px 3px;font-variant-numeric:tabular-nums} .mk-fw td:first-child{white-space:nowrap} .mk-cal{display:flex;gap:12px;padding:10px 0;border-top:1px solid rgba(43,35,32,.1)} .mk-cal:first-of-type{border-top:0} .mk-cd{flex:0 0 46px;text-align:center;border-radius:12px;padding:6px 0;background:#f6efe4;align-self:flex-start} .mk-cd span{display:block;font-size:10.5px;font-weight:800;text-transform:uppercase;letter-spacing:.05em;color:#A45823;line-height:1.2} .mk-cd b{display:block;font-family:Fredoka,Nunito,sans-serif;font-size:22px;font-weight:600;line-height:1.05;color:#2B2320} .mk-cal.first .mk-cd{background:#A45823} .mk-cal.first .mk-cd span,.mk-cal.first .mk-cd b{color:#FBF6EE} .mk-ce{flex:1 1 auto;min-width:0} .mk-ev{display:flex;gap:10px;padding:6px 0 6px 10px;border-left:4px solid #6E8B57;border-radius:2px;margin:0 0 6px;background:rgba(110,139,87,.07)} .mk-ev.t1{border-left-color:#d9a400;background:rgba(217,164,0,.08)} .mk-ev.t2{border-left-color:#A45823;background:rgba(164,88,35,.07)} .mk-ev:last-child{margin-bottom:0} .mk-et{flex:0 0 48px;font-weight:800;font-size:14px;line-height:1.3} .mk-et small{font-weight:600;font-size:10.5px;opacity:.65;margin-left:1px} .mk-ed{flex:1 1 auto;min-width:0;font-size:13.5px;line-height:1.3;padding-right:6px} .mk-ed b{display:block} .mk-ed span{display:block;font-size:12px;opacity:.7} .mk-ed em{display:block;font-style:normal;font-size:11.5px;font-weight:700;color:#a33a2a;margin-top:2px} .mk-nil{font-size:13px;opacity:.45;padding:12px 0 0} .mk-mini{display:block;margin-top:3px} .mk-odd{font-size:11.5px;color:#a33a2a;font-weight:700;margin-top:2px} .mk-next{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:#A45823;margin-top:14px} .mk-day{font-weight:800;font-size:13px;margin:10px 0 2px;color:#2B2320} .mk-bk{list-style:none;margin:0 0 4px;padding:0;font-size:13.5px;line-height:1.35} .mk-bk li{padding:5px 0 5px 10px;border-left:3px solid #6E8B57;margin:3px 0} .mk-bk li.t1{border-left-color:#d9a400} .mk-bk li.t2{border-left-color:#A45823} .mk-bk li b{display:inline-block;min-width:62px} .mk-bk li span{opacity:.7} .mk-dwt td:nth-child(n+3),.mk-dwt th:nth-child(n+3){width:40px} .mk-dwt td:nth-child(2){width:80px;padding:3px 2px} .mk-dwt .mk-mini{margin:0} .mk-dwt th{white-space:normal;line-height:1.15} .mk-ydt td:nth-child(n+2),.mk-ydt th:nth-child(n+2){width:62px;text-align:right} .mk-ydt td:last-child,.mk-ydt th:last-child{width:26px} .mk-adm td:nth-child(2){font-size:11.5px;white-space:nowrap;opacity:.8} .mk-status br{display:block;margin-bottom:4px} .mk-sec{font-family:Fredoka,Nunito,sans-serif;font-weight:600;font-size:17px;color:#A45823;margin:18px 0 6px;padding-top:12px;border-top:1px solid rgba(43,35,32,.12)} .mk-lvl td{padding-top:9px;padding-bottom:9px} .mk-lvl td:first-child{font-weight:800} .mk-lvl small{font-weight:400;opacity:.6} .mk-of{font-size:10.5px;font-weight:400;opacity:.65;white-space:nowrap} .mk-wait{font-size:13px;line-height:1.4;background:#f6efe4;border-radius:10px;padding:8px 10px;margin:10px 0 2px} .mk-notes{margin:10px 0 2px} .mk-notes .mk-ul{font-size:12.5px;line-height:1.4;margin-top:4px;list-style:disc;padding-left:18px} .mk-notes .mk-ul li{margin:0 0 5px} .mk-pt{display:flex;margin:10px 0 4px;border:1.5px solid #A45823;border-radius:10px;overflow:hidden} .mk-pt button{flex:1 1 auto;font:inherit;font-weight:800;font-size:12.5px;padding:7px 3px;white-space:nowrap;border:0;background:transparent;color:#A45823;cursor:pointer} .mk-pt button.on{background:#A45823;color:#FBF6EE} .mk-none{font-size:11.5px;opacity:.6;margin-top:3px;font-weight:400} .mk-leg i.dash{background:none;border-top:2px dashed #2b2622;height:0;opacity:.75} .mk-leg.sq i{width:9px;height:9px;border-radius:2px} .mk-sublbl{font-size:12.5px;font-weight:800;margin:12px 0 2px;opacity:.8} .mk-spark{width:160px;margin-top:4px} .mk-src td,.mk-src th{padding:5px 3px;font-variant-numeric:tabular-nums} .mk-src td:first-child{white-space:nowrap} .mk-dot{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;vertical-align:0} .mk-t td{vertical-align:middle}"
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
