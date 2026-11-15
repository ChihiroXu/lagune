"""Machine-readable asset and workflow manifests."""

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from conflux.dem.models import SpatialAsset, ValidationReport

ASSET_MANIFEST_SCHEMA_VERSION = "1.0"
RUN_MANIFEST_SCHEMA_VERSION = "1.0"


class AssetManifest(BaseModel):
    """Provenance and measured metadata for one local spatial asset."""

    model_config = ConfigDict(frozen=True)

    schema_version: str = ASSET_MANIFEST_SCHEMA_VERSION
    asset: SpatialAsset
    validation: ValidationReport
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RunManifest(BaseModel):
    """Execution record for a workflow without research narrative."""

    model_config = ConfigDict(frozen=True)

    schema_version: str = RUN_MANIFEST_SCHEMA_VERSION
    run_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    workflow: str = Field(min_length=1)
    input_assets: list[str] = Field(default_factory=list)
    parameters: dict[str, Any] = Field(default_factory=dict)
    software_versions: dict[str, str] = Field(default_factory=dict)
    started_at: datetime
    completed_at: datetime | None = None
    output_assets: list[str] = Field(default_factory=list)
    status: str = Field(pattern=r"^(running|completed|failed)$")
    quality_report: dict[str, Any] = Field(default_factory=dict)
