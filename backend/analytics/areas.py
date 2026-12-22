"""Areas of the dashboards: the nearest centre within 25 km. A new city is one more line."""
import math
import unicodedata

# name, longitude, latitude (approximate centres)
AREAS = [
    ("Tunis Centre", 10.1815, 36.8008),
    ("Les Berges du Lac", 10.2318, 36.8330),
    ("Le Bardo", 10.1406, 36.8092),
    ("El Menzah", 10.1760, 36.8390),
    ("Ariana", 10.1647, 36.8625),
    ("La Marsa", 10.3247, 36.8782),
    ("La Goulette", 10.3050, 36.8181),
    ("Ben Arous", 10.2189, 36.7531),
    ("Manouba", 10.0972, 36.8081),
    ("Bizerte", 9.8739, 37.2744),
    ("Nabeul", 10.7376, 36.4561),
    ("Sousse", 10.6346, 35.8256),
    ("Monastir", 10.8113, 35.7643),
    ("Mahdia", 11.0622, 35.5047),
    ("Kairouan", 10.0963, 35.6781),
    ("Sfax", 10.7600, 34.7400),
    ("Gabès", 10.0982, 33.8815),
    ("Gafsa", 8.7842, 34.4250),
]
OTHER, UNKNOWN = "Other", "Not located"
MAX_KM = 25


def distance_km(lng1, lat1, lng2, lat2):
    """Straight line on the globe (haversine)."""
    a, b = math.radians(lat1), math.radians(lat2)
    h = (math.sin((b - a) / 2) ** 2
         + math.cos(a) * math.cos(b) * math.sin(math.radians(lng2 - lng1) / 2) ** 2)
    return 12742 * math.asin(math.sqrt(h))


def _plain(text):
    return unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()


# Words looked for in an address when there is no position on the map
_WORDS = [(_plain(name).replace("les berges du ", "").replace("le ", ""), name) for name, *_ in AREAS]


def area_of(lng, lat, address=""):
    if lng is not None and lat is not None and not (math.isnan(lng) or math.isnan(lat)):
        km, name = min((distance_km(lng, lat, x, y), name) for name, x, y in AREAS)
        return name if km <= MAX_KM else OTHER
    padded = f" {_plain(address if isinstance(address, str) else '').replace(',', ' ')} "
    for word, name in _WORDS:
        if f" {word} " in padded:
            return name
    return "Tunis Centre" if " tunis " in padded else UNKNOWN
