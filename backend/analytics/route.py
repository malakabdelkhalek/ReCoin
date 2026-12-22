"""
US19: best order for the pickups of one day.

Travel times and the line on the map come from OSRM (OpenStreetMap roads), which only receives
coordinates: no name, no address. If OSRM does not answer, distances are straight lines and
the page says so. The order itself is computed here, in both cases.
"""
import json
import logging
import urllib.request

from django.conf import settings

from .areas import distance_km

log = logging.getLogger(__name__)
CITY_SPEED = 25     # km/h, without OSRM
DETOUR = 1.3        # streets are longer than a straight line, without OSRM
MAX_STOPS = 25


def _osrm(service, points, query):
    if not settings.OSRM_URL:
        raise OSError("OSRM is turned off")
    where = ";".join(f"{lng:.5f},{lat:.5f}" for lng, lat in points)
    request = urllib.request.Request(f"{settings.OSRM_URL}/{service}/v1/driving/{where}?{query}",
                                     headers={"User-Agent": "ReCoin student project"})
    with urllib.request.urlopen(request, timeout=2) as answer:
        data = json.load(answer)
    if data.get("code") != "Ok":
        raise ValueError(data.get("code"))
    return data


def matrices(points):
    """(minutes, km, from_osrm) between every pair of points."""
    try:
        data = _osrm("table", points, "annotations=duration,distance")
        if any(v is None for table in ("durations", "distances") for row in data[table] for v in row):
            raise ValueError("no road between two points")
        return ([[v / 60 for v in row] for row in data["durations"]],
                [[v / 1000 for v in row] for row in data["distances"]], True)
    except (OSError, ValueError, KeyError) as error:
        log.warning("OSRM unavailable, using straight lines: %s", error)
        km = [[distance_km(*a, *b) * DETOUR for b in points] for a in points]
        return [[d / CITY_SPEED * 60 for d in row] for row in km], km, False


def length(order, cost):
    return sum(cost[a][b] for a, b in zip(order, order[1:]))


def best_order(cost, fixed_start):
    """
    Shortest open path through every point: nearest neighbour from each possible first
    stop, then improved by reversing or moving parts until nothing gets better.
    """
    n = len(cost)
    if n < 2:
        return list(range(n))
    best = None
    for first in range(1 if fixed_start else 0, n):
        order = [0, first] if fixed_start else [first]
        left = set(range(n)) - set(order)
        while left:
            order.append(min(left, key=lambda j: cost[order[-1]][j]))
            left.remove(order[-1])
        current, improved = length(order, cost), True
        while improved:
            improved = False
            low = 1 if fixed_start else 0
            for i in range(low, n):
                for j in range(low, n):
                    if i == j:
                        continue
                    moved = order[:i] + order[i + 1:]
                    moved.insert(j, order[i])
                    options = [moved]
                    if i < j:
                        options.append(order[:i] + order[i:j + 1][::-1] + order[j + 1:])
                    for option in options:
                        value = length(option, cost)
                        if value < current - 1e-9:
                            order, current, improved = option, value, True
        if best is None or current < best[0]:
            best = (current, order)
    return best[1]


def road_line(points):
    """[[lat, lng], …] along the streets, or None."""
    try:
        data = _osrm("route", points, "overview=full&geometries=geojson")
        return [[lat, lng] for lng, lat in data["routes"][0]["geometry"]["coordinates"]]
    except (OSError, ValueError, KeyError, IndexError):
        return None


def plan(stops, start=None):
    """
    stops: [{"longitude", "latitude", …}] in the order of the collector's list.
    Returns the stops in the best order, with the distance and time from the previous one.
    """
    points = ([start] if start else []) + [(s["longitude"], s["latitude"]) for s in stops]
    minutes, km, roads = matrices(points)
    order = best_order(minutes, bool(start))
    shift = 1 if start else 0
    result = []
    for position, i in enumerate(order):
        if i < shift:
            continue
        previous = order[position - 1] if position else None
        result.append({**stops[i - shift],
                       "km": round(km[previous][i], 1) if previous is not None else 0,
                       "minutes": round(minutes[previous][i]) if previous is not None else 0})
    line = road_line([points[i] for i in order]) if roads and len(order) > 1 else None
    listed = list(range(len(points)))
    return {
        "stops": result, "roads": roads,
        "line": line or [[points[i][1], points[i][0]] for i in order],
        "total_km": round(length(order, km), 1), "total_minutes": round(length(order, minutes)),
        "list_km": round(length(listed, km), 1), "list_minutes": round(length(listed, minutes)),
    }
