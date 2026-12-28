"""Plot-boundary helpers. Pure Python, no Earth Engine."""
import math

MAX_PLOT_HA = 500
MAX_VERTICES = 100


def parse_polygon(text):
    """Turn "lng,lat;lng,lat;..." into a tuple of (lng, lat) pairs, or raise ValueError."""
    try:
        points = [tuple(float(part) for part in pair.split(",")) for pair in text.split(";") if pair.strip()]
    except ValueError:
        raise ValueError("Plot boundary must look like 'lng,lat;lng,lat;...'.") from None
    if any(len(point) != 2 for point in points):
        raise ValueError("Each plot boundary point needs a longitude and a latitude.")
    if len(points) > 1 and points[0] == points[-1]:
        points = points[:-1]
    if not 3 <= len(points) <= MAX_VERTICES:
        raise ValueError(f"A plot boundary needs 3 to {MAX_VERTICES} points.")
    if any(abs(lng) > 180 or abs(lat) > 90 for lng, lat in points):
        raise ValueError("Plot boundary coordinates are out of range.")
    area = area_ha(points)
    if area <= 0:
        raise ValueError("The plot boundary has no area. Check that the points are not in a line.")
    if area > MAX_PLOT_HA:
        raise ValueError(f"The plot is {area:.0f} ha. The limit is {MAX_PLOT_HA} ha.")
    return tuple(points)


def area_ha(points):
    """Approximate area in hectares for (lng, lat) points. Fine for plot-sized shapes."""
    lng0 = sum(p[0] for p in points) / len(points)
    lat0 = sum(p[1] for p in points) / len(points)
    kx = 111_320 * math.cos(math.radians(lat0))
    ky = 110_574
    xy = [((lng - lng0) * kx, (lat - lat0) * ky) for lng, lat in points]
    twice = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(xy, xy[1:] + xy[:1]))
    return abs(twice) / 2 / 10_000


def centroid(points):
    """Simple average of the corners, which is close enough to place the map pin."""
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))
