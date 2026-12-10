# Sprint 2 validation — demo script (≈ 7 minutes)

**Goal of the sprint:** Collection and rewards — pickup requests, QR code validation, Coins, offers and coupons, notifications.

## Before the session
1. Start PostgreSQL, the backend (`python manage.py runserver 8001`) and the frontend (`npm start`).
2. Run `python manage.py seed_demo` (gives the demo accounts below).
3. Open **3 browser windows** (or normal + private + another browser) so 3 people stay logged in:
   - Window 1: **amira** (citizen) · Window 2: **sami** (collector) · Window 3: **cafe_jasmin** (business)
   - Password for all: `Recoin2026!`
4. Have the QR code ready on a phone: log in as amira on the phone, open *My Coins*. (Or take a screenshot of it for “Scan an Image File”.)

## The story
| # | Who | Action | What to say |
|---|---|---|---|
| 1 | amira | *Declare Waste* → show 3 pending declarations | “Sprint 1: the citizen declares sorted waste.” |
| 2 | amira | *Pickups* → tick 2 declarations, address, tomorrow, *Use my location* → **Request pickup** | “FR13: she asks for a home pickup.” |
| 3 | sami | *Pickup Requests* → request appears on the map → **Accept** | “FR5: the collector accepts. Only one collector can take it.” |
| 4 | amira | 🔔 shows 1 → open notifications: “sami accepted your pickup” | “FR18: automatic notification.” |
| 5 | sami | **Scan QR & validate** → scan amira's phone (or *Paste code*) | “The QR code is signed by the server, so it can't be faked.” |
| 6 | sami | Change one quantity (e.g. 15 cans → 12) → total updates → **Confirm** | “The collector weighs/counts: Coins are paid on the **real** quantity.” |
| 7 | amira | *My Coins* → balance + history line “Collection #…” | “FR6 + FR7: Coins credited automatically, every movement is recorded.” |
| 8 | cafe_jasmin | *My Offers* → publish “Free croissant – 30 Coins” | “FR9: businesses create offers. All citizens get notified.” |
| 9 | amira | *Offers* → **Redeem** “Free espresso” (50) → coupon `RC-XXXX-XXXX` | “FR8: Coins → coupon. Balance and stock are checked.” |
| 10 | cafe_jasmin | *Coupons* → type the code → **Check** → **Mark as used** → try again → refused | “FR9: the business validates the coupon, once only.” |
| 11 | amira | 🔔 “Your coupon was used at cafe_jasmin” · *My Coins* shows −50 | “Full loop closed.” |

## If the supervisor asks…
- **Can someone credit Coins to themselves?** No: only an approved collector can validate, only pending declarations of the scanned citizen, each declaration once. Tested in `pickups/tests/test_sprint2.py`.
- **Two clicks on Redeem?** The citizen row is locked during redemption (`select_for_update`), so the same Coins can't be spent twice.
- **Where is the balance stored?** It isn't — it's the sum of the `CoinTransaction` ledger, so it's always traceable (non-functional requirement “Reliability”).
- **Real-time notifications?** Polling every 15 s in this sprint; Django Channels planned later.
- **Tests:** `python manage.py test pickups` → 15 tests OK. API docs: `/api/docs/`.

## Backup if the camera doesn't work
Use **Scan an Image File** with a screenshot of the QR, or **Paste code** (amira → *My Coins* → *Copy code*).
