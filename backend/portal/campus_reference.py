"""Original schematic from the supplied campus photo and spoken zone directions.

Not surveyed: building extents, booth dimensions and boundary positions are
schematic. The supplied image is not included in the software.
"""

MAP_WIDTH = 900
MAP_HEIGHT = 856
NO_BOOTH = "no_booths"


def zone(label, kind, x, y, w, h):
    return dict(label=label, kind=kind, x=x, y=y, w=w, h=h)


REFERENCE_ZONES = [
    zone("Block A", "building", 47, 59, 104, 178),
    zone("Lawn", "green", 52, 307, 169, 489),
    zone("Block D", "building", 696, 145, 112, 245),
    zone("Block C", "building", 696, 431, 93, 393),
    zone("01  D forecourt", "fairground", 437, 145, 245, 245),
    zone("02  C lawn", "fairground", 505, 431, 177, 393),
    zone("03  West square", "fairground", 160, 145, 245, 245),
    zone("Gate walkway", "divider", 246, 145, 47, 674),
    zone("West junction", "divider", 51, 255, 195, 27),
    zone("D–C intersection", "divider", 293, 401, 515, 20),
    zone("Main gate", "entrance", 212, 819, 115, 31),
]

REFERENCE_BOOTHS = {
    "A01": ("D forecourt · upper west", 451, 190, 62, 43),
    "A02": ("D forecourt · north center", 529, 190, 62, 43),
    "A03": ("D forecourt · upper east", 606, 190, 62, 43),
    "A04": ("D forecourt · east side", 606, 241, 62, 43),
    "A05": ("D forecourt · east side", 606, 292, 62, 43),
    "A06": ("D forecourt · lower east", 606, 342, 62, 43),
    "A07": ("D forecourt · west side", 451, 241, 62, 43),
    "A08": ("D forecourt · west side", 451, 292, 62, 43),
    "A09": ("D forecourt · lower west", 451, 342, 62, 43),
    **{
        f"B{index * 2 + column + 1:02}": (
            f"C lawn · {'west' if column == 0 else 'east'} row {index + 1}",
            519 + 77 * column,
            479 + 56 * index,
            71,
            44,
        )
        for index in range(6)
        for column in range(2)
    },
    "C01": ("West square · upper left", 176, 191, 55, 44),
    "C02": ("West square · upper right", 326, 191, 55, 44),
    "C03": ("West square · middle right", 326, 266, 55, 44),
    "C04": ("West square · lower right", 326, 339, 55, 44),
    "C05": ("West square · lower left", 176, 339, 55, 44),
}


def blocked_position(zones, x, y, w, h):
    return next(
        (
            z["label"]
            for z in zones
            if z["kind"] in {NO_BOOTH, "divider"}
            and x < z["x"] + z["w"]
            and z["x"] < x + w
            and y < z["y"] + z["h"]
            and z["y"] < y + h
        ),
        None,
    )


def placement_issue(zones, x, y, w, h):
    blocked = blocked_position(zones, x, y, w, h)
    if blocked:
        return f"Keep the booth outside this no-booth area: {blocked}."
    if any(z["kind"] == "divider" for z in zones) and not any(
        z["kind"] == "fairground"
        and z["x"] <= x
        and z["y"] <= y
        and x + w <= z["x"] + z["w"]
        and y + h <= z["y"] + z["h"]
        for z in zones
    ):
        return "Keep the entire booth inside one of the shaded fair areas."
    return None
