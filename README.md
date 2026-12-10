# ♻️ ReCoin

**Turn recyclable waste into value.** ReCoin is a web platform where citizens declare sorted recyclable waste, get it collected at home or bring it to a drop-off point, and earn **Coins** for it. Collectors validate each collection by scanning the citizen's QR code, and citizens spend their Coins on discount coupons at local businesses.

![Django](https://img.shields.io/badge/Django-092E20?style=flat-square&logo=django&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%20%2B%20PostGIS-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=flat-square&logo=leaflet&logoColor=white)
![Status](https://img.shields.io/badge/status-Sprint%202%20done-brightgreen?style=flat-square)
![Tests](https://img.shields.io/badge/tests-15%20passing-brightgreen?style=flat-square)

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

## Demo

- Demo video: [`docs/sprint-2/ReCoin_Sprint2_Demo.mp4`](docs/sprint-2/ReCoin_Sprint2_Demo.mp4)
- Demo script and test accounts: [`SPRINT2_DEMO.md`](SPRINT2_DEMO.md)

## Architecture

```
React (frontend/)  ──Axios + JWT──►  Django REST API (backend/)  ──►  PostgreSQL + PostGIS
  pages: auth, citizen,                 apps: users, waste, locations,
  collector, business, admin                  pickups, rewards, notifications
```

Business rules live in each app's `services.py`, so they are written once, reused by the views and covered by tests.

| Layer | Tech |
|---|---|
| Frontend | React 19, React Router, Axios, React-Leaflet, html5-qrcode, qrcode.react |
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

## Roadmap

- [x] Sprint 1: accounts, declarations, drop-off map
- [x] Sprint 2: pickups, QR validation, Coins, offers and coupons, notifications
- [ ] Sprint 3: businesses and factories (material lots, scheduled and bulky pickups, Eco Points, factory orders)
- [ ] Sprint 4: data and AI
- [ ] Sprint 5: finalisation and deployment
- [ ] Real-time notifications with Django Channels

## Team

Web project 2026/2027, 4-SDIAE, TEK-UP University. Supervised by Abdelaziz Menchari.

- **Tasnim Ahmadi**
- **Malak Abdelkhalek**: [GitHub](https://github.com/malakabdelkhalek) · [LinkedIn](https://www.linkedin.com/in/malak-abdelkhalek-5474b12a6/)
- **Ayoub Ben Tili**
