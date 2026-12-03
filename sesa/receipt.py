"""Rent receipt + statement-so-far PDF for one payment.

Usage: python3 receipt.py /tmp/pm.json <property id> <ledger id> <out.pdf>
Reads the property manager data (decrypted pm.enc.json). Prints a JSON line with
the numbers used, so the email body can quote the same figures.
Only rent already due (due date <= today) counts towards the balance.
"""
import json, os, sys, datetime as dt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

INK, PINK, MUTED, LINE, SOFT = HexColor('#1D1D1F'), HexColor('#F07C8C'), HexColor('#6F6D68'), HexColor('#DDDDDD'), HexColor('#F3F1ED')
GRN, GRNBG, RED, REDBG = HexColor('#1F7A45'), HexColor('#E0F3E7'), HexColor('#C2412D'), HexColor('#FBE6E1')

def fonts():
    d = '/usr/share/fonts/truetype/google-fonts/'
    try:
        pdfmetrics.registerFont(TTFont('P', d + 'Poppins-Regular.ttf'))
        pdfmetrics.registerFont(TTFont('PB', d + 'Poppins-Bold.ttf'))
        return 'P', 'PB'
    except Exception:
        return 'Helvetica', 'Helvetica-Bold'

def money(n):
    return ('-' if n < -0.005 else '') + '£{:,.2f}'.format(abs(n))

def nice(d):
    x = dt.date.fromisoformat(d)
    return f'{x.day} {x.strftime("%b %Y")}'

def main(src, pid, lid, out):
    pm = json.load(open(src))
    P = pm['props'][pid]
    pay = next(x for x in P['ledger'] if x['id'] == lid)
    u = next(x for x in P['units'] if x['id'] == pay['unit'])
    today = dt.date.today().isoformat()
    dues = [d for d in P.get('due', []) if d['unit'] == u['id']]
    due_now = sum(float(d['amount']) for d in dues if d['date'] <= today)
    pays = [x for x in P['ledger'] if x['unit'] == u['id']]
    paid = sum(float(x['amount']) for x in pays)
    bal = due_now - paid
    nxt = sorted([d for d in dues if d['date'] > today], key=lambda d: d['date'])
    nxt = nxt[0] if nxt else None
    prop_name = P.get('name', '51 St Andrews Road South')
    R, B = fonts()
    c = canvas.Canvas(out, pagesize=A4)
    W, H = A4
    L, Rm = 50, W - 50
    y = H - 60
    c.setFillColor(INK); c.setFont(B, 26); c.drawString(L, y, 'S E S A')
    c.setFillColor(PINK); c.circle(L + pdfmetrics.stringWidth('S E S A', B, 26) + 6, y + 3, 3.5, fill=1, stroke=0)
    c.setFillColor(MUTED); c.setFont(R, 9); c.drawString(L, y - 16, P.get('company', 'Sesa Estates Ltd'))
    c.setFillColor(INK); c.setFont(B, 14); c.drawRightString(Rm, y, 'RENT RECEIPT')
    c.setFillColor(MUTED); c.setFont(R, 9); c.drawRightString(Rm, y - 16, 'Issued ' + nice(today) + '   Ref ' + lid.upper())
    y -= 32; c.setStrokeColor(INK); c.setLineWidth(2.5); c.line(L, y, Rm, y)
    y -= 30
    def field(x, yy, k, v):
        c.setFillColor(MUTED); c.setFont(R, 8); c.drawString(x, yy, k.upper())
        c.setFillColor(INK); c.setFont(B, 11); c.drawString(x, yy - 15, v)
    field(L, y, 'Tenant', u['tenant']); field(L + 260, y, 'Property', f"{u['name']}, {prop_name}")
    y -= 42
    field(L, y, 'Payment date', nice(pay['date'])); field(L + 260, y, 'Paid by', pay.get('from', ''))
    y -= 42
    field(L, y, 'Rent period', pay.get('period', '')); field(L + 260, y, 'Rent', f"{money(float(u['rent']))} per {'week' if u.get('every') == 'week' else 'month'}")
    y -= 40
    c.setFillColor(GRNBG); c.roundRect(L, y - 52, Rm - L, 60, 10, fill=1, stroke=0)
    c.setFillColor(GRN); c.setFont(R, 9); c.drawString(L + 16, y - 12, 'AMOUNT RECEIVED - THANK YOU')
    c.setFont(B, 24); c.drawString(L + 16, y - 40, money(float(pay['amount'])))
    y -= 86
    c.setFillColor(INK); c.setFont(B, 12); c.drawString(L, y, 'Your account so far')
    y -= 12
    bw = (Rm - L - 20) / 3
    boxes = [('Paid so far', money(paid), SOFT, INK), ('Owed now' if bal > 0.005 else ('In credit' if bal < -0.005 else 'Owed now'), money(abs(bal)), REDBG if bal > 0.5 else GRNBG, RED if bal > 0.5 else GRN),
             ('Next rent due', (money(float(nxt['amount'])) if nxt else '-'), SOFT, INK)]
    for i, (k, v, bg, fg) in enumerate(boxes):
        x = L + i * (bw + 10)
        c.setFillColor(bg); c.roundRect(x, y - 56, bw, 52, 8, fill=1, stroke=0)
        c.setFillColor(fg); c.setFont(R, 8); c.drawString(x + 10, y - 18, k.upper())
        c.setFont(B, 15); c.drawString(x + 10, y - 38, v)
        if i == 2 and nxt:
            c.setFont(R, 8); c.drawString(x + 10, y - 50, nice(nxt['date']))
    y -= 82
    c.setFillColor(MUTED); c.setFont(R, 8)
    for col, x, al in (('DATE', L, 'l'), ('DETAILS', L + 80, 'l'), ('DUE', Rm - 150, 'r'), ('PAID', Rm - 75, 'r'), ('BALANCE', Rm, 'r')):
        (c.drawString if al == 'l' else c.drawRightString)(x, y, col)
    y -= 6; c.setStrokeColor(LINE); c.setLineWidth(0.8); c.line(L, y, Rm, y)
    rows = [{'d': d['date'], 't': 'Rent due' + (' - ' + d['note'] if d.get('note') else ''), 'due': float(d['amount']), 'paid': 0.0} for d in dues if d['date'] <= today]
    rows += [{'d': x['date'], 't': 'Received - ' + x.get('from', '') + (f" ({x['period']})" if x.get('period') else ''), 'due': 0.0, 'paid': float(x['amount'])} for x in pays]
    rows.sort(key=lambda r: (r['d'], -r['due']))
    run = 0.0
    c.setFillColor(INK); c.setFont(R, 9)
    for r in rows:
        run += r['due'] - r['paid']
        y -= 18
        c.drawString(L, y, nice(r['d'])); c.drawString(L + 80, y, (r['t'] if len(r['t'])<=44 else r['t'][:42]+'...'))
        if r['due']: c.drawRightString(Rm - 150, y, money(r['due']))
        if r['paid']: c.drawRightString(Rm - 75, y, money(r['paid']))
        c.drawRightString(Rm, y, money(run))
        c.setStrokeColor(LINE); c.line(L, y - 6, Rm, y - 6)
    y -= 26
    c.setFillColor(MUTED); c.setFont(R, 8)
    c.drawString(L, y, f"Rent before {nice(P.get('since', today))} was due to the previous owner. Please keep this receipt for your records.")
    c.drawString(L, y - 12, 'Questions about your rent: eli@zelr.co.uk')
    c.showPage(); c.save()
    print(json.dumps({'tenant': u['tenant'], 'flat': u['name'], 'amount': float(pay['amount']), 'date': pay['date'], 'paid_so_far': round(paid, 2),
                      'owed_now': round(bal, 2), 'next_due': nxt}))

if __name__ == '__main__':
    main(*sys.argv[1:5])
