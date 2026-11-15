"""Typer commands for local DEM asset management."""

import json
from pathlib import Path

import typer

from conflux.dem.catalog import known_products
from conflux.dem.importer import import_dem
from conflux.dem.models import SpatialExtent
from conflux.dem.registry import AssetRegistry
from conflux.dem.validation import validate_dem_file
from conflux.settings import ConfluxSettings

app = typer.Typer(no_args_is_help=True, help="Manage local DEM assets and manifests.")


def _data_root() -> Path:
    try:
        return ConfluxSettings.from_environment().data_dir
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=2) from error


@app.command("catalog")
def catalog() -> None:
    """Print known DEM product records; null fields are intentionally unverified."""
    typer.echo(json.dumps([item.model_dump(mode="json") for item in known_products()], indent=2))


@app.command("import")
def import_command(
    source: Path = typer.Argument(..., exists=True, readable=True),
    product: str | None = typer.Option(None),
    product_version: str | None = typer.Option(None),
    source_name: str = typer.Option("manual-import"),
    dry_run: bool = typer.Option(False),
) -> None:
    """Validate, copy, and register one file or all GeoTIFFs beneath a directory."""
    try:
        summary = import_dem(
            source,
            _data_root(),
            product=product,
            product_version=product_version,
            source_name=source_name,
            dry_run=dry_run,
        )
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=2) from error
    typer.echo(
        json.dumps(
            {
                "imported": summary.imported,
                "duplicates": [str(path) for path in summary.duplicates],
                "rejected": [str(path) for path in summary.rejected],
                "skipped": [str(path) for path in summary.skipped],
                "dry_run": dry_run,
            },
            indent=2,
        )
    )
    if summary.rejected:
        raise typer.Exit(code=1)


@app.command("inventory")
def inventory(
    product: str | None = typer.Option(None),
    tile_id: str | None = typer.Option(None),
) -> None:
    """List locally registered DEM assets."""
    manifests = AssetRegistry(_data_root()).inventory(product=product, tile_id=tile_id)
    typer.echo(json.dumps([item.model_dump(mode="json") for item in manifests], indent=2))


@app.command("validate")
def validate(source: Path = typer.Argument(..., exists=True, readable=True)) -> None:
    """Inspect a supplied GeoTIFF without copying or registering it."""
    report = validate_dem_file(source)
    typer.echo(report.model_dump_json(indent=2))
    if not report.is_valid:
        raise typer.Exit(code=1)


@app.command("search")
def search(
    west: float = typer.Option(...),
    south: float = typer.Option(...),
    east: float = typer.Option(...),
    north: float = typer.Option(...),
    product: str | None = typer.Option(None),
) -> None:
    """Find locally available DEM tiles intersecting an AOI."""
    try:
        aoi = SpatialExtent(west=west, south=south, east=east, north=north)
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=2) from error
    manifests = AssetRegistry(_data_root()).inventory(product=product, spatial_extent=aoi)
    typer.echo(json.dumps([item.model_dump(mode="json") for item in manifests], indent=2))
