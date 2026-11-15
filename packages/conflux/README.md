# CONFLUX

CONFLUX is LAGUNE's lightweight Python foundation for reproducible spatial research. It provides validated data-root configuration, a CLI diagnostic, and a first-stage local DEM asset-management workflow. It does not include terrain-analysis algorithms, a database service, or an AI agent runtime.

The package reads `LAGUNE_DATA_DIR` as the root for local datasets and generated outputs. It does not create that directory or copy data into the repository.

From the repository root, install the workspace and shared development tools with:

```powershell
uv sync --all-packages --group dev
uv run conflux data-root
```

The CLI reports a clear error if `LAGUNE_DATA_DIR` is not set. Package-specific runtime dependencies are declared here; shared test and lint tools are declared in the root `pyproject.toml`.

The DEM workflow validates GeoTIFF metadata, copies manually imported source files unchanged under the external data root, writes JSON asset manifests, and maintains a local JSON manifest index. Read the Chinese [DEM architecture and operations guide](../../../docs/architecture/conflux-dem.md) before importing data. Automatic Copernicus download is intentionally unavailable until its official access details have been verified and documented.
