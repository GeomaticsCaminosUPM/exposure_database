"""``exposure-database`` command line."""

from __future__ import annotations

import argparse

from .api import build


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="exposure-database", description="Build a building exposure database.")
    p.add_argument("aoi", help="AOI vector file, or 'minx,miny,maxx,maxy' (EPSG:4326)")
    p.add_argument("-o", "--output", default="exposure.gpkg")
    p.add_argument("--footprints", help="Own footprints file (skips the download)")
    p.add_argument("-s", "--sources", nargs="+")
    p.add_argument("--no-height", action="store_true")
    p.add_argument("--no-roof", action="store_true")
    p.add_argument("--no-year", action="store_true")
    p.add_argument("--no-attributes", action="store_true")
    p.add_argument("--interactive", action="store_true", help="Ask for roof cluster labels")
    p.add_argument("--vantor", help="Your own Vantor footprints file")
    p.add_argument("--floor-height", type=float, help="Metres per floor (default: mean of good data, else 3)")
    p.add_argument("--cache-dir")
    a = p.parse_args(argv)
    aoi = tuple(float(v) for v in a.aoi.split(",")) if a.aoi.count(",") == 3 else a.aoi
    gdf = build(
        aoi,
        a.footprints,
        a.output,
        height=not a.no_height,
        roof=not a.no_roof,
        year=not a.no_year,
        attributes=not a.no_attributes,
        sources=a.sources,
        interactive=a.interactive,
        vantor=a.vantor,
        floor_height=a.floor_height,
        cache_dir=a.cache_dir,
    )
    print(f"wrote {len(gdf)} buildings, {len(gdf.columns) - 1} columns to {a.output}")


if __name__ == "__main__":
    main()
