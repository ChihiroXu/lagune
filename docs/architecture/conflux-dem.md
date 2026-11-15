# CONFLUX DEM 数据管理基础

## 状态与范围

本文档描述已实现的第一阶段 DEM 数据管理能力。CONFLUX 当前能够校验并手动导入 GeoTIFF DEM、记录本地资产清单、生成 JSON manifest、查询本地库存，以及按 AOI 过滤**本地**资产。它不提供坡度、汇流、地形校正或其他地形分析算法。

初始产品目录包含 Copernicus DEM GLO-30 的名称、约 30 m 名义分辨率和 DSM 类型。产品版本、垂直基准、单位、许可、全球瓦片可用性、官方分发服务、认证要求和下载 URL 未在本开发会话中从官方来源可靠验证，因此目录中以 `null` 或说明性备注表示，绝不推断或伪造。

## 数据目录

所有数据位于绝对环境变量 `LAGUNE_DATA_DIR` 指向的外部目录。手动导入会复制原始 GeoTIFF，绝不修改源文件，也绝不覆盖已经存在的目标文件。

```text
<LAGUNE_DATA_DIR>/
  raw/
    dem/<source>/<product>/<product-version-or-unknown>/
  interim/dem/
  processed/dem/
  manifests/
    assets/dem/<asset-id>.json
    assets/registry.json
    runs/dem/
  cache/dem/
  logs/dem/
```

当前注册表是轻量 JSON 索引；每个条目指向独立的资产 manifest，不需要数据库服务。`raw/` 下的已导入文件视为不可变。重复检测使用源文件 SHA-256，重复导入不会创建第二份资产或 manifest。

注册表适合单进程、低到中等规模的本地清单；它不提供跨进程写锁，完整库存搜索会读取所有 manifest。后续需要并发写入、大规模目录或复杂空间索引时，应迁移到经过设计的本地数据库/索引，并保留现有 JSON manifest 作为可移植记录。`consistency_issues()` 只报告丢失、损坏或未索引 manifest，绝不自动删除用户数据。

## 空间资产与清单

`SpatialAsset` 是可复用的栅格资产合同。它包含 `asset_id`、资产阶段（`raw`、`interim`、`processed`）、来源、产品/版本、瓦片 ID、相对文件路径、格式、CRS、空间范围、分辨率、NoData、数据类型、单位、垂直基准、SHA-256、许可、获取方式和创建时间。未知但尚未核验的值必须为 JSON `null`，而非猜测值。

资产 manifest (`schema_version: "1.0"`) 由资产合同、非破坏性校验报告和记录时间组成。运行 manifest (`schema_version: "1.0"`) 记录工作流、输入/输出资产 ID、参数、软件版本、开始/完成时间、状态和质量报告。运行 manifest 的接口已实现；具体分析工作流在下一阶段写入 `manifests/runs/dem/`。两类 manifest 均为机器可读 JSON，且不存放应由 INSIGHTS 管理的研究叙事和解释。

## 校验与手动导入

已支持 `.tif` 和 `.tiff` GeoTIFF。导入前校验会读取文件、尺寸、波段数、CRS、范围、像元分辨率、数据类型、NoData、首波段基本统计量及 SHA-256。

- 不存在、非 GeoTIFF 或无法由 Rasterio 读取的文件为错误，不能注册。
- 多波段、缺少 CRS 或全 NoData 是警告；资产可以登记，但必须在分析前审查。
- 缺少高程单位或垂直基准，以及首波段含 NaN/无穷值，均会产生警告；系统不会推断或修复这些元数据。
- ZIP 归档尚未实现；请先安全地在仓库外解压，再导入其中的 GeoTIFF。
- 可通过 `--dry-run` 检查计划导入，且不会复制文件或写入 manifest。

```powershell
$env:LAGUNE_DATA_DIR = 'D:\LaguneData'
uv run conflux dem catalog
uv run conflux dem validate D:\Incoming\tile.tif
uv run conflux dem import D:\Incoming\tile.tif --product copernicus-dem-glo-30
uv run conflux dem import D:\Incoming\tiles --product copernicus-dem-glo-30 --dry-run
uv run conflux dem inventory --product copernicus-dem-glo-30
uv run conflux dem search --west 100 --south 19 --east 101 --north 20
```

`dem search` 当前搜索已登记的本地资产；`DEMTileCatalog` 同时提供独立、可复用的 AOI 与全球已知瓦片匹配接口。仓库不内置未经验证的 Copernicus 全球瓦片索引，因此“全球已知瓦片”绝不被误报为“已下载本地资产”。

当前 AOI 匹配仅在 AOI 与资产范围处于相同 CRS 时正确；相切边界不视为具有面积的相交。跨 CRS 转换、反经线 AOI 和无效几何输入尚未实现，调用方必须先规范化 AOI。

## Copernicus 自动获取限制

`DEMProvider` 和 `CopernicusDEMProvider` 定义了未来自动获取所需的 `search_tiles`、`resolve_download`、`download` 与 `validate_source` 操作。Copernicus 实现目前会明确抛出“未实现”错误，绝不产生假成功、构造下载端点或发起网络请求。

在启用自动下载前，必须从 Copernicus 官方产品与分发文档核验并记录：

1. 当前权威分发服务与产品标识/版本；
2. 认证、令牌、服务条款和许可要求；
3. 瓦片目录、可用性和下载 URL 解析方式；
4. GLO-30 的垂直基准、单位、覆盖与实际分辨率；
5. Windows 与 Ubuntu CI 上的下载、校验和错误处理行为。

## 已知限制与下一阶段

- 仅支持 GeoTIFF 和本地 JSON 注册表；没有 ZIP 解包、远程检索或数据库查询。
- CRS、NoData 和多波段警告不会被自动修复。
- 目录产品元数据不替代经核验的官方资料。
- 下一阶段应先核验 Copernicus 官方接入并添加网络模拟测试，再实现受控下载；随后才考虑 DEM 重投影、裁剪、坡度和水文分析。
