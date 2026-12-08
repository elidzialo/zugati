# Sesa Estates Hub

Password-protected task page for Sesa Estates properties (51 St Andrews Road South, Castleford HMO at 32-34 Lumley Street). Served at `/sesa/` on GitHub Pages.

- `index.html` asks for the password and decrypts `data.enc.json` in the browser.
- `data.json` is never committed. Update flow: `SESA_PASSWORD=... node decrypt.mjs > data.json`, edit, `SESA_PASSWORD=... node encrypt.mjs data.json`, commit `data.enc.json`, `git pull --rebase`, push.
- Refreshed twice a day (08:00 and 17:00 London) by a scheduled Claude task that reads Eli's emails.

## data.json shape
`updated_at`, `headline`, `top3[]`, `watch[]`, `properties[]`: {id, name, area, status, event, units[] {name, tenant, tag ok|warn|bad, label, note}, tasks[] {id, level urgent|high|normal, title, detail}}.
Keep task ids stable so the "Done" ticks (stored in the browser) stick. New tasks get new ids.

## Money (added 17 Nov)
`money`: {as_of, source, bank_balance, rent_total, costs_total, months[] {m, rent, costs, partial?}, payments[] {date, amount, from, property} (rent only, newest first), costs_top[[name, £]], expected[] {property, note}, note}.
Source: QuickBooks SESA ESTATES LTD realm 9341457863772786 (READ-ONLY) - Profit and Loss by month from 1 Sep 2026 (Rental income account), Rental income deposits, Wise bank feed (account 57) for money not yet categorised and the bank balance. Loans from Zalo / Sesa Investments are not income.
The page has tabs: Today, Money, one per property.

## People and nudges (added 17 Nov)
`people[]`: {id, name, email, me?} - who tasks can be assigned to (Eli Dzialo is `me`). Keep this list; add a partner only if Eli asks.
`tasks[].owner`: optional person id. Keep it when a task stays. Picks made on the page override it on that device only (localStorage `sesaOwners`, extra people in `sesaPeople`).
The Nudge button opens Claude (claude.ai/new?q=...) with a one-line prompt to send the nudge email from eli@zelr.co.uk to the owner, cc Eli, subject "Sesa nudge: <task title>". Replies to those threads say whether the task is done - the refresh task reads them.

## Logins (added 21 Nov)
- `data.enc.json` is encrypted with its own data key (not Eli's password). The refresh task has the key.
- `keys.json` holds that data key locked with Eli's password, so Eli's password still opens the page. Rebuild it with `SESA_PASSWORD=<Eli's password> SESA_KEY=<data key> node wrapkey.mjs` only if either changes.
- Partners (e.g. Samuel Reich, Eli Sinitsky) tap "Partner? Log in with your email" and use their Eli Hub login (Supabase project eli-hub). The page reads the data key from the `portal_keys` table, which only users with Sesa access can read. They only ever get the Sesa page.
- Never commit the data key or a plain data file.

## Rules from Eli (22 Nov)
- The Pozitive Energy / Foxglove Energy Supply Direct Debit (£377.55) is NOT for the Castleford HMO. Do not add it to the Castleford HMO (units, tasks, event, watch, top3 or money).
- Tasks can be deleted on the page (Delete button on an open task). Keep task ids stable - a deleted id stays hidden even if the refresh keeps it.

## Shared state (22 Nov)
- When signed in with email (Eli Hub / Supabase project eli-hub), Done ticks, assignments and deletes are saved for everyone in table `public.hub_state` (business_id 'sesa', item_id = task id or top3 hash). RLS: admins and partners with Sesa membership can read and write; staff cannot.
- The page pulls it on load, every 30 seconds and when the tab comes back into view.
- Password-only logins have no account, so they keep the old on-this-device behaviour (localStorage `sesaDone`, `sesaOwners`, `sesaDel`).
- Refresh task: tasks with `deleted = true` in hub_state were deleted by a partner - drop them from data.json instead of re-adding them.

## Added tasks, edits and notes (22 Nov)
- Email-logged-in users can add tasks (+ Add task under Jobs), edit any task (title, details, urgency) and post notes on a task. All saved for everyone.
- New tasks: `hub_state` rows with `custom = true` (item_id starts with `u`, `prop` = property id). Edits to refresh-made tasks: `edited = true` with the new `title` / `detail` / `level` - the page shows these over data.json.
- Notes: table `public.hub_notes` (business_id, item_id, body, author_name, author_email, created_at). Same access rules; people can delete their own notes.
- Refresh task: read hub_notes for progress on tasks (e.g. "paid", "booked") and respect edited titles; never delete custom tasks.

## Property manager (3 Dec)
- Rent book, rent statements and the safety/compliance grid on each property tab, plus a "Property manager" card on Today.
- Data lives in its own file `pm.enc.json` (same data key, `SESA_PASSWORD=<data key> node pm-encrypt.mjs pm.json`; read it with `node decrypt.mjs pm.enc.json`). It is written ONLY by the "Property manager" scheduled task, so the hub refresh never overwrites it. Never commit pm.json.
- Shape: `{updated_at, note, props: {<property id>: {company, since, collects, units[] {id, name, tenant, rent, every month|week, due_day, pays}, months[] "yyyy-mm", due[] {unit, month, amount, date, note?}, ledger[] {id, unit, month, date, amount, fee?, from, period, src, src2, ok}, flags[], comp_items[] {id, name, short, scope flat|building, every (months, 0 = one-off), law, why}, comp {"<item>:<unit id or b>": {st ok|due|missing|unknown|check|na, last?, expires?, proof?, note}}}}}`.
- Ticks on the page: hub_state ids `rent:<prop>:<unit>:<yyyy-mm>` (rent marked done for that month) and `comp:<prop>:<item>:<unit|b>` (certificate renewed / checked that day). The task folds them into pm.json.
- Rent statements open in a new tab with Print / save PDF. Only rent already due is counted.
- To add a property: add a `props` entry keyed by the property's id in data.json.
- Receipts (3 Dec): `python3 receipt.py /tmp/pm.json <prop id> <ledger id> out.pdf` makes a rent receipt with the account so far. The Property Manager task emails it to the tenant (units[].email) after each payment checked twice, cc `receipts_cc`, and records `receipt` (date sent) on the ledger line so nobody gets two.

## Payments in and statements (3 Dec)
- Rent is paid a MONTH IN ADVANCE: a payment due on 4 Dec covers 4 Dec to 3 Jan. Show and count it that way everywhere (receipts, statements, late checks).
- Money tab starts with "Payments in": money in this month vs rent due, due next 30 days, late, payments received (with sources and whether checked twice) and statements.
- Database (Supabase eli-hub, same access rules as hub_state): `public.property_payments` {business_id, prop, unit, direction in|out, category rent|deposit|airbnb|utility_recharge|agent_payout|refund|other, payer, amount, fee, received_on, due_on, period, status expected|received|late|partial|missed|cancelled|covered, source, source2, verified, ref (unique per business), statement_id, notes} and `public.property_statements` {prop, unit, kind rent|agent|bank|utility|mortgage|loan|service_charge|other, source, period_start, period_end, money_in, money_out, fees, balance, file_path, file_name, status uploaded|checked|sent|disputed|superseded, sent_to, sent_at, notes}. View `property_payments_monthly` sums by property and month.
- Refs: `pm:<prop>:<ledger id>` (from pm.json ledger), `due:<prop>:<unit>:<due date>` (from pm.json due, status expected/late/covered), `man:<id>` (added by hand on the hub). Email-logged-in viewers copy pm.json into the table automatically (at most every 10 minutes); never overwrite `man:` rows.
- Files: private storage bucket `property-docs`, path `sesa/<prop>/<unit or b>/<kind>/<timestamp>-<name>`; open with signed URLs. Also tables `property_docs` (certificates and documents) and `property_orders` (orders) are ready for the next design work.

## App layout (3 Dec, Eli: "more like good software, menu on the left, super easy logic")
- Left menu (slide-out on phones): Dashboard, Payments in, Statements, Money and costs, one page per property, Certificates, Orders, Jobs. The old bottom nav and the game-style home (streaks, badges, stories, weather) are no longer shown; `renderLegacy()` is kept in the file but unused.
- Dashboard = KPI row (rent in this month vs due, late rent, bank, open jobs, certificates) + "Needs action" (late rent, missing / due certificates, orders to approve, urgent jobs) + top priorities and watch + a properties table.
- Certificates: uploads go to `property_docs` + bucket `property-docs` and show on the compliance grid straight away as "To check" (or valid / due once `status = 'checked'`). The Property manager should set `status='checked'` (or 'rejected') after checking the document.
- Orders: `property_orders`, board requested > approved > ordered > delivered (final cost asked on delivery).
- Payment dates (8 Dec): a ledger line's date is the day the TENANT paid (from the agent's statement), not the day the agent passed it on. Put the pass-on date in `from`, e.g. "standing order to Tiger (passed to us 30 Nov)".
- HOLD (Eli, 8 Dec 2026): send NOTHING to Amber (Flat 2) - no receipts, statements or reminders - until Eli says so, and not before 15 Dec 2026. Log her payments as normal; list anything waiting for her in the Monday email.
