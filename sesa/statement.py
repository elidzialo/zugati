"""Rent statement PDF for one tenant (all rent due so far and all payments).

Usage: python3 statement.py /tmp/pm.json <property id> <unit id> <out.pdf>
Prints a JSON line with the figures used (paid_so_far, owed_now, next_due) so the
email can quote exactly the same numbers. Only rent already due counts.
"""
import json, sys, datetime as dt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from receipt import fonts, money, nice, INK, PINK, MUTED, LINE, SOFT, GRN, GRNBG, RED, REDBG


def main(src, pid, uid, out):
    pm = json.load(open(src))
    P = pm['props'][pid]
    u = next(x for x in P['units'] if x['id'] == uid)
    today = dt.date.today().isoformat()
    dues = [d for d in P.get('due', []) if d['unit'] == uid]
    pays = [x for x in P.get('ledger', []) if x['unit'] == uid]
    due_now = sum(float(d['amount']) for d in dues if d['date'] <= today)
    paid = sum(float(x['amount']) for x in pays)
    bal = due_now - paid
    nxt = sorted([d for d in dues if d['date'] > today], key=lambda d: d['date'])
    nxt = nxt[0] if nxt else None
    weekly = u.get('every') == 'week'
    R, B = fonts()
    c = canvas.Canvas(out, pagesize=A4)
    W, H = A4
    L, Rm = 50, W - 50
    y = H - 60
    c.setFillColor(INK); c.setFont(B, 26); c.drawString(L, y, 'S E S A')
    c.setFillColor(PINK); c.circle(L + pdfmetrics.stringWidth('S E S A', B, 26) + 6, y + 3, 3.5, fill=1, stroke=0)
    c.setFillColor(MUTED); c.setFont(R, 9); c.drawString(L, y - 16, P.get('company', 'Sesa Estates Ltd'))
    c.setFillColor(INK); c.setFont(B, 14); c.drawRightString(Rm, y, 'RENT STATEMENT')
    c.setFillColor(MUTED); c.setFont(R, 9); c.drawRightString(Rm, y - 16, nice(today))
    y -= 32; c.setStrokeColor(INK); c.setLineWidth(2.5); c.line(L, y, Rm, y)
    y -= 30

    def field(x, yy, k, v):
        c.setFillColor(MUTED); c.setFont(R, 8); c.drawString(x, yy, k.upper())
        c.setFillColor(INK); c.setFont(B, 11); c.drawString(x, yy - 15, v)
    field(L, y, 'Property', f"{u['name']}, {P.get('name', '')}"); field(L + 260, y, 'Tenant', u['tenant'])
    y -= 42
    field(L, y, 'Rent', f"{money(float(u['rent']))} per {'week' if weekly else 'month'}"); field(L + 260, y, 'Period', f"{nice(P.get('since', today))} to today")
    y -= 40
    bw = (Rm - L - 20) / 3
    nx_v = money(float(u['rent'])) if weekly else (money(float(nxt['amount'])) if nxt else '-')
    nx_s = 'every week' if weekly else (nice(nxt['date']) if nxt else '')
    boxes = [('Paid so far', money(paid), SOFT, INK),
             ('In credit' if bal < -0.005 else 'Owed now', money(abs(bal)), REDBG if bal > 0.5 else GRNBG, RED if bal > 0.5 else GRN),
             ('Next due', nx_v, SOFT, INK)]
    for i, (k, v, bg, fg) in enumerate(boxes):
        x = L + i * (bw + 10)
        c.setFillColor(bg); c.roundRect(x, y - 56, bw, 52, 8, fill=1, stroke=0)
        c.setFillColor(fg); c.setFont(R, 8); c.drawString(x + 10, y - 18, k.upper())
        c.setFont(B, 15); c.drawString(x + 10, y - 38, v)
        if i == 2 and nx_s:
            c.setFont(R, 8); c.drawString(x + 10, y - 50, nx_s)
    y -= 82
    c.setFillColor(MUTED); c.setFont(R, 8)
    for col, x, al in (('DATE', L, 'l'), ('DETAILS', L + 80, 'l'), ('DUE', Rm - 150, 'r'), ('PAID', Rm - 75, 'r'), ('BALANCE', Rm, 'r')):
        (c.drawString if al == 'l' else c.drawRightString)(x, y, col)
    y -= 6; c.setStrokeColor(LINE); c.setLineWidth(0.8); c.line(L, y, Rm, y)
    rows = [{'d': d['date'], 't': 'Rent due' + (' (' + d['note'] + ')' if d.get('note') else ''), 'due': float(d['amount']), 'paid': 0.0} for d in dues if d['date'] <= today]
    rows += [{'d': x['date'], 't': 'Received - ' + x.get('from', '') + (f" ({x['period']})" if x.get('period') else ''), 'due': 0.0, 'paid': float(x['amount'])} for x in pays]
    rows.sort(key=lambda r: (r['d'], -r['due']))
    run = 0.0
    c.setFillColor(INK); c.setFont(R, 9)
    for r in rows:
        run += r['due'] - r['paid']
        y -= 18
        if y < 90:
            c.showPage(); y = H - 60; c.setFont(R, 9); c.setFillColor(INK)
        c.drawString(L, y, nice(r['d'])); c.drawString(L + 80, y, (r['t'] if len(r['t'])<=44 else r['t'][:42]+'...'))
        if r['due']: c.drawRightString(Rm - 150, y, money(r['due']))
        if r['paid']: c.drawRightString(Rm - 75, y, money(r['paid']))
        c.drawRightString(Rm, y, money(run))
        c.setStrokeColor(LINE); c.line(L, y - 6, Rm, y - 6)
    y -= 30
    c.setFillColor(GRNBG if bal <= 0.5 else REDBG); c.roundRect(L, y - 10, Rm - L, 30, 8, fill=1, stroke=0)
    c.setFillColor(GRN if bal <= 0.5 else RED); c.setFont(B, 12)
    c.drawString(L + 12, y, 'Fully paid up' if abs(bal) <= 0.5 else (f'Balance owed: {money(bal)}' if bal > 0 else f'In credit: {money(-bal)}'))
    y -= 34
    c.setFillColor(MUTED); c.setFont(R, 8)
    c.drawString(L, y, f"Rent before {nice(P.get('since', today))} was due to the previous owner. Questions about your rent: eli@zelr.co.uk")
    c.showPage(); c.save()
    print(json.dumps({'tenant': u['tenant'], 'flat': u['name'], 'paid_so_far': round(paid, 2), 'owed_now': round(bal, 2),
                      'next_due': None if weekly else nxt, 'weekly_rent': float(u['rent']) if weekly else None}))


if __name__ == '__main__':
    main(*sys.argv[1:5])
