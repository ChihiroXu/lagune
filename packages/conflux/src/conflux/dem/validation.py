"""Non-destructive GeoTIFF inspection and validation."""

from hashlib import sha256
from pathlib import Path

import numpy as np
import rasterio
from rasterio.errors import RasterioError

from conflux.dem.models import (
    RasterInspection,
    RasterResolution,
    SpatialExtent,
    ValidationIssue,
    ValidationReport,
)
from conflux.dem.raster import raster_environment

SUPPORTED_SUFFIXES = {".tif", ".tiff"}


def file_checksum(file_path: Path) -> str:
    """Return a SHA-256 checksum without modifying the source file."""
    digest = sha256()
    with file_path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_raster(file_path: Path) -> RasterInspection:
    """Inspect raster metadata and first-band statistics."""
    with raster_environment():
        with rasterio.open(file_path) as dataset:
            bounds = dataset.bounds
            values = dataset.read(1, masked=True)
            compressed = values.compressed()
            return RasterInspection(
                file_path=file_path,
                width=dataset.width,
                height=dataset.height,
                band_count=dataset.count,
                crs=str(dataset.crs) if dataset.crs else None,
                spatial_extent=SpatialExtent(
                    west=bounds.left, south=bounds.bottom, east=bounds.right, north=bounds.top
                ),
                resolution=RasterResolution(x=abs(dataset.res[0]), y=abs(dataset.res[1])),
                data_type=dataset.dtypes[0],
                nodata=dataset.nodata,
                units=dataset.tags().get("UNITTYPE") or dataset.tags().get("units"),
                vertical_datum=dataset.tags().get("VERTICAL_DATUM"),
                minimum=float(compressed.min()) if compressed.size else None,
                maximum=float(compressed.max()) if compressed.size else None,
                mean=float(compressed.mean()) if compressed.size else None,
                checksum=file_checksum(file_path),
            )


def validate_dem_file(file_path: Path) -> ValidationReport:
    """Validate a GeoTIFF for registration without repairing or copying it."""
    if not file_path.is_file():
        return ValidationReport(
            file_path=file_path,
            errors=[ValidationIssue(code="missing-file", message="File does not exist.")],
        )
    if file_path.suffix.lower() not in SUPPORTED_SUFFIXES:
        return ValidationReport(
            file_path=file_path,
            errors=[
                ValidationIssue(
                    code="unsupported-format", message="Only GeoTIFF (.tif, .tiff) is supported."
                )
            ],
        )
    try:
        inspection = inspect_raster(file_path)
    except (OSError, RasterioError, ValueError) as error:
        return ValidationReport(
            file_path=file_path,
            errors=[ValidationIssue(code="unreadable-raster", message=str(error))],
        )

    warnings: list[ValidationIssue] = []
    if inspection.band_count != 1:
        warnings.append(
            ValidationIssue(
                code="multiple-bands",
                message="DEM registration accepts this raster, but expected one elevation band.",
            )
        )
    if inspection.crs is None:
        warnings.append(
            ValidationIssue(
                code="missing-crs", message="Raster has no CRS and requires review before analysis."
            )
        )
    if inspection.minimum is None:
        warnings.append(
            ValidationIssue(
                code="all-nodata", message="Raster contains no valid first-band values."
            )
        )
    elif not np.isfinite([inspection.minimum, inspection.maximum, inspection.mean]).all():
        warnings.append(
            ValidationIssue(
                code="non-finite-values",
                message="Raster contains NaN or infinite first-band values requiring review.",
            )
        )
    if inspection.units is None:
        warnings.append(
            ValidationIssue(code="missing-units", message="Raster has no declared elevation units.")
        )
    if inspection.vertical_datum is None:
        warnings.append(
            ValidationIssue(
                code="missing-vertical-datum", message="Raster has no declared vertical datum."
            )
        )
    return ValidationReport(file_path=file_path, inspection=inspection, warnings=warnings)
