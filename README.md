# SandeeWay – Travel Booking Website

A Django web application to browse destinations and book **bus, train and flight** tickets,
with a REST API built using Django REST Framework.

## Screenshots

| Home | Destinations |
|---|---|
| ![Home](docs/screenshots/home.png) | ![Destinations](docs/screenshots/destinations.png) |

| Search & filters | My bookings |
|---|---|
| ![Bus search](docs/screenshots/bus-search.png) | ![My bookings](docs/screenshots/my-bookings.png) |

## Features

- Sign up / login / logout (custom email-based user model), token login for the API
- **300 destinations** (100 in Tamil Nadu, 100 in India, 100 around the world) with photos from Wikipedia,
  a destination list page and a detail page for each place
- **Search**: a site-wide search box (destinations + routes) and filters on the bus / train / flight
  lists (from, to, date, max price, sort) with pagination
- **Buses** between Tamil Nadu places, **trains** between Indian places and **flights** between world cities
  (sample data: prices and travel times are calculated from the distance between the places)
- Booking flow: select a vehicle → choose date and passengers → confirmation page
- **My Bookings** page with vehicle details, total price and **cancel booking**
- Every booking is also appended to `booking_details.csv` (Django signal)
- Admin panel for all models; staff users can add buses/trains/flights from the website
- REST API (`/booking/busview/`, `trainview/`, `flightview/`, `bookview/`, `/location/api/places/`)
  with search and ordering
- Automated tests (`python manage.py test`)

## Tech stack

Python 3.11 · Django 5.2 · Django REST Framework · PostgreSQL (SQLite fallback) · Docker

## Getting started

```bash
git clone https://github.com/Sanjay-T-dev/YOUR-REPO-NAME.git
cd YOUR-REPO-NAME
```

### Run with Docker (recommended)

```bash
docker-compose up --build
```

In a second terminal:

```bash
docker-compose exec web python manage.py createsuperuser
docker-compose exec web python manage.py seed_data            # 300 places + buses, trains, flights
docker-compose exec web python manage.py fetch_place_images   # place photos (needs internet)
```

Open http://localhost:8000 (admin panel: http://localhost:8000/admin).
Migrations run automatically when the container starts.

### Run without Docker (SQLite)

```bash
python -m venv venv
venv\Scripts\activate            # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_data
python manage.py fetch_place_images
python manage.py runserver
```

If the environment variable `DB_HOST` is not set, the project uses SQLite automatically.

## Sample data and photos

- `seed_data` creates the 300 places and the buses, trains and flights between them
  (`--days 7` creates 7 days of departures instead of 3). It is safe to run many times.
- `fetch_place_images` downloads a photo for each place from Wikipedia. Try
  `fetch_place_images --limit 5` first. Run it again to continue where it stopped.
  A few small towns have no photo: add one in the admin (Places → Images).

## Configuration

Copy `.env.example` to `.env` and change the values (Docker Compose reads it automatically).
Settings read these environment variables: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`,
`DJANGO_ALLOWED_HOSTS`, `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_PORT`.

## Run the tests

```bash
python manage.py test            # or: docker-compose exec web python manage.py test
```

## Main URLs

| URL | What |
|---|---|
| `/` | Home |
| `/location/destinations/` | All destinations |
| `/search/?q=goa` | Site-wide search |
| `/main` | Choose bus / train / flight (login needed) |
| `/booking/bus/`, `/booking/train/`, `/booking/flights/` | Lists with filters |
| `/booking/booking` | My bookings |
| `/token` | `POST {"email","password"}` → API token |
| `/booking/bookview/`, `busview/`, `trainview/`, `flightview/` | REST API |

## Project structure

```
account/    custom User model, signup/login/logout, home, search, contact
booking/    Bus, Train, Flight, Booking models, booking views, REST API, seed_data command
location/   Places and PlaceImage models, destination pages, REST API, fetch_place_images command
Travel/     project settings and root urls
docs/       screenshots used in this README
```

## Credits

Place photos come from Wikipedia / Wikimedia Commons and are used under their free licences.
The photos are not stored in this repository; the `fetch_place_images` command downloads them.

Built by [Sanjay-T-dev](https://github.com/Sanjay-T-dev).
