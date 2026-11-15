# LAGUNE Project Audit and Roadmap

**Audit date:** 2026-11-13  
**Scope:** Read-only technical discovery of the tracked repository at `main` (`d2ae8e1`), with this report as the sole new file.  
**Evidence standard:** Implemented capabilities below are verified from source, configuration, tests, and documentation. Recommendations and risks are explicitly marked as such.

## 1. Executive summary

LAGUNE is a deliberately small, well-bounded modular monorepo. Its accepted architecture separates reproducible spatial computation (CONFLUX), research metadata (INSIGHTS), visual standards (DESIGN), and a static public portfolio (WEBSITE) [system context, lines 7-25; ADR 0001, lines 7-20]. The foundation is coherent, and the repository is clean and reproducibly configured for a lightweight Python package and static Astro site.

However, the repository is still at foundation stage, as stated by the root README [README.md, lines 27-32]. CONFLUX currently has one operational diagnostic: it reads and prints `LAGUNE_DATA_DIR`. It has no spatial-data readers, CRS operations, vector or raster processing, source catalog, output writer, or analysis pipeline. INSIGHTS and WEBSITE likewise provide a schema/example and a single static landing page rather than production research workflows. The next development stage should establish CONFLUX's common spatial-data contract and validated input/output lifecycle before introducing domain-specific DEM, vegetation, climate, or hydrology analysis.

## 2. Current repository structure and responsibilities

| Area | Tracked contents | Actual status | Responsibility and dependencies |
| --- | --- | --- | --- |
| Repository root | `README.md`, `pyproject.toml`, `uv.lock`, `.gitignore`, `.editorconfig` | Implemented foundation | Defines the uv workspace, shared test/lint tools, data safety ignores, and project orientation. |
| `docs/architecture/` | System context, data lifecycle, two accepted ADRs | Implemented documentation | Defines module boundaries and the external-data policy. It is the authoritative cross-module architectural layer. |
| `docs/contributing/` | Windows setup | Implemented documentation | Documents Python/uv and Node/npm workflows and Windows compatibility. |
| `packages/conflux/` | Python package, package config, CLI test | Small implemented foundation | Depends only on Pydantic and Typer. It is the only executable analysis-related module. |
| `insights/` | YAML schema, one synthetic record, README | Implemented metadata scaffold | Specifies a research-record shape but has no validator, registry, or consuming application. |
| `design/` | SVG assets, brand specification, tokens, component CSS, map/chart standards | Implemented reusable design foundation | Framework-neutral assets/styles, consumed directly by WEBSITE. |
| `website/` | Astro configuration, package lock, one page | Implemented static landing-page scaffold | Depends on Astro and imports DESIGN CSS/SVG via relative paths. |
| `.github/` | Cross-platform CI, Copilot skills/agents/instructions | Implemented contribution automation | CI checks Python lint/format/test/build and the static site build. |

No duplicate implementation directories or tracked generated artifacts were found. `packages/conflux/` is intentionally nested as the uv workspace member; this is not redundant. The root `README.md` and the module READMEs correctly distinguish the planned modules from their current scaffolds.

## 3. Implemented functionality

### 3.1 CONFLUX

**Verified operational capability**

- `conflux data-root` is a Typer command registered through the package console script `conflux = "conflux.cli:app"` [packages/conflux/pyproject.toml, lines 14-17; `src/conflux/cli.py`, lines 8-24].
- `ConfluxSettings` is a frozen Pydantic model containing `data_dir: Path` [packages/conflux/src/conflux/settings.py, lines 9-16].
- `ConfluxSettings.from_environment()` reads `LAGUNE_DATA_DIR`, expands a home-relative path, and raises a clear error if it is absent [settings.py, lines 18-27]. The CLI renders that error to stderr and exits with code 2 [cli.py, lines 17-24].
- Two focused Typer CLI tests cover configured and unset environment behavior [packages/conflux/tests/test_cli.py, lines 8-20].

**Not implemented**

- No data discovery/catalog, source registration, or asset metadata.
- No reading or writing of spatial formats.
- No CRS validation, reprojection, geometry operations, raster operations, NoData policy, spatial extent/resolution checks, or quality checks.
- No generated-output structure or provenance linkage beyond documentation.
- No DEM, NDVI, climate, hydrology, soil, demographic, POI, or multi-source fusion capability.

The package README accurately describes this as a “validated configuration and a small CLI diagnostic,” not a GIS engine [packages/conflux/README.md, lines 1-10].

### 3.2 INSIGHTS

**Verified capability**

- A Draft 2020-12 JSON Schema defines a YAML research record, prohibits undeclared fields, and requires ID, title, category, status, methods, sources, outputs, and provenance [insights/schema/research-record.schema.yaml, lines 1-107].
- The synthetic example satisfies the intended shape and avoids committing geographic observations [insights/research/example.yml, lines 1-22].
- Output URIs are documented as stable external references or paths relative to `LAGUNE_DATA_DIR` [schema, lines 63-81].

**Not implemented**

- No schema-validation command or CI test.
- No controlled category vocabulary despite the schema documenting that one should be defined [schema, lines 21-24].
- No record index, cross-record references, source registry, published research record, or website adapter.

### 3.3 DESIGN

DESIGN is the most complete non-code module:

- The visual-system document names the fixed logo and editable tidal motif, defines semantic colors, typography, layout, responsive rules, accessibility, and reusable components [design/brand/LAGUNE_VISUAL_SYSTEM.md, lines 1-113].
- `design/styles/tokens.css` centralizes color, typography, spacing, layout, state, and motion tokens [design/styles/tokens.css, lines 1-56].
- `design/styles/components.css` provides framework-neutral navigation, buttons, grids, cards, maps, responsive breakpoints, visible focus, and reduced-motion behavior [design/styles/components.css, lines 1-251].
- Cartographic and visualization standards require documented extent/time/units, projections appropriate to the task, uncertainty/missingness disclosure, attribution, accessible encodings, and data-appropriate palettes [design/cartography/standards.md, lines 1-12; design/visualization/standards.md, lines 1-10].

This is reusable by WEBSITE today through direct CSS/SVG imports. It is a standard system, not a component package or a map-rendering implementation.

### 3.4 WEBSITE

- Astro is configured to emit static output [website/astro.config.mjs, lines 1-5].
- The one page imports the shared DESIGN component stylesheet and logo, then renders platform-area cards from a local constant [website/src/pages/index.astro, lines 1-55].
- It contains no backend, database, authentication, analysis runtime, or data dependency, consistent with the architecture and website README [website/README.md, lines 1-13].

It is a branded landing page, not yet a portfolio/catalog of selected research.

## 4. Technology and engineering baseline

| Concern | Verified current state |
| --- | --- |
| Languages | Python 3.11+ for CONFLUX; JavaScript/TypeScript-module-compatible Astro site; CSS and YAML metadata. |
| Python packaging | uv workspace with `packages/conflux` as its sole member [pyproject.toml, lines 1-3]; Hatchling builds CONFLUX wheels [packages/conflux/pyproject.toml, lines 1-5]. |
| Runtime dependencies | Pydantic 2 and Typer only [packages/conflux/pyproject.toml, lines 8-13]. No GIS library is installed. |
| Dev tooling | pytest and Ruff with E/F/I/UP lint rules and 100-character line width [pyproject.toml, lines 4-19]. |
| Website tooling | Node.js 22+, npm, Astro 7; `dev`, `build`, and `preview` scripts [website/package.json, lines 1-15]. |
| CI | GitHub Actions runs lint, format check, pytest, and CONFLUX build on Windows/Ubuntu with Python 3.11/3.13; it runs `npm ci` and static Astro build on Ubuntu [`.github/workflows/ci.yml`, lines 1-46]. |
| Data handling | Raw/interim/processed/output data must live under an externally configured `LAGUNE_DATA_DIR`; Git may contain only approved small synthetic fixtures [docs/architecture/data-lifecycle.md, lines 3-37]. |
| License | No tracked `LICENSE` file was found. |

No tests or builds were executed for this audit: the requested scope prohibits installation or modification, and the audit did not use commands that could create environments, caches, build products, or test artifacts. CI configuration and committed test source were inspected instead.

## 5. Architecture and quality assessment

### Architecture and boundaries

**Confirmed strengths**

- The documented module boundaries are clear and resist premature coupling: CONFLUX owns computation; INSIGHTS owns metadata/provenance; DESIGN owns standards; WEBSITE remains static [docs/architecture/system-context.md, lines 7-25].
- ADR 0001 explicitly prevents a shared repository from becoming a shared runtime [docs/architecture/decisions/0001-modular-monorepo.md, lines 11-20].
- The data lifecycle correctly prevents repository-local fallback and distinguishes immutable raw data, re-creatable intermediates, processed data, and outputs [docs/architecture/data-lifecycle.md, lines 3-37].
- Cross-platform CI and Windows setup are already first-class [`.github/workflows/ci.yml`, lines 10-28; docs/contributing/windows.md, lines 1-40].

**Confirmed gaps**

- No implementation-level interface exists between CONFLUX output metadata, INSIGHTS records, and WEBSITE published content. The system-context diagram explicitly says it is conceptual rather than a runtime pipeline [docs/architecture/system-context.md, lines 27-40].
- CONFLUX does not yet have internal layers for I/O, canonical data models, validation, transformations, and delivery; this is appropriate only while it remains a diagnostic scaffold.

### Data and spatial-computation readiness

The external-data boundary is sound, but it is documentation-only in operational terms. `ConfluxSettings` accepts any non-empty path and neither requires an absolute path nor validates that it identifies an appropriate directory [packages/conflux/src/conflux/settings.py, lines 18-27]. This is not a current runtime blocker because no data-processing command exists; it must be addressed before any command reads or writes data.

There is no current CRS, geometry, raster, vector, temporal, units, NoData, or resolution behavior to assess. It would be inaccurate to describe the project as already providing spatial computation.

### API, CLI, testing, documentation, and operations

- The existing CLI is consistent and has good failure behavior for its narrow scope.
- The Pydantic model is appropriately immutable, but it currently represents only a path.
- Tests cover the single executable behavior but do not validate INSIGHTS YAML or DESIGN/WEBSITE content contracts.
- Documentation is unusually clear about current scope and avoids overstating implementation.
- CI is appropriate for the present foundation. It does not yet need a geospatial test matrix because geospatial functionality and dependencies are absent.

## 6. Findings, priorities, and confidence

Priorities distinguish verified gaps from forward-looking risks. A planned capability is not presented as a defect merely because it does not yet exist.

| Priority | Status | Finding | Evidence | Impact and recommendation |
| --- | --- | --- | --- | --- |
| P0 | Confirmed: none | No issue currently blocks the implemented diagnostic CLI or static-site architecture. | Current scope is intentionally minimal; CI and focused test source are present. | Do not fabricate a P0 issue before the first real spatial workflow exists. |
| P1 | Confirmed | CONFLUX has no common spatial data contract or processing pipeline. | Only `settings.py` and `cli.py` implement a data-root diagnostic; runtime dependencies are Pydantic and Typer only. | Establish a canonical asset/operation/output contract before adding any domain processor. Otherwise each future dataset will invent incompatible metadata, I/O, and provenance. |
| P1 | Confirmed | `LAGUNE_DATA_DIR` is not validated as an absolute usable directory. | `Path(data_dir).expanduser()` is accepted without absolute/directory checks [settings.py, lines 18-27], while docs require an absolute root [data-lifecycle.md, lines 3-12]. | Make the configuration contract enforceable before data I/O exists; define whether commands may create approved child directories. |
| P1 | Confirmed | INSIGHTS records cannot be validated in local development or CI. | A schema and example exist, but no validator command, test, or CI step refers to `insights/`. | Add a focused schema-validation test and a controlled vocabulary when actual records begin; reject invalid metadata before publication. |
| P1 | Confirmed | Research metadata lacks spatial/temporal/data-quality fields needed for reproducible spatial outputs. | Schema has sources, output URI, and general provenance but no CRS, bbox/geometry, temporal coverage, units, resolution, NoData, checksums, or processing-step references [schema, lines 25-107]. | Define an output-asset manifest or extend the record schema once the first real workflow establishes concrete requirements; avoid adding speculative fields without an actual dataset. |
| P2 | Confirmed | No package/repository license is tracked. | No `LICENSE` file is listed by `git ls-files`. | Decide and add a license before inviting external use, contributions, or redistributable outputs. |
| P2 | Confirmed | WEBSITE has no mechanism to select, validate, and publish INSIGHTS records or CONFLUX outputs. | One hard-coded landing page only [website/src/pages/index.astro, lines 1-55]. | Add a build-time curated content adapter only after a stable published-record contract exists; keep the site static. |
| P2 | Potential risk | Direct WEBSITE imports from `../../design` are simple today but create an implicit cross-directory asset API. | `index.astro` imports shared CSS/SVG with relative paths [lines 1-2]. | Document this as the supported consumption mechanism or introduce a lightweight shared-design packaging strategy only when more pages/apps need it. |
| P2 | Potential risk | Raster/GDAL-family dependency installation may complicate Windows and CI portability. | The project correctly prohibits adding heavy GIS libraries without a documented use case and verified Windows path [docs/contributing/windows.md, lines 31-40]. | Validate one chosen dataset/workflow on the supported Python/OS matrix before making a geospatial stack foundational. |
| P3 | Confirmed | `category` is described as controlled but no vocabulary is documented. | Schema description requires documentation [schema, lines 21-24]. | Define it with the first real records rather than guessing a taxonomy now. |
| P3 | Confirmed | No automated content/accessibility checks cover the static site. | Website CI runs only `npm run build` [`.github/workflows/ci.yml`, lines 30-46]. | Add focused checks only when pages, navigation, and research content make those checks actionable. |
| P3 | Unverified hypothesis | Design token changes could drift from visual-system prose over time. | The design README instructs synchronized updates, but no automated consistency check exists [design/tokens/README.md, lines 1-6]. | Treat the CSS file as canonical; consider a small documentation review checklist rather than brittle parsing. |

## 7. Recommended target architecture

Retain the four existing modules and their ownership boundaries. They are correctly partitioned for the platform's stated purpose. Do **not** create a backend, shared database, agent runtime, or generic platform SDK.

```text
packages/conflux/
  src/conflux/
    settings.py             # external data-root contract
    models/                 # stable Pydantic models for assets/jobs/results
    catalog/                # source and local asset manifests, not bulk data
    io/                     # format-specific readers/writers behind a stable interface
    validation/             # CRS, schema, spatial/temporal coverage, NoData checks
    operations/             # narrowly scoped reusable transformations
    workflows/              # reproducible named analyses composed from operations
    cli.py                  # thin command groups over public workflows
  tests/
    fixtures/               # tiny synthetic, authorized fixtures only

insights/
  schema/                   # stable record and output-manifest schemas
  research/                 # human-reviewed research records
  vocabularies/             # only when actual controlled terms exist

design/
  brand/ styles/ cartography/ visualization/

website/
  src/
    content/                # reviewed, public-safe build-time projections only
    pages/
```

### Shared contracts to establish

1. **Spatial asset manifest:** identifier, source/citation/license, relative external-data location, format, checksum where practical, CRS, extent, temporal coverage, dimensions/resolution, units, NoData, and quality status.
2. **Processing/run manifest:** input asset IDs and versions, named operation/version, parameters, execution time, software version, output asset IDs, and warnings/errors.
3. **Published research projection:** a deliberately limited build-time view of INSIGHTS metadata plus selected output references; it must exclude restricted source locations and non-public notes.

The first two contracts should be Pydantic models in CONFLUX and serializable JSON/YAML schemas usable from INSIGHTS. The third should remain an Astro build-time adapter, not an API. Avoid a universal `Dataset` abstraction, plugin framework, database catalog, or distributed workflow engine until a second or third real workflow proves the common need.

## 8. CONFLUX capability route

### 8.1 Order of capability development

1. **Configuration and asset identity:** finish the enforceable data-root contract, define manifests, and offer CLI diagnostics/validation. This directly extends the existing settings/CLI foundation.
2. **One format and one complete workflow:** select a real, documented research case and add only its required data reader, normalizer, spatial checks, deterministic transform, output writer, and provenance manifest.
3. **Generalize only repeated needs:** extract raster/vector interfaces and shared CRS, extent, NoData, and quality helpers after the first workflow.
4. **Add domain capabilities incrementally:** terrain, vegetation, climate, hydrology, soil, demographics, and POI work should be prioritized by approved research questions and source availability, rather than a checklist.
5. **Compose multi-source analyses:** only when inputs have compatibility checks for CRS, resolution, temporal alignment, units, coverage, and uncertainty.

### 8.2 Data standards

Before any processor is accepted, define these behaviors per supported asset type:

| Standard | Required policy |
| --- | --- |
| Input format | Explicit supported formats and reader versions; preserve raw sources unmodified under `raw/`. |
| CRS | Require explicit CRS; reject or flag unknown CRS; document target CRS selection by analytical purpose rather than adopting one global projection. |
| Extent/resolution | Capture bounding extent, grid alignment/pixel size for rasters, and geometry validity/precision for vectors. |
| Time | Store timezone/calendar/interval semantics and state how inputs are temporally aligned. |
| Units | Capture source and output units; make conversions explicit in run manifests. |
| NoData | Preserve original sentinel/mask information, define conversion rules, and report missing-data proportions. |
| Quality | Validate geometry/raster metadata, CRS, coverage, expected attributes/bands, and incompatible overlay/resampling preconditions. |
| Output | Write under `processed/` or `outputs/` with stable relative paths and a co-located machine-readable manifest; retain inputs and parameters. |
| Provenance | Link source, transforms, parameters, software version, output, and research record without embedding sensitive/raw data in Git. |

### 8.3 Dependency recommendations

| Technology | Recommendation | Priority | Rationale |
| --- | --- | --- | --- |
| Pydantic | Retain and expand for manifests/settings. | Immediate | Already present; suitable for stable contracts and CLI input validation. |
| Typer | Retain and organize into explicit command groups as workflows appear. | Immediate | Already present and tested; keep CLI thin. |
| PyProj | Add when the first workflow must inspect, transform, or compare CRS. | First spatial workflow | CRS correctness is fundamental, but it is unnecessary for the current data-root diagnostic. |
| Shapely | Add only with the first vector geometry validation/transformation requirement. | First vector workflow | Provides focused geometry operations without prematurely committing to a full tabular GIS abstraction. |
| Rasterio | Add only for an accepted raster workflow (DEM, NDVI, gridded climate). | First raster workflow | Provides raster I/O, transforms, masks, and metadata; test Windows install and CI first. |
| GeoPandas | Add when vector attribute tables plus file I/O/spatial joins are required. | First vector-tabular workflow | Useful for common vector workflows; avoid it if Shapely plus a narrower reader suffices. |
| Xarray | Add for labeled multidimensional/temporal arrays such as NetCDF climate. | Climate-specific | Not needed for static raster or vector workflows. |
| GDAL | Do not depend on it directly at first. | Deferred | Rasterio/PyProj may bring proven binary dependencies; introduce direct GDAL only for a documented unsupported need. |
| DuckDB Spatial | Consider for local analytical catalogs and repeated SQL spatial queries. | Deferred | There is no catalog/database or query workload yet. |
| Polars | Consider for large non-spatial tabular preprocessing proven to bottleneck or simplify a workflow. | Deferred | It does not solve geometry/raster concerns and is not yet justified. |

## 9. Development plan

### Phase 0 — Contract decisions and repository readiness

**Priority:** P1  
**Goal:** Make the existing foundation executable as a safe spatial-data platform boundary.

| Item | Work | Primary locations | Acceptance and tests |
| --- | --- | --- | --- |
| Data-root contract | Require an absolute configured path; define existence/creation rules; distinguish read-only source roots from managed output roots. | `packages/conflux/src/conflux/settings.py`, `cli.py`, tests; `docs/architecture/data-lifecycle.md` | Unit tests for unset, relative, invalid, valid, and approved child-dir cases; clear cross-platform errors. |
| Asset/run manifests | Design and document minimum fields and public/private boundaries. | New CONFLUX models; INSIGHTS schema/docs; ADR if the contract is cross-module | Model serialization/deserialization tests; fixture manifests; no machine-specific absolute paths. |
| INSIGHTS validation | Add schema validation in tests/CI and publish the initial category vocabulary only if required by actual records. | `insights/`, root Python test config, CI | Invalid fixture fails; example succeeds; validator runs in existing CI. |
| Licensing decision | Select and add a project license. | `LICENSE`, README as needed | License is explicit and compatible with intended code/assets/content use. |

**Prerequisites:** Owner decisions in section 11.  
**Do not do yet:** Add GIS libraries, database services, or a full data catalog.

### Phase 1 — First end-to-end spatial reference workflow

**Priority:** P1  
**Goal:** Prove the contracts through one approved, small, reproducible research question.

| Item | Work | Primary locations | Acceptance and tests |
| --- | --- | --- | --- |
| Use-case selection | Select one publicly redistributable or documented external dataset and one analytical question. | INSIGHTS record; source documentation | Research question, license, source access date, limitations, and expected output are approved. |
| Minimal reader/normalizer | Add only required format support and validation. | `conflux/io/`, `validation/`, fixtures | Tiny synthetic fixture test plus optional externally gated smoke test; no bulk data in Git. |
| CRS/coverage/NoData checks | Use PyProj and the minimum vector/raster dependency justified by the chosen asset. | `conflux/validation/` | Tests cover unknown/incompatible CRS, bad coverage, and NoData/missingness behavior. |
| Deterministic output | Produce a processed asset and run manifest under the external data root. | `conflux/workflows/`, CLI | Repeated synthetic runs yield equivalent metadata/output; CLI reports paths and warnings explicitly. |

**Prerequisites:** Phase 0 manifests and data-root contract.  
**Exit criterion:** A new developer can obtain a documented legal input, run one command, inspect a reproducible output and manifest, and find its INSIGHTS record.

### Phase 2 — Generalize demonstrated spatial primitives

**Priority:** P1  
**Goal:** Extract only the common functionality proven by the first workflow and support a second contrasting source type.

| Item | Work | Acceptance and tests |
| --- | --- | --- |
| Raster/vector boundary | Formalize one or both interfaces according to Phase 1 evidence. | Cross-format metadata and invalid-input tests; retain synthetic fixtures. |
| Quality report | Produce structured checks/warnings for CRS, geometry, extent, resolution, bands/attributes, units, and missingness. | Golden JSON/YAML quality-report tests and CLI exit behavior. |
| Reusable operations | Extract reprojection, clipping, masking/resampling, or vector overlay only where two workflows share them. | Regression tests confirm equivalent output/provenance. |
| Second workflow | Add a use case that validates whether abstractions are genuinely reusable. | Independent end-to-end fixture and documented limitations. |

**Suggested ordering:** choose either a DEM/terrain workflow (raster) or a bounded vector accessibility/administrative workflow first; choose the other second. Defer climate/NetCDF and multi-source fusion until formats and temporal behavior are proven.

### Phase 3 — Domain analyses and controlled multi-source fusion

**Priority:** P2  
**Goal:** Add approved environmental and social datasets without weakening comparability or provenance.

| Domain | Entry condition | Required checks |
| --- | --- | --- |
| DEM/terrain | Raster core is demonstrated. | Vertical datum/units, slope/aspect method, resolution, edge effects. |
| NDVI/vegetation | Raster/masking core and acquisition metadata exist. | Band/product definition, cloud/mask policy, temporal compositing, range/NoData. |
| Climate/weather | Temporal array need is documented. | Calendar/timezone, units, station/grid provenance, aggregation and alignment. |
| Hydrology | Hydrologic question and DEM/network source are approved. | Flow-direction conventions, basin boundaries, conditioning assumptions. |
| Soil/demographic/POI | Spatial joins and source update/licensing policy exist. | Attribute semantics, geometry validity, temporal versioning, aggregation/privacy limits. |
| Fusion | At least two inputs have validated manifests. | CRS, resolution, extent, time, units, uncertainty, and resampling/aggregation choices. |

**Technology gate:** Introduce Rasterio, GeoPandas, Shapely, Xarray, or DuckDB Spatial only when their corresponding entry condition is met and Windows/Ubuntu CI installation is verified.

### Phase 4 — INSIGHTS as a reviewed research catalog

**Priority:** P2  
**Goal:** Turn metadata files into a reliable, public-safe catalog linked to reproducible outputs.

- Establish category/status vocabulary and authoring guidance.
- Add references from research records to input/output/run manifests.
- Define a compact, public publication projection and validation rules.
- Add reviewed real records only after sources, licenses, and claims have been checked.

**Acceptance:** Every published record identifies the question, methods, sources/access dates/licenses, outputs, limitations, and provenance; no raw, restricted, or machine-specific data enters Git.

### Phase 5 — WEBSITE research presentation

**Priority:** P2  
**Goal:** Present reviewed research statically with the established DESIGN standards.

- Add build-time loading of only validated public record projections.
- Build research index/detail pages, output captions, source/method/limitation blocks, and accessible map/chart presentation.
- Preserve `output: "static"` and avoid runtime data access, authentication, database, or API requirements.

**Acceptance:** `npm run build` succeeds without `LAGUNE_DATA_DIR`; published content renders documented provenance/limitations; maps/charts include required contextual information from DESIGN standards.

## 10. Next executable tasks

The following ordered backlog is intentionally narrow:

1. Record decisions for the first research question, first spatial data type, source/license, and whether CONFLUX may create managed output directories.
2. Add an ADR and implementation/tests for the enforceable `LAGUNE_DATA_DIR` contract.
3. Define the smallest asset and run-manifest schemas from that specific first workflow, with synthetic fixtures and validation.
4. Add INSIGHTS schema validation to the existing Python test suite/CI.
5. Implement the first end-to-end workflow and only the spatial dependency it proves necessary.

## 11. Owner decisions required before implementation

1. **First reference workflow:** Should the platform prove raster terrain/DEM processing first, or vector accessibility/administrative analysis first? This determines the minimum spatial dependency and data contract.
2. **Managed external data directories:** May CONFLUX create `interim/`, `processed/`, and `outputs/` under a valid `LAGUNE_DATA_DIR`, or must an operator provision all directories? The current docs say data-root creation is operator-controlled but do not state child-directory behavior.
3. **Manifest authority:** Should CONFLUX emit JSON manifests that INSIGHTS references, or should INSIGHTS YAML be the canonical record with CONFLUX validating/augmenting it? Recommendation: CONFLUX owns machine-generated run/asset manifests; INSIGHTS owns reviewed research narrative and links to them.
4. **Publication boundary:** Which outputs and metadata fields are eligible for the static public website, particularly when source licenses or operational paths are restricted?
5. **License:** Which license should govern repository code, DESIGN assets, and research metadata/content? A single license may not suit all three.

## 12. Git and collaboration state

At audit time:

- Active branch: `main`, tracking `origin/main`; working tree reported clean.
- `HEAD`: `d2ae8e1`, merge of brand work.
- Recent history: foundation commit `cbe3f05`, brand integration `e09faaa`, then the merge.
- Remote branches present: `origin/main`, `origin/feat/brand`, and `origin/feat/conflux-core`.
- The remote `feat/brand` and `feat/conflux-core` tips are already reachable from `main`; the read-only branch comparison reported no remote branch unmerged into `main`.

No branch operation, commit, merge, or push was performed during this audit.
