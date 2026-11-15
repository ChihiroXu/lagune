import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest
import rasterio
from conflux.cli import app
from conflux.dem.catalog import DEMTileCatalog
from conflux.dem.importer import import_dem
from conflux.dem.manifest import AssetManifest, RunManifest
from conflux.dem.models import (
    AssetStage,
    DEMTile,
    SpatialAsset,
    SpatialExtent,
)
from conflux.dem.providers import AcquisitionUnavailableError, CopernicusDEMProvider
from conflux.dem.raster import raster_environment
from conflux.dem.registry import AssetRegistry, RegistryConsistencyError
from conflux.dem.validation import validate_dem_file
from rasterio.transform import from_origin
from typer.testing import CliRunner

runner = CliRunner()


def write_raster(path: Path, value: float = 10) -> Path:
    data = np.full((2, 3), value, dtype="float32")
    with raster_environment():
        with rasterio.open(
            path,
            "w",
            driver="GTiff",
            width=3,
            height=2,
            count=1,
            dtype="float32",
            crs="EPSG:4326",
            transform=from_origin(100, 20, 0.1, 0.1),
            nodata=-9999,
        ) as dataset:
            dataset.write(data, 1)
    return path


def test_spatial_asset_model_rejects_bad_extent(tmp_path: Path) -> None:
    try:
        SpatialExtent(west=1, south=0, east=1, north=2)
    except ValueError as error:
        assert "west < east" in str(error)
    else:
        raise AssertionError("Invalid spatial extent was accepted")

    asset = SpatialAsset(
        asset_id="dem-example",
        asset_type="dem",
        stage=AssetStage.RAW,
        source="test",
        file_path=tmp_path / "dem.tif",
        acquisition_method="manual-import",
    )
    assert asset.stage is AssetStage.RAW


def test_manifest_round_trip(tmp_path: Path) -> None:
    source = write_raster(tmp_path / "source.tif")
    report = validate_dem_file(source)
    assert report.inspection is not None
    asset = SpatialAsset(
        asset_id="dem-manifest",
        asset_type="dem",
        stage=AssetStage.RAW,
        source="test",
        file_path=Path("raw/dem/test/source.tif"),
        checksum=report.inspection.checksum,
        acquisition_method="manual-import",
    )
    manifest = AssetManifest(asset=asset, validation=report)
    assert AssetManifest.model_validate_json(manifest.model_dump_json()) == manifest
    run = RunManifest(
        run_id="dem-import-run",
        workflow="dem.import",
        input_assets=[asset.asset_id],
        started_at=datetime.now(UTC),
        status="completed",
        output_assets=[asset.asset_id],
    )
    assert RunManifest.model_validate_json(run.model_dump_json()) == run


def test_raster_validation_and_invalid_file(tmp_path: Path) -> None:
    source = write_raster(tmp_path / "source.tif")
    report = validate_dem_file(source)
    assert report.is_valid
    assert report.inspection is not None
    assert report.inspection.width == 3
    assert report.inspection.height == 2
    assert report.inspection.crs == "EPSG:4326"
    assert report.inspection.minimum == 10

    invalid = tmp_path / "invalid.tif"
    invalid.write_text("not a raster", encoding="utf-8")
    assert not validate_dem_file(invalid).is_valid


def test_manual_import_registry_duplicate_and_dry_run(tmp_path: Path) -> None:
    source = write_raster(tmp_path / "source.tif")
    data_root = tmp_path / "data"

    dry_run = import_dem(source, data_root, product="copernicus-dem-glo-30", dry_run=True)
    assert len(dry_run.imported) == 1
    assert not (data_root / "manifests").exists()

    imported = import_dem(source, data_root, product="copernicus-dem-glo-30")
    assert len(imported.imported) == 1
    registry = AssetRegistry(data_root)
    inventory = registry.inventory(product="copernicus-dem-glo-30")
    assert len(inventory) == 1
    assert (data_root / inventory[0].asset.file_path).is_file()
    manifest_path = (
        data_root / "manifests" / "assets" / "dem" / f"{inventory[0].asset.asset_id}.json"
    )
    assert manifest_path.is_file()

    duplicate = import_dem(source, data_root, product="copernicus-dem-glo-30")
    assert duplicate.duplicates == [source]
    assert len(registry.inventory()) == 1


def test_registry_reports_malformed_and_orphan_manifests(tmp_path: Path) -> None:
    registry = AssetRegistry(tmp_path / "data")
    registry.index_path.parent.mkdir(parents=True)
    registry.index_path.write_text("{", encoding="utf-8")
    with pytest.raises(RegistryConsistencyError):
        registry.inventory()

    registry.index_path.write_text("{}", encoding="utf-8")
    registry.assets_dir.mkdir(parents=True)
    orphan = registry.assets_dir / "orphan.json"
    orphan.write_text("{}", encoding="utf-8")
    assert registry.consistency_issues() == [f"Unindexed manifest: {orphan}"]


def test_import_removes_copy_when_registry_write_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = write_raster(tmp_path / "source.tif")
    data_root = tmp_path / "data"

    def fail_write_index(self: AssetRegistry, index: dict[str, str]) -> None:
        raise OSError("simulated index write failure")

    monkeypatch.setattr(AssetRegistry, "_write_index", fail_write_index)
    with pytest.raises(OSError, match="simulated"):
        import_dem(source, data_root)
    assert not list((data_root / "raw").rglob("*.tif")) if (data_root / "raw").exists() else True
    assert not list((data_root / "manifests" / "assets" / "dem").glob("*.json"))


def test_batch_import_and_registry_search(tmp_path: Path) -> None:
    source_dir = tmp_path / "batch"
    source_dir.mkdir()
    write_raster(source_dir / "first.tif", 1)
    write_raster(source_dir / "second.tif", 2)
    data_root = tmp_path / "data"

    summary = import_dem(source_dir, data_root, product="test-product")
    assert len(summary.imported) == 2
    registry = AssetRegistry(data_root)
    matches = registry.inventory(
        spatial_extent=SpatialExtent(west=99, south=19, east=101, north=21)
    )
    assert len(matches) == 2


def test_import_rejects_unsafe_storage_component(tmp_path: Path) -> None:
    source = write_raster(tmp_path / "source.tif")
    try:
        import_dem(source, tmp_path / "data", source_name="../outside")
    except ValueError as error:
        assert "safe storage path component" in str(error)
    else:
        raise AssertionError("Unsafe path component was accepted")


def test_tile_catalog_matches_aoi() -> None:
    catalog = DEMTileCatalog(
        [
            DEMTile(
                tile_id="tile-a",
                product_id="test-product",
                spatial_extent=SpatialExtent(west=0, south=0, east=1, north=1),
            ),
            DEMTile(
                tile_id="tile-b",
                product_id="test-product",
                spatial_extent=SpatialExtent(west=2, south=2, east=3, north=3),
            ),
        ]
    )
    aoi = SpatialExtent(west=0.5, south=0.5, east=2.1, north=2.1)
    assert [tile.tile_id for tile in catalog.search(aoi)] == [
        "tile-a",
        "tile-b",
    ]


def test_copernicus_provider_is_explicitly_unavailable() -> None:
    provider = CopernicusDEMProvider()
    try:
        provider.search_tiles(
            SpatialExtent(west=0, south=0, east=1, north=1), "copernicus-dem-glo-30", None
        )
    except AcquisitionUnavailableError as error:
        assert "not implemented" in str(error)
    else:
        raise AssertionError("Provider unexpectedly attempted automatic acquisition")


def test_dem_cli_commands(tmp_path: Path) -> None:
    source = write_raster(tmp_path / "source.tif")
    data_root = tmp_path / "data"
    environment = {"LAGUNE_DATA_DIR": str(data_root)}

    assert runner.invoke(app, ["dem", "catalog"]).exit_code == 0
    validate_result = runner.invoke(app, ["dem", "validate", str(source)])
    assert validate_result.exit_code == 0
    assert json.loads(validate_result.output)["inspection"]["width"] == 3

    imported = runner.invoke(
        app,
        ["dem", "import", str(source), "--product", "copernicus-dem-glo-30"],
        env=environment,
    )
    assert imported.exit_code == 0
    assert len(json.loads(imported.output)["imported"]) == 1
    assert runner.invoke(app, ["dem", "inventory"], env=environment).exit_code == 0
    search = runner.invoke(
        app,
        ["dem", "search", "--west", "99", "--south", "19", "--east", "101", "--north", "21"],
        env=environment,
    )
    assert search.exit_code == 0
    assert len(json.loads(search.output)) == 1
