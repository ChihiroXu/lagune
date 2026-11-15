"""Acquisition-provider abstractions; no unverified network access is implemented."""

from abc import ABC, abstractmethod
from pathlib import Path

from conflux.dem.models import DEMTile, SpatialExtent


class AcquisitionUnavailableError(RuntimeError):
    """Raised when a provider requires unverified external access details."""


class DEMProvider(ABC):
    """Provider boundary isolated from the registry and raster processing."""

    @abstractmethod
    def search_tiles(
        self, aoi: SpatialExtent, product: str, version: str | None
    ) -> list[DEMTile]: ...

    @abstractmethod
    def resolve_download(self, tile: DEMTile, product: str, version: str | None) -> str: ...

    @abstractmethod
    def download(self, tile: DEMTile, destination: Path) -> Path: ...

    @abstractmethod
    def validate_source(self, file_path: Path) -> bool: ...


class CopernicusDEMProvider(DEMProvider):
    """Safe placeholder until official access details are verified and documented."""

    _message = (
        "Copernicus automatic acquisition is not implemented. Verify the official distribution "
        "service, authentication, product version, license, and download resolution before use."
    )

    def search_tiles(self, aoi: SpatialExtent, product: str, version: str | None) -> list[DEMTile]:
        raise AcquisitionUnavailableError(self._message)

    def resolve_download(self, tile: DEMTile, product: str, version: str | None) -> str:
        raise AcquisitionUnavailableError(self._message)

    def download(self, tile: DEMTile, destination: Path) -> Path:
        raise AcquisitionUnavailableError(self._message)

    def validate_source(self, file_path: Path) -> bool:
        raise AcquisitionUnavailableError(self._message)
