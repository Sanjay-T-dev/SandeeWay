"""
Downloads a photo for every place that has no photo yet.

The photos come from Wikipedia (free images from Wikimedia Commons).
It needs an internet connection and it is safe to run many times:
places that already have a photo are skipped, so you can stop (Ctrl+C) and continue later.

    python manage.py fetch_place_images               # every place without a photo
    python manage.py fetch_place_images --limit 5     # try with 5 places first
    python manage.py fetch_place_images --only Bali   # just one place
"""

import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify
from PIL import Image

from booking.management.commands.seed_data import TAMIL_NADU
from location.models import PlaceImage, Places

SUMMARY_API = "https://en.wikipedia.org/api/rest_v1/page/summary/"
HEADERS = {
    "User-Agent": "SandeeWayStudentProject/1.0 (learning project; Django management command)",
    "Accept": "application/json",
}
TAMIL_NADU_NAMES = {row[0] for row in TAMIL_NADU}
MAX_DOWNLOAD_BYTES = 8 * 1024 * 1024
# pages whose picture is usually just a map, not a photo of the place
SKIP_TITLE_WORDS = ("constituency", "district", "lok sabha", "taluk")


# Places whose Wikipedia page has a different name
TITLE_OVERRIDES = {
    "New York": "New York City",
    "Leh Ladakh": "Leh",
    "Konark": "Konark Sun Temple",
    "Ellora": "Ellora Caves",
    "Hogenakkal": "Hogenakkal Falls",
    "Thiruparankundram": "Thiruparankundram Subramanya Swamy Temple",
    "Washington DC": "Washington, D.C.",
}


def title_candidates(name, country):
    """Wikipedia page titles to try, best first (many town names are ambiguous)."""
    if name in TITLE_OVERRIDES:
        return [TITLE_OVERRIDES[name]]
    if name in TAMIL_NADU_NAMES:
        return [f"{name}, Tamil Nadu", name]
    if country == "India":
        return [name, f"{name}, India"]
    return [name, f"{name}, {country}"]


def search_hint(name, country):
    return "Tamil Nadu" if name in TAMIL_NADU_NAMES else country


def resize_thumbnail(url, width):
    """Wikipedia gives a small (320px) thumbnail URL; ask for a bigger one."""
    return re.sub(r"/\d+px-([^/]+)$", rf"/{width}px-\1", url)


def http_get(url, retries=4):
    """
    Download a URL. Waits and tries again when Wikipedia says 'too many requests'
    or when the internet is slow (timeouts, SSL handshake errors).
    """
    for attempt in range(retries):
        request = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read(MAX_DOWNLOAD_BYTES)
        except urllib.error.HTTPError as error:
            if error.code == 429 and attempt < retries - 1:
                time.sleep(5 * (attempt + 1))
                continue
            raise
        except OSError:  # timeouts, SSL handshake problems, connection resets
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
                continue
            raise


def search_image_urls(name, country):
    """
    Last try: search Wikipedia for the place and take the first result that has a
    picture and whose title contains the place name.
    """
    query = urllib.parse.urlencode(
        {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": f"{name} {search_hint(name, country)}",
            "gsrlimit": 5,
            "prop": "pageimages",
            "piprop": "thumbnail",
            "pithumbsize": 960,
        }
    )
    data = json.loads(http_get("https://en.wikipedia.org/w/api.php?" + query))
    pages = sorted(
        (data.get("query") or {}).get("pages", {}).values(),
        key=lambda page: page.get("index", 99),
    )
    words = [w for w in re.split(r"\W+", name.lower()) if len(w) >= 3]
    for page in pages:
        thumbnail = (page.get("thumbnail") or {}).get("source")
        title = page.get("title", "")
        if not thumbnail or thumbnail.lower().endswith(".svg"):
            continue
        if any(skip in title.lower() for skip in SKIP_TITLE_WORDS):
            continue
        if any(word in title.lower() for word in words):
            return title, [thumbnail, resize_thumbnail(thumbnail, 500)]
    return None, []


def find_image_urls(name, country):
    """Returns (wikipedia_title, [image urls to try, best first]) or (None, [])."""
    for title in title_candidates(name, country):
        url = SUMMARY_API + urllib.parse.quote(title.replace(" ", "_"), safe=",")
        try:
            data = json.loads(http_get(url))
        except urllib.error.HTTPError as error:
            if error.code == 404:
                continue  # this title does not exist, try the next one
            raise
        if data.get("type") == "disambiguation":
            continue  # "Salem" could mean many places, try the next title

        thumbnail = (data.get("thumbnail") or {}).get("source")
        original = (data.get("originalimage") or {}).get("source")
        urls = []
        if thumbnail:
            urls = [resize_thumbnail(thumbnail, 960), resize_thumbnail(thumbnail, 500), thumbnail]
        elif original:
            urls = [original]
        urls = [u for u in urls if not u.lower().endswith(".svg")]
        if urls:
            return title, urls
    return search_image_urls(name, country)


def download_image(urls):
    """Download the first url that is a real image. Returns (bytes, extension)."""
    for url in urls:
        try:
            body = http_get(url)
            picture = Image.open(io.BytesIO(body))
            picture.verify()  # make sure it is really an image
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, SyntaxError):
            continue
        extension = (picture.format or "JPEG").lower()
        return body, "jpg" if extension == "jpeg" else extension
    return None, None


class Command(BaseCommand):
    help = "Download a photo (from Wikipedia) for places that have none."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=0, help="only handle this many places")
        parser.add_argument("--only", default="", help="only this place name, e.g. --only Bali")
        parser.add_argument("--delay", type=float, default=0.4, help="seconds to wait between places")
        parser.add_argument(
            "--redo", default="",
            help='delete the photo of these places and download a new one, e.g. --redo "Avadi,Paramakudi"',
        )

    def handle(self, *args, **options):
        redo_names = [name.strip() for name in options["redo"].split(",") if name.strip()]
        for photo in PlaceImage.objects.filter(location__name__in=redo_names):
            photo.image.delete(save=False)  # remove the file too
            photo.delete()

        places = Places.objects.filter(images__isnull=True).order_by("name")
        if options["only"]:
            places = places.filter(name__iexact=options["only"])
        if options["limit"] > 0:
            places = places[: options["limit"]]
        places = list(places)
        total = len(places)
        if total == 0:
            self.stdout.write("Nothing to do: every place already has a photo.")
            return

        self.stdout.write(f"Fetching photos for {total} places... (Ctrl+C to stop, run again to continue)")
        saved, missing, network_errors_in_a_row = 0, [], 0

        for index, place in enumerate(places, start=1):
            label = f"[{index}/{total}] {place.name}"
            try:
                title, urls = find_image_urls(place.name, place.country)
                data, extension = download_image(urls) if urls else (None, None)
                network_errors_in_a_row = 0
            except (urllib.error.URLError, TimeoutError, ValueError) as error:
                network_errors_in_a_row += 1
                self.stdout.write(self.style.WARNING(f"{label}: network problem ({error})"))
                missing.append(place.name)
                if network_errors_in_a_row >= 10:
                    raise CommandError(
                        "Cannot reach Wikipedia. Check your internet connection and run the command again."
                    )
                self.stdout.write("   internet is slow, waiting 15 seconds before the next place...")
                time.sleep(15)
                continue

            if data is None:
                self.stdout.write(self.style.WARNING(f"{label}: no photo found"))
                missing.append(place.name)
            else:
                photo = PlaceImage(location=place)
                photo.image.save(f"{slugify(place.name)}.{extension}", ContentFile(data), save=True)
                saved += 1
                self.stdout.write(self.style.SUCCESS(f"{label}: saved  (Wikipedia: {title})"))
            time.sleep(options["delay"])

        self.stdout.write(self.style.SUCCESS(f"Done. {saved} photos saved, {len(missing)} without photo."))
        if missing:
            self.stdout.write(
                "No photo for: " + ", ".join(missing)
                + "\nYou can add these yourself in the admin: Places -> open the place -> Images."
            )
