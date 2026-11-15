"""JSON-backed local registry for DEM asset manifests."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from conflux.dem.manifest import AssetManifest
from conflux.dem.models import SpatialExtent


class DuplicateAssetError(ValueError):
    """Raised when an asset ID or checksum has already been registered."""


class RegistryConsistencyError(RuntimeError):
    """Raised when registry or manifest state cannot be read consistently."""


class AssetRegistry:
    """Maintains a small manifest index without a database service."""

    def __init__(self, data_root: Path) -> None:
        self.data_root = data_root
        self.assets_dir = data_root / "manifests" / "assets" / "dem"
        self.index_path = data_root / "manifests" / "assets" / "registry.json"

    def _index(self) -> dict[str, str]:
        if not self.index_path.exists():
            return {}
        try:
            index = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise RegistryConsistencyError(
                f"Cannot read registry index: {self.index_path}"
            ) from error
        if not isinstance(index, dict) or not all(
            isinstance(asset_id, str) and isinstance(path, str) for asset_id, path in index.items()
        ):
            raise RegistryConsistencyError("Registry index must map asset IDs to manifest paths.")
        return index

    def _atomic_write(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as temporary:
            temporary.write(content)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)

    def _write_index(self, index: dict[str, str]) -> None:
        self._atomic_write(self.index_path, json.dumps(index, indent=2, sort_keys=True) + "\n")

    def register(self, manifest: AssetManifest) -> None:
        index = self._index()
        asset = manifest.asset
        if asset.asset_id in index:
            raise DuplicateAssetError(f"Asset ID already registered: {asset.asset_id}")
        if asset.checksum and any(
            registered.asset.checksum == asset.checksum for registered in self.inventory()
        ):
            raise DuplicateAssetError(f"Asset checksum already registered: {asset.checksum}")
        manifest_path = self.assets_dir / f"{asset.asset_id}.json"
        self._atomic_write(manifest_path, manifest.model_dump_json(indent=2) + "\n")
        index[asset.asset_id] = str(manifest_path.relative_to(self.data_root))
        try:
            self._write_index(index)
        except OSError:
            manifest_path.unlink(missing_ok=True)
            raise

    def get(self, asset_id: str) -> AssetManifest:
        try:
            relative_path = self._index()[asset_id]
        except KeyError as error:
            raise KeyError(f"Unknown asset ID: {asset_id}") from error
        manifest_path = self.data_root / relative_path
        try:
            return AssetManifest.model_validate_json(manifest_path.read_text("utf-8"))
        except (OSError, ValueError) as error:
            raise RegistryConsistencyError(
                f"Cannot read manifest for registered asset {asset_id}: {manifest_path}"
            ) from error

    def consistency_issues(self) -> list[str]:
        """Report missing, malformed, and unindexed manifests without deleting user data."""
        index = self._index()
        issues: list[str] = []
        indexed_paths = {self.data_root / path for path in index.values()}
        for asset_id in index:
            try:
                self.get(asset_id)
            except RegistryConsistencyError as error:
                issues.append(str(error))
        if self.assets_dir.exists():
            for manifest_path in self.assets_dir.glob("*.json"):
                if manifest_path not in indexed_paths:
                    issues.append(f"Unindexed manifest: {manifest_path}")
        return issues

    def inventory(
        self,
        *,
        product: str | None = None,
        tile_id: str | None = None,
        asset_type: str | None = None,
        spatial_extent: SpatialExtent | None = None,
    ) -> list[AssetManifest]:
        manifests = [self.get(asset_id) for asset_id in self._index()]
        return [
            manifest
            for manifest in manifests
            if (product is None or manifest.asset.product == product)
            and (tile_id is None or manifest.asset.tile_id == tile_id)
            and (asset_type is None or manifest.asset.asset_type == asset_type)
            and (
                spatial_extent is None
                or (
                    manifest.asset.spatial_extent is not None
                    and manifest.asset.spatial_extent.intersects(spatial_extent)
                )
            )
        ]
