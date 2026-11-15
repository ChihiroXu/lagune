"""Rasterio environment helpers with an isolated bundled PROJ data path."""

import os
from contextlib import AbstractContextManager
from pathlib import Path

import rasterio


class _RasterEnvironment(AbstractContextManager[None]):
    def __init__(self) -> None:
        self._proj_data = str(Path(rasterio.__file__).parent / "proj_data")
        self._previous_proj_lib: str | None = None

    def __enter__(self) -> None:
        # A machine-wide PostGIS/GDAL PROJ_LIB can be incompatible with Rasterio's wheel.
        self._previous_proj_lib = os.environ.get("PROJ_LIB")
        os.environ["PROJ_LIB"] = self._proj_data
        try:
            self._environment = rasterio.Env(PROJ_DATA=self._proj_data)
            self._environment.__enter__()
        except Exception:
            if self._previous_proj_lib is None:
                os.environ.pop("PROJ_LIB", None)
            else:
                os.environ["PROJ_LIB"] = self._previous_proj_lib
            raise
        return None

    def __exit__(self, *args: object) -> None:
        self._environment.__exit__(*args)
        if self._previous_proj_lib is None:
            os.environ.pop("PROJ_LIB", None)
        else:
            os.environ["PROJ_LIB"] = self._previous_proj_lib


def raster_environment() -> AbstractContextManager[None]:
    """Prefer Rasterio's bundled PROJ database over incompatible machine-wide settings."""
    return _RasterEnvironment()
