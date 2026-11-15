"""DEM product and tile catalog contracts."""

from conflux.dem.models import DEMProduct, DEMTile, SpatialExtent

COPERNICUS_GLO_30 = DEMProduct(
    product_id="copernicus-dem-glo-30",
    name="Copernicus DEM GLO-30",
    source="Copernicus DEM",
    nominal_resolution_m=30,
    surface_type="DSM",
    notes=(
        "Product version, vertical datum, units, license, availability, and access method "
        "must be verified from an authoritative source before acquisition."
    ),
)


class DEMTileCatalog:
    """In-memory tile catalog; it never equates known tiles with local assets."""

    def __init__(self, tiles: list[DEMTile] | None = None) -> None:
        self._tiles = tiles or []

    def search(self, aoi: SpatialExtent, product_id: str | None = None) -> list[DEMTile]:
        return [
            tile
            for tile in self._tiles
            if (product_id is None or tile.product_id == product_id)
            and tile.spatial_extent.intersects(aoi)
        ]

    @property
    def tiles(self) -> list[DEMTile]:
        return list(self._tiles)


def known_products() -> list[DEMProduct]:
    """Return product records without asserting unverified service metadata."""
    return [COPERNICUS_GLO_30]
