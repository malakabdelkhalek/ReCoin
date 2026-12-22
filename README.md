# ♻️ ReCoin

**Turn recyclable waste into value.** ReCoin is a web platform where citizens declare sorted recyclable waste, get it collected at home or bring it to a drop-off point, and earn **Coins** for it. Collectors validate each collection by scanning the citizen's QR code, and citizens spend their Coins on discount coupons at local businesses.

![Django](https://img.shields.io/badge/Django-092E20?style=flat-square&logo=django&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%20%2B%20PostGIS-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=flat-square&logo=leaflet&logoColor=white)
![Status](https://img.shields.io/badge/status-Sprint%203%20done-brightgreen?style=flat-square)
![Tests](https://img.shields.io/badge/tests-100%20passing-brightgreen?style=flat-square)

---

## Features

### Sprint 1: accounts and declarations
- **Accounts and roles**: citizen, business, collector, factory and admin, with JWT login. Partner accounts wait for admin approval.
- **Waste declarations**: a citizen declares a material and a quantity, with an optional photo. Each material has its own Coin rate (per kg, litre or unit).
- **Drop-off map**: drop-off points are stored as PostGIS coordinates and shown on a Leaflet map with the materials each one accepts.
- **Admin panel**: approve pending accounts and manage materials, declarations and locations.

### Sprint 2: collection and rewards
- **Home pickups**: a citizen requests a pickup for pending declarations; one approved collector accepts it.
- **QR validation**: the collector scans the citizen's signed QR code and enters the real quantity (0 rejects the waste).
- **Coin ledger**: Coins = verified quantity × material rate. There is no balance column: the balance is the sum of all transactions.
- **Offers and QR coupons**: businesses publish offers paid in Coins; citizens redeem them for a QR coupon that the business validates once.
- **Notifications**: bell with unread count for pickup accepted, Coins earned, new offer and coupon used.
- **Safety**: role and approval checked on every endpoint, database transactions and row locks (no double payment or double spend).

### Sprint 3: businesses and factories
- **Regular pickups** (US11): a business sets a weekly schedule (e.g. oil and bottles every Monday); the pickups of the coming week are created automatically.
- **Bulky items** (US12): a business asks for old machines or furniture to be removed, with a description and an optional photo.
- **Eco Points and green label** (US13): collectors enter what they really collected; the business earns Eco Points (a ledger, like Coins). The Bronze / Silver / Gold label depends on the points earned and on regular pickups in the last 90 days.
- **Visibility** (US14): businesses spend Eco Points to be featured on the map, send a notification to citizens, or show a banner on the offers page.
- **Lots** (US10): collectors group verified items of one material into a lot with a price and a region; factories that need this material are notified.
- **Factory orders and traceability** (US16): factories publish their needs, order lots, and see where each lot comes from (citizens stay anonymous). Delivered lots give the factory Eco Points.

## Demo

- Demo video: [`docs/sprint-2/ReCoin_Sprint2_Demo.mp4`](docs/sprint-2/ReCoin_Sprint2_Demo.mp4)
- Demo script and test accounts: [`SPRINT2_DEMO.md`](SPRINT2_DEMO.md)

## Architecture

```
React (frontend/)  ──Axios + JWT──►  Django REST API (backend/)  ──►  PostgreSQL + PostGIS
  pages: auth, citizen, collector,       apps: users, waste, locations,
  business, factory, admin                    pickups, rewards, notifications,
                                              business, lots
```

Business rules live in each app's `services.py`, so they are written once, reused by the views and covered by tests.

| Layer | Tech |
|---|---|
| Frontend | React 19, Three.js (landing page), React Router, Axios, React-Leaflet, html5-qrcode, qrcode.react |
| Backend | Django 5, Django REST Framework, SimpleJWT, GeoDjango, drf-spectacular (API docs) |
| Database | PostgreSQL + PostGIS |

## Quick start

Requirements: Python 3.10+, Node.js 18+, PostgreSQL with the PostGIS extension, and GDAL (needed by GeoDjango).

```bash
# Backend (from the repository root)
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cd backend
cp .env.example .env          # then fill in SECRET_KEY and the database settings
python manage.py migrate
python manage.py seed_demo    # optional: demo accounts and data
python manage.py generate_pickups   # creates the scheduled business pickups of the week (run daily)
python manage.py runserver 8001
```

```bash
# Frontend (new terminal, from the repository root)
cd frontend
npm install
npm start
```

The frontend calls the API at `http://127.0.0.1:8001/api`. API docs (Swagger): `http://127.0.0.1:8001/api/docs/`.

Run the tests:

```bash
cd backend
python manage.py test
```

Full setup guide (database, PostGIS, admin account, API endpoints): see **[SETUP.md](SETUP.md)**.

## Data and AI (Sprint 4)

| Story | Page | How it works |
|---|---|---|
| US17 impact dashboard | Admin, Impact | ETL (pandas, SQLAlchemy) to a PostgreSQL star schema `warehouse`: weight and CO₂ avoided by material, area and month |
| US18 volume forecasts | Factory, Forecasts | Prophet, tested on the last 12 months against a simple 3-month average; the closer method is used and its error is shown |
| US19 optimised route | Collector, My Route | OSRM road times, order computed in `analytics/route.py`; straight-line estimate if OSRM does not answer |
| US20 suspicious declarations | Admin, To Check | Isolation Forest (scikit-learn) with a reason in plain words; an admin always decides |

```bash
python manage.py simulate_data   # three years of simulated collections (--delete removes them)
python manage.py run_etl         # warehouse, forecasts, alerts; run it every night with cron
```

- The warehouse holds no names, accounts, addresses or positions. The pages say when the data is simulated.
- Power BI can open the views `warehouse.v_collection`, `warehouse.v_monthly_impact` and `warehouse.v_forecast`.
- CO₂ factors and their sources are in `analytics/factors.py`, and can be changed in `/admin/`. The weights of one bottle or can are our assumptions.
- OSRM's public demonstration server receives the coordinates of the pickups, nothing else. Set `OSRM_URL=` in `.env` to send nothing, or use your own server.

## Rankings, Green Awards and reports (Sprint 5)

- **Rankings**: every category of the specification, by weight verified by a collector, for the month or the year. Citizens and collectors are anonymous unless they tick the box in their profile.
- **Green Awards**: the admin previews the winners of a year and publishes them. Winners get a printable certificate; businesses and factories are featured on the map for a year. A publication can be taken back.
- **Impact report**: printable (or PDF) and Excel (CSV) report by year and area. Groups of fewer than 5 people or businesses are merged or hidden.

## Roadmap

- [x] Sprint 1: accounts, declarations, drop-off map
- [x] Sprint 2: pickups, QR validation, Coins, offers and coupons, notifications
- [x] Sprint 3: businesses and factories (lots, scheduled and bulky pickups, Eco Points, green label, visibility, factory orders)
- [x] Sprint 4: data and AI (US17 to US20)
- [x] Sprint 5: rankings, Green Awards and impact reports (US21)
- [ ] Deployment
- [ ] Real-time notifications with Django Channels

## Team

Web project 2026/2027, 4-SDIAE, TEK-UP University. Supervised by Abdelaziz Menchari.

- **Tasnim Ahmadi**
- **Malak Abdelkhalek**: [GitHub](https://github.com/malakabdelkhalek) · [LinkedIn](https://www.linkedin.com/in/malak-abdelkhalek-5474b12a6/)
- **Ayoub Ben Tili**
