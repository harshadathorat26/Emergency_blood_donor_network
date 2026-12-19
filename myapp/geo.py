from math import asin, cos, radians, sin, sqrt
from threading import Lock

from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

_cache = {}
_lock = Lock()
_lookup = None


def geocode_city(city):
    global _lookup
    try:
        city = city.strip()
        key = city.casefold()
        if not key:
            return None
        # Share the cache and one-request-per-second limit across local threads.
        with _lock:
            if key not in _cache:
                _cache[key] = None
                if _lookup is None:
                    service = Nominatim(user_agent="blood_donor_network_pccoe", timeout=5)
                    _lookup = RateLimiter(service.geocode, min_delay_seconds=1,
                                          max_retries=0, swallow_exceptions=False)
                place = _lookup(f"{city}, India")
                if place:
                    _cache[key] = (float(place.latitude), float(place.longitude))
            return _cache[key]
    except Exception:
        return None


def haversine_km(lat1, lon1, lat2, lon2):
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * 6371 * asin(sqrt(min(1, a)))
