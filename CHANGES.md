# What changed compared to the first version

## Bugs fixed
- Home / Destinations navbar links did nothing (`href="#"`) – now real pages.
- Destination cards were hard-coded and all opened the same page – now loaded from the database,
  each card opens its own detail page.
- The search box had no action and no backend – now works (`/search/?q=`).
- `source.unsplash.com` images no longer exist – removed external images.
- `main_page`, booking pages crashed for anonymous users – `@login_required` added.
- `booking_view` called `form.save()` instead of `booking.save()` (user was never set).
- Booking a **flight** crashed in the signal (`Flight` has no `name`).
- Flight add form had missing input fields; flights had no "Select / Book" button.
- `flight_html` crashed on an invalid form (`context` was undefined).
- Booking was created by a **GET** URL (refresh = duplicate booking) – now a POST.
- `location/hello` always returned HTTP 500; `download_image` crashed (image field was commented out
  but the migration still had it).
- `bus_ud`: `instance.source = (value,)` (accidental tuple); `Bus.is_available` used a field that does not exist.
- `BusForm` had an extra required `travel_date` field that is not in the model.
- Train admin made `engine_number`, `source`… read-only so a train could not be created in the admin;
  `BookingAdmin` searched `user__username` (the User model has no username) – fixed.
- Router was mounted at `drf` so URLs became `drfplaces/` – now `/location/api/places/`.
- Typo `distination` renamed to `destination` (migration `0003` keeps existing data).

## Security
- Secrets and DB settings come from environment variables (`.env`), not from the code.
- Anyone could create/delete buses through `@csrf_exempt` endpoints – now staff only.
- The booking API returned **everybody's** bookings – now only your own (staff see all).
- `/booking/...` pages for bookings/cancel check that the booking belongs to the logged-in user.
- Logout is a POST; `next` redirects are validated; signup validates email and password.

## New features
- Search + filters + sorting + pagination on bus / train / flight lists
- Site-wide search, destinations list and detail pages
- Passengers + total price on bookings, booking confirmation page, **cancel booking**
- `base.html` layout (template inheritance) with logout and the logged-in user's name
- `seed_data` management command for sample data
- Docker Compose waits for PostgreSQL (healthcheck) and runs migrations automatically
- SQLite fallback so the project also runs without Docker
- Unit tests for accounts, locations, bookings and the API
