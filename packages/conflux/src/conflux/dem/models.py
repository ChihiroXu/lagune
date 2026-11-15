"""Typed contracts shared by DEM storage, validation, and manifests."""

from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AssetStage(StrEnum):
    RAW = "raw"
    INTERIM = "interim"
    PROCESSED = "processed"


class SpatialExtent(BaseModel):
    """Geographic bounding box in the asset CRS."""

    model_config = ConfigDict(frozen=True)

    west: float
    south: float
    east: float
    north: float

    @model_validator(mode="after")
    def validate_order(self) -> "SpatialExtent":
        if self.west >= self.east or self.south >= self.north:
            raise ValueError("Spatial extent must have west < east and south < north.")
        return self

    def intersects(self, other: "SpatialExtent") -> bool:
        return not (
            self.east <= other.west
            or self.west >= other.east
            or self.north <= other.south
            or self.south >= other.north
        )


class RasterResolution(BaseModel):
    """Pixel size in the units of the asset CRS."""

    model_config = ConfigDict(frozen=True)

    x: float = Field(gt=0)
    y: float = Field(gt=0)


class DEMProduct(BaseModel):
    """Authoritative product fields, with unknown values represented as null."""

    model_config = ConfigDict(frozen=True)

    product_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    name: str
    source: str
    product_version: str | None = None
    nominal_resolution_m: float | None = Field(default=None, gt=0)
    surface_type: str | None = None
    vertical_datum: str | None = None
    units: str | None = None
    license: str | None = None
    official_reference: str | None = None
    notes: str | None = None


class DEMTile(BaseModel):
    """A globally known tile definition, independent of local availability."""

    model_config = ConfigDict(frozen=True)

    tile_id: str = Field(min_length=1)
    product_id: str
    product_version: str | None = None
    spatial_extent: SpatialExtent
    availability: str = "unknown"


class SpatialAsset(BaseModel):
    """Reusable local spatial asset contract."""

    model_config = ConfigDict(frozen=True)

    asset_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    asset_type: str = Field(min_length=1)
    stage: AssetStage
    source: str = Field(min_length=1)
    product: str | None = None
    product_version: str | None = None
    tile_id: str | None = None
    file_path: Path
    file_format: str | None = None
    crs: str | None = None
    spatial_extent: SpatialExtent | None = None
    resolution: RasterResolution | None = None
    nodata: float | None = None
    data_type: str | None = None
    units: str | None = None
    vertical_datum: str | None = None
    checksum: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    license: str | None = None
    acquisition_method: str = Field(min_length=1)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ValidationIssue(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str
    message: str


class RasterInspection(BaseModel):
    """Metadata measured from a readable raster, not inferred from its name."""

    model_config = ConfigDict(frozen=True)

    file_path: Path
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    band_count: int = Field(gt=0)
    crs: str | None = None
    spatial_extent: SpatialExtent
    resolution: RasterResolution
    data_type: str
    nodata: float | None = None
    units: str | None = None
    vertical_datum: str | None = None
    minimum: float | None = None
    maximum: float | None = None
    mean: float | None = None
    checksum: str


class ValidationReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    file_path: Path
    inspection: RasterInspection | None = None
    errors: list[ValidationIssue] = Field(default_factory=list)
    warnings: list[ValidationIssue] = Field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors
