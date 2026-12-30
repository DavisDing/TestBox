# TestBox

TestBox 是面向测试工程师的本地工具箱。你可以按订单号核对两份数据、从建表语句生成字段清单和测试数据，或把用例截图整理成 Word 报告。桌面端和命令行共用 **9 个官方插件、10 条命令**，核心流程无需账号、服务器或数据库连接。

[下载 Windows 安装包和 Python wheel](https://github.com/DavisDing/TestBox/releases) · [安装](#安装) · [订单比对示例](#用四笔订单试一次比对) · [命令索引](#命令索引) · [开发与验证](#开发与验证)

![TestBox 桌面端工具目录，按数据、证据、解析和 SQL 分组展示十项工具](docs/screenshots/catalog.png)

## 安装

### Windows 安装包

在 [Releases](https://github.com/DavisDing/TestBox/releases) 选择所需组件。**首次安装、跳过中间版本升级或从旧合包迁移，请选 Install**。仅从对应的上一正式版本升级时可选 Setup。下表中的 `X.Y.Z` 代表目标版本号。

| 用途 | 完整安装 | 同组件增量升级 |
| --- | --- | --- |
| 可视化操作、交互截图 | `TestBox-GUI-Install-vX.Y.Z.exe` | `TestBox-GUI-Setup-vX.Y.Z.exe` |
| 命令行、脚本、批量导入截图 | `TestBox-CLI-Install-vX.Y.Z.exe` | `TestBox-CLI-Setup-vX.Y.Z.exe` |

两者可以同时安装，独立更新，共享用户插件与任务历史。CLI 安装包不含 Qt，`TestBox.exe gui` 无法启动桌面端。使用默认安装目录时，在 PowerShell 中运行下列对应命令。

```powershell
& "$env:LOCALAPPDATA\Programs\TestBox GUI\TestBox-GUI\TestBox-GUI.exe"
$TestBox = "$env:LOCALAPPDATA\Programs\TestBox CLI\TestBox\TestBox.exe"
& $TestBox plugin list
```

下文命令使用 Python 安装产生的 `testbox` 入口。Windows 独立 CLI 用户可将开头的 `testbox` 换成上面的 `& $TestBox`。

<details>
<summary>安装目录和更新文件</summary>

- CLI 和 GUI 的安装目录必须互相独立，均不能与用户数据目录重叠。卸载组件时保留共享数据。完整重装可能保留未登记的旧文件。
- 安装目录中的 `TestBox-CLI-Updater.exe` 和 `TestBox-GUI-Updater.exe` 默认分别获取对应组件的清单。以 CLI 为例，`TestBox-CLI-update-manifest.json` 和 `TestBox-CLI-update-vX.Y.Z.zip` 供更新器使用。独立插件 ZIP 用于按需安装或覆盖插件。
- 更新器检查组件、基线版本、文件路径和 SHA-256，失败时尝试回滚。若提示恢复失败，请保留诊断信息和备份目录。当前未启用发布者签名。

</details>

### Python 安装

需要 Python 3.11 或更高版本。使用源码时，先下载仓库并进入项目根目录。已有源码可以直接创建虚拟环境。

```sh
git clone https://github.com/DavisDing/TestBox.git
cd TestBox
```

**macOS / Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[desktop,evidence]'
testbox gui
```

**Windows PowerShell**（以已安装 Python 3.11 为例）

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,evidence]"
testbox gui
```

也可以用 `testbox-gui` 或 `python -m testbox.gui` 启动。只需基础命令行时，安装命令改用 `python -m pip install -e .`。按需选择可选依赖。

| 选项 | 使用场景 |
| --- | --- |
| `desktop` | PySide6 桌面界面 |
| `evidence` | openpyxl 读取 Excel 数据集，python-docx 和 Pillow 处理证据报告与截图 |
| `desktop,evidence` | 交互截图、标注及上述全部功能 |

已有下载好的 wheel 时，在虚拟环境中用实际文件名替换下方示例，省去源码安装步骤。wheel 已包含官方插件和资源。

```sh
python -m pip install "./testbox-X.Y.Z-py3-none-any.whl[desktop,evidence]"
testbox plugin list
```

## 用四笔订单试一次比对

准备 [基准表 orders.csv](docs/examples/orders.csv) 和 [实际表 actual.csv](docs/examples/actual.csv)。两份文件都是合成数据，可直接保存到本地。截图来自当前 PySide6 桌面端的离屏运行，分别展示黑色、白色和蓝灰主题。

1. 打开 **预览数据**，选择 `orders.csv`，点击 **预览数据**。确认表头、四行订单和金额都能正确读取。
2. 打开 **比对数据**，左侧选择 `orders.csv`，右侧选择 `actual.csv`。比较模式选 **按主键**，主键字段填 `["订单号"]`，点击 **比对数据**。
3. 结果页显示 **数据有差异**。打开 Markdown 或 CSV 明细，核对下面两处变化。可单独导出文件，也可点击 **导出全部（ZIP）**。

| 预览基准文件 | 按订单号配对 |
| --- | --- |
| ![白色主题下预览订单字段和四行样本](docs/screenshots/preview.png) | ![蓝灰主题下设置左右文件和订单号主键](docs/screenshots/compare.png) |

| 订单号 | 字段 | 基准值 | 实际值 |
| --- | --- | --- | --- |
| A001 | 订单金额 | 299.00 | 279.00 |
| A004 | 订单状态 | 待发货 | 已发货 |

![比对任务详情显示数据有差异，可查看或导出 JSON、CSV 和 Markdown 三份报告](docs/screenshots/result.png)

### 用命令行复现

在仓库根目录运行以下命令。[参数文件](docs/examples/compare.json) 已指定两份文件和主键。相对路径按运行命令的目录解析。

```sh
testbox run data.preview docs/examples/orders.csv
testbox --json run data.compare --params-file docs/examples/compare.json
```

应得到 `status = "success"`、`data.equal = false`、`data.difference_count = 2`。自动化脚本先检查进程退出码和 `status`，再检查下表中的业务字段。

| 命令 | 成功执行后看什么 |
| --- | --- |
| `data.compare` | `data.equal` 判断是否一致，`false` 表示发现差异 |
| `data.check` | `data.passed` 判断是否通过，警告和错误分别统计 |
| `sql.diff` | `data.verdict` 为 `equal`、`different` 或 `inconclusive`，最后一种表示信息不足 |
| `sql.codecheck` | 检查脚本和生成计划。实际业务数据的校验结果须在目标引擎执行后取得 |

退出码为 `0` 成功、`2` 参数或用法错误、`3` 插件管理错误、`4` 任务失败、`130` 取消。使用 `--json` 时，已执行的任务将结果写到标准输出，命令参数等错误信息写到标准错误。

## 命令索引

点击工具名查看对应插件的参数、示例和限制。运行 `testbox plugin inspect data.compare` 可查看插件信息。文件名含空格时请加引号。

| 工具 | 命令 | 输入和结果 |
| --- | --- | --- |
| [生成测试数据](plugins/data-generator/README.md) | `data.mock` | 模板、字段规则、DDL 或字段清单 → JSON、CSV、XLSX、TXT、SQL 或 ZIP |
| [预览数据](plugins/data-preview/README.md) | `data.preview` | 查看解析样本、总行数、来源位置和警告 |
| [比对数据](plugins/data-compare/README.md) | `data.compare` | 按位置、单键或组合键、无序多重集合比对，输出差异明细 |
| [检查数据质量](plugins/data-check/README.md) | `data.check` | 必填、唯一、类型、枚举、范围、长度、跨字段比较及行数检查 |
| [解析 DDL 字段](plugins/sql-parser/README.md) | `sql.parse` | 建表语句 → JSON、CSV 或 XLSX 字段清单 |
| [生成 SELECT](plugins/sql-select/README.md) | `sql.select` | 按表分组，将字段清单转为查询文本 |
| [预览 SQL 结构](plugins/schema-diff/README.md) | `sql.preview` | 查看 SQL 或结构清单能确定的字段与未知信息 |
| [比对 SQL 结构](plugins/schema-diff/README.md) | `sql.diff` | 比较两侧声明或可推断的结构，标明信息完整度 |
| [生成码值校验 SQL](plugins/code-value-check/README.md) | `sql.codecheck` | 测试清单和映射配置 → SQL 脚本、生成计划和报告 |
| [生成测试证据](plugins/evidence-tool/README.md) | `evidence.build` | Excel 用例和截图 → Word 报告、状态更新副本和追踪索引 |

### 桌面操作

- 在工具目录按 `Ctrl+F`（macOS 用 `⌘F`）搜索中文名称或命令。用方向键切换“全部 / 收藏 / 最近使用”，点星标只更改收藏。最近使用保留最近成功打开配置的 12 条不同命令。
- 文件选择框中按 `Ctrl+L`，粘贴目录路径并按回车定位。选择文件后再确认。更改文件或解析设置会使上次预览失效。
- 在“任务历史”按任务 ID、命令、状态或时间筛选。点击“查看详情”复制任务 ID、查看报告和日志。点击“打开配置”可修改参数，确认运行后才创建新任务。
- 在“插件与诊断”选择一行，查看命令、声明能力、Core 兼容范围和实际加载路径。侧栏“设置…”可切换三种主题，切换时保留表单内容。

## 常用流程

以下示例在仓库根目录运行。包含内嵌 JSON 的命令使用 Bash / Zsh 引号规则。复杂参数或不同终端之间共享配置时，可用 `--params-file` 传入 UTF-8 JSON 对象。同一参数只指定一次。

### 生成数据和检查质量

桌面端打开“生成测试数据”后可直接生成 10 条客户模板 JSON。命令行需指定模板、字段规则或输入文件。使用相同版本、输入、参数和种子可以复现数据。单次最多 100,000 条，唯一性只对显式开启的字段和本次任务生效。模拟数据仅供测试，不可用于真实认证。

```sh
testbox run data.mock --template retail_customer --count 100 --format csv --seed 10001
testbox --json run data.check docs/examples/orders.csv --set 'rules=[{"type":"required","fields":["订单号"]},{"type":"unique","fields":["订单号"]}]'
```

### 解析 DDL 并复用字段清单

桌面端在“解析 DDL 字段”的成功结果页点击“生成 SELECT”。命令行用 [示例建表文件](docs/examples/orders.sql) 得到默认 JSON 清单，再导出给下游命令。将 `TASK_ID` 替换为第一条命令返回的任务 ID。

```sh
testbox run sql.parse docs/examples/orders.sql
testbox task export TASK_ID TASK_ID.json --output fields.json
testbox run sql.select fields.json --dialect mysql
testbox run data.mock fields.json --count 10 --seed 7
```

### 比较 SQL 结构和生成码值校验脚本

```sh
testbox run sql.preview docs/examples/orders.sql
testbox --json run sql.diff --set 'left_text=CREATE TABLE t (id INTEGER);' --set 'right_text=SELECT * FROM t;'
testbox run sql.codecheck --params-file plugins/code-value-check/examples/config.json
```

第二条命令的 `SELECT *` 无法确定完整字段，预期结论为 `inconclusive`。纯 SQL 保存在 `.txt` 时需显式指定读取格式 `sql`。结构比对不判断复杂查询的语义等价性。

[码值示例](plugins/code-value-check/examples/) 使用合成清单和文件映射，生成包含建表、写入结果表和查询的 SQLite 脚本。请先核对关联键、码值域、附加条件、引擎版本及写入范围。只需查询时选 `select_only`，同时移除保存范围等仅写入模式使用的参数。TestBox 不连接业务数据库，也不执行生成的 SQL。外部引擎需要分别验证，Trino 仅提供实验性只读生成。

### 定宽文本和多表批处理

- 预览、比对和质量检查共用读取设置。支持 CSV、TSV、分隔或定宽 TXT、JSON、JSONL、NDJSON、XLSX 和 XLSM。Excel 不执行宏或重算公式。旧版 XLS、DOC、PPT 转换和 XML 导入暂不提供。
- 默认保留前导零、空格、大小写及数据类型。跨格式比对时可分别设置列映射、去空格和类型转换。比如 CSV 的字符串金额需要显式转为数值，才能使用数值容差。
- 桌面端可添加文件夹当前层的数据文件。CLI 用 `inputs` 或 `left_inputs`、`right_inputs` 传文件数组。各工作表独立处理。默认按去扩展名的文件名和工作表名配对，单文件对允许文件名不同。
- 每侧最多 100 个文件，展开和最终配对各最多 100 项。缺失配对、重名冲突或单项执行失败会使整批失败，已完成的报告留在工作区。预览默认展示前 20 行，修改输入或解析设置后需重新预览。

以下示例需自备相应文件。`fixed.txt` 每行形如 `001张三`，无表头。两个工作簿按同名工作表比对。

```sh
testbox run data.preview fixed.txt --set 'options={"format":"fixed","widths":[3,2],"width_unit":"characters","has_header":false,"columns":["id","name"]}'
testbox --json run data.compare expected.xlsx actual.xlsx --set 'left_options={"sheets":"all"}' --set 'right_options={"sheets":"all"}'
```

### 生成测试证据

选择 XLSX/XLSM 用例文件。桌面交互模式下先确认列映射，再按 F8 截图、标注并保存。macOS 首次截图可能需要授予屏幕录制权限。已有图片时可选“导入已有截图”，按待执行项顺序或明确的 Excel 行号关联。

```sh
testbox run evidence.build cases.xlsx --interactive false --set 'screenshots=["step-1.png","step-2.png"]' --set 'row_indexes=[2,3]'
```

批处理需显式关闭交互模式。示例将两张图片分别关联到第 2、3 行。原工作簿保留，任务输出包含更新后的副本和 `evidence-index.json`。

## 任务记录与导出

通过侧栏“当前任务”返回运行页后，可取消当前窗口发起的任务。“任务历史”支持按状态、命令、时间和任务 ID 筛选。打开历史配置后需手动重新执行。将下列 `TASK_ID` 替换为实际值，单文件导出使用结果 `files` 中的相对路径。

```sh
testbox task list --command data.compare --status SUCCEEDED --limit 10
testbox task show TASK_ID
testbox --json task result TASK_ID
testbox task report TASK_ID --output report.md
testbox task export TASK_ID --archive --output outputs.zip
```

`task report` 导出任务报告，`task export` 导出成功任务登记的产物。每个 `workspace/<任务ID>/` 保存暂存输入、输出、日志、`manifest.json`、`result.json` 和 `report.md`。历史索引为 `workspace/task_history.sqlite3`。

| 运行方式 | 工作区 | 用户插件 |
| --- | --- | --- |
| 项目根目录源码或可编辑安装 | 项目下的 `workspace/` | 用户数据目录下的 `plugins/` |
| Windows 安装包或 Python wheel | 用户数据目录下的 `workspace/` | 用户数据目录下的 `plugins/` |

Windows 用户数据目录为 `%LOCALAPPDATA%\TestBox`，其他平台为 `${XDG_DATA_HOME:-~/.local/share}/testbox`。找不到任务时先核对运行方式和工作区。诊断信息会脱敏，输入副本、预览、截图和报告仍可能包含原始业务值，分享前请检查。

**清理前先导出所需文件。** `testbox workspace clean --before YYYY-MM-DD --confirm` 永久删除本地指定日期零点之前符合条件的工作区，保留历史索引。桌面端可另行勾选删除历史记录。仅保留索引无法恢复已清理的文件。

## 常见问题

| 现象 | 排查方法 |
| --- | --- |
| 找不到 `testbox` 命令 | 确认已激活安装项目的虚拟环境，或用 `python -m testbox.cli plugin list` 检查。Windows 独立安装包使用上面的 EXE 路径 |
| CSV 金额相同却报差异 | 先预览两侧，核对字符串、数字、前导零与空格。金额按需在两侧设置 `types` 为 `decimal`，编号通常应保留字符串 |
| 表格里出现前置单引号 | CSV/TXT 会保护可能被表格软件当作公式的字符串。要保留原始字符串可选择 JSON |
| 显示任务成功却没有通过检查 | 读取 `data.equal`、`data.passed` 或 `data.verdict`，检查业务差异与规则报告 |
| 批次失败或无法导出 | 在任务详情查看未配对项和单项错误，检查文件名、工作表名与数量上限。修正后重跑，成功任务才能导出登记产物 |
| 结果页文本显示不全 | 文本预览最多读取 128 KiB。导出产物后查看完整文件，另行核对报告中的明细截断标记 |

## 插件管理与安全

插件以当前用户权限执行本地 Python 代码。子进程隔离用于处理异常，无法阻止恶意访问。安装前核对来源、能力声明和代码，确认信任后才使用 `--trust-code`。同名用户副本可覆盖官方插件，卸载用户副本后恢复内置版本。

```sh
testbox plugin validate ./plugins/data-preview
testbox plugin package ./plugins/data-preview --output ./data-preview.zip
testbox plugin validate ./data-preview.zip
```

安装可信包使用 `testbox plugin install ./data-preview.zip --trust-code`，替换已安装的用户副本需加 `--force`。卸载用户副本用 `testbox plugin uninstall data-preview`。官方资源受保护。插件 ZIP 根目录应直接包含 `manifest.yaml`。

<details>
<summary>为新插件声明工具名称和分组</summary>

下面是清单片段。完整示例见 [data-preview 清单](plugins/data-preview/manifest.yaml)。同一 `category` 的命令归为一组，分组名称应保持一致。缺少显示名称时使用对应标识。桌面端安装后会刷新目录。

```yaml
name: data-preview
display_name: 数据解析预览
category: data
category_display_name: 数据
commands:
  - name: data.preview
    display_name: 预览数据
    input_schema: schemas/data.preview.json
```

插件专属 `TESTBOX_<PLUGIN>_*` 配置由 Core 解析后经 SDK 的 `context.config` 传入。插件不得依赖任意宿主环境变量。

</details>

## 开发与验证

在已安装项目依赖的源码环境中运行测试。缺少可选依赖时请核对跳过项。

```sh
python -m unittest discover -s tests -v
```

验证发行包时，先把 wheel 安装到**仓库目录之外**的独立虚拟环境，再从源码根目录执行 `python scripts/smoke_installed.py --python <目标环境的Python路径>`。脚本会拒绝仓库内的模块路径，以排除误用源码。目标环境安装相应依赖后可加 `--gui --evidence`。离屏 GUI 和合成证据测试无法验证系统截图权限或真实桌面操作。

[构建工作流](.github/workflows/build.yml) 在推送到 `main` 或 `master` 时准备补丁版本，完成构建和检查后发布。PR 只执行验证。Windows 原生安装、增量、回滚和卸载检查使用 [专用临时 runner 脚本](scripts/smoke_windows_installers.py)，仅允许无既有 TestBox 注册的 GitHub 托管 Windows 临时环境。合成增量测试与相邻正式版本升级需分别验收。

- [需求与验收标准](docs/REQUIREMENT.md) · [技术设计](docs/DESIGN.md) · [安全加固方案](docs/SECURITY_HARDENING.md) · [项目上下文](docs/AI_CONTEXT.md) · [历史归档](docs/archive/)
- [行政区划数据来源和许可](plugins/data-generator/data/THIRD_PARTY_NOTICES.md) · [固定版本与校验值](plugins/data-generator/data/metadata.json)。上游数据采用 WTFPL-2.0。
