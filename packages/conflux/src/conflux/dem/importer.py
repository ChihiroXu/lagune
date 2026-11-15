"""Idempotent manual GeoTIFF import into the external data root."""

import re
from dataclasses import dataclass, field
from pathlib import Path
from shutil import copy2

from conflux.dem.manifest import AssetManifest
from conflux.dem.models import AssetStage, SpatialAsset
from conflux.dem.registry import AssetRegistry
from conflux.dem.validation import SUPPORTED_SUFFIXES, file_checksum, validate_dem_file


@dataclass(frozen=True)
class ImportSummary:
    imported: list[str] = field(default_factory=list)
    duplicates: list[Path] = field(default_factory=list)
    rejected: list[Path] = field(default_factory=list)
    skipped: list[Path] = field(default_factory=list)


def _sources(source: Path) -> list[Path]:
    if source.is_file():
        return [source]
    if source.is_dir():
        return sorted(
            path for path in source.rglob("*") if path.suffix.lower() in SUPPORTED_SUFFIXES
        )
    return [source]


def _storage_component(value: str, field_name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
        raise ValueError(f"{field_name} must be a single safe storage path component.")
    return value


def import_dem(
    source: Path,
    data_root: Path,
    *,
    product: str | None = None,
    product_version: str | None = None,
    source_name: str = "manual-import",
    tile_id: str | None = None,
    license_name: str | None = None,
    units: str | None = None,
    vertical_datum: str | None = None,
    dry_run: bool = False,
    acquisition_method: str = "manual-import",
) -> ImportSummary:
    """Copy valid source GeoTIFFs once and register immutable raw assets."""
    source_name = _storage_component(source_name, "source_name")
    product_part = _storage_component(product or "unclassified", "product")
    version_part = _storage_component(product_version or "unknown-version", "product_version")
    registry = AssetRegistry(data_root)
    summary = ImportSummary()
    for candidate in _sources(source):
        if candidate.is_symlink():
            summary.rejected.append(candidate)
            continue
        report = validate_dem_file(candidate)
        if not report.is_valid or report.inspection is None:
            summary.rejected.append(candidate)
            continue
        checksum = report.inspection.checksum
        if any(manifest.asset.checksum == checksum for manifest in registry.inventory()):
            summary.duplicates.append(candidate)
            continue
        asset_id = f"dem-{checksum[:16]}"
        destination = (
            data_root / "raw" / "dem" / source_name / product_part / version_part / candidate.name
        )
        relative_destination = destination.relative_to(data_root)
        asset = SpatialAsset(
            asset_id=asset_id,
            asset_type="dem",
            stage=AssetStage.RAW,
            source=source_name,
            product=product,
            product_version=product_version,
            tile_id=tile_id or candidate.stem,
            file_path=relative_destination,
            file_format="GeoTIFF",
            crs=report.inspection.crs,
            spatial_extent=report.inspection.spatial_extent,
            resolution=report.inspection.resolution,
            nodata=report.inspection.nodata,
            data_type=report.inspection.data_type,
            units=units,
            vertical_datum=vertical_datum,
            checksum=checksum,
            license=license_name,
            acquisition_method=acquisition_method,
        )
        if dry_run:
            summary.imported.append(asset_id)
            continue
        if destination.exists():
            summary.rejected.append(candidate)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        copy2(candidate, destination)
        try:
            if file_checksum(destination) != checksum:
                raise OSError(f"Checksum mismatch after copying {candidate} to {destination}")
            registry.register(AssetManifest(asset=asset, validation=report))
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        summary.imported.append(asset_id)
    return summary
