# 史论与设计坐标总库

一个本地优先、数据驱动的综合史论学习网站框架，把设计史、世界史、艺术史、中外历史地图对照和题库自测放在同一个单文件产物中。

当前版本是可继续扩充的网站骨架：时期、条目、题目、地图年份和资料来源均由 `data/*.json` 驱动；不依赖后端、数据库或在线字体。题库解析资料属于私有学习数据，不进入公开构建。

## 页面预览

以下截图来自公开构建 `dist/index.html`。

![总览页](docs/screenshots/01-overview.png)

| 中国设计史阶段时序框架 | 世界现代设计史全景框架 |
| --- | --- |
| ![中国设计史框架](docs/screenshots/02-framework-china.png) | ![世界设计史框架](docs/screenshots/03-framework-world.png) |

| 设计学概论专题 | 知识导图 |
| --- | --- |
| ![设计学概论](docs/screenshots/04-design-theory.png) | ![知识导图](docs/screenshots/05-mindmaps.png) |

| 示例试卷排版 | 资料来源与版权边界 |
| --- | --- |
| ![示例试卷](docs/screenshots/07-exam-paper.png) | ![资料来源](docs/screenshots/08-sources.png) |

| 艺术史主干时间轴 | 艺术史单期聚焦 |
| --- | --- |
| ![艺术史主干时间轴](docs/screenshots/09-art-history-axis.png) | ![艺术史单期聚焦](docs/screenshots/10-art-history-focus.png) |

| 世界现代设计史风格时间轴 | 风格节点详情与色卡 |
| --- | --- |
| ![世界现代设计史风格时间轴](docs/screenshots/11-design-style-axis.png) | ![风格节点详情与色卡](docs/screenshots/12-design-style-selected.png) |

## 当前模块

- **总览**：统一入口、模块统计和学习进度。
- **世界史坐标**：六时期政治/制度/经济、中国脉络、设计史连接和关键事件。
- **艺术学概论**：艺术本质、文化系统、门类语言、发展思潮、创作作品与接受批评的独立理论框架。
- **艺术史框架**：主干交错时间轴（上外下中或单地区上下交错、六期分段聚焦、点击看人物作品）与时期明细双视图。
- **艺术时间线**：中外朝代、文明和艺术流派的宽幅时间条，支持时期/地区筛选、详情和资料来源核验。
- **设计学概论**：设计学学科本体、方法、设计师与批评、中国设计思想和当代议题的独立专题框架。
- **设计史框架**：中外设计史支持「风格时间轴」（世界现代 16 风格光晕圆点轴、专属色卡与视觉关键词、点击跳转对应单元）、「全景长图」与「列表框架」。
- **设计时间线**：私有导入的世界现代设计运动甘特式时间线，支持章节、地区筛选和人物/作品/影响详情。
- **知识导图**：由章节 JSON 和私有结构化节点原生渲染；未完成结构化的 PDF/扫描导图只保留书目、章节和页码索引，不直接贴位图。
- **中外地图对照**：同一年份并排加载江山时序中国地图与世界地图，支持六期快捷年份、手动年份和新窗口打开。
- **专题历史地图**：保留中国史地点/事件深度链接与世界史时期链接。
- **题库自测**：公开示例题、私有解析题库、试卷/自测两种排版和答案卷切换；试卷模式支持浏览器打印为 PDF。
- **资料来源**：记录学术中译本优先级、本地资料、公开大纲、论文工具和版权边界。

## 视觉规范

网站采用 tectviz-layout 的 **Signal Proof（实证蓝）** 方向，并按瑞士国际主义网格实现：冷灰档案底、单一电蓝强调、直角细框、4/8 间距刻度、左对齐排版、表格化索引和等宽数字。所有路由由 `.page-stack` 统一纵向节奏，页头、工具栏、主从列表、面板、提示条和题目卡均使用同一套组件类；样式集中在 `src/styles.css`，不依赖外部字体或图片。

## 目录结构

```text
data/
  meta.json                 # 站点名称、版本、存储前缀
  world-history.json        # 世界史六时期结构化数据
  art-history.json          # 中外艺术史六时期骨架
  art-theory.json           # 艺术学概论专题导图、文献依据与来源关联
  art-timeline.json         # 中外艺术史时间线条目、分期颜色和资料来源
  design-framework.json     # 中外设计史章节框架与题型骨架
  design-theory.json        # 设计学概论专题导图、文献依据与来源关联
  mindmaps.json             # 导图集合、章节顺序、结构化状态和页数索引
  questions.sample.json     # 可公开的示例题
  atlas.json                # 中国/世界地图与中外对照年份
  sources.json              # 资料来源和版权说明
  academic-sources.json     # 学术中译本、版本核验与论文工具边界
src/
  template.html             # 单文件 HTML 模板
  styles.css                # 全部样式
  app.js                    # 原生 JS 路由、状态和渲染
tools/
  build.py                  # 校验 JSON 并生成 dist/index.html
  build_private_preview.py  # 合并私有 JSONL、结构化导图/时间线 JSON、构建层 OCR 清洗与底本页码，生成不公开 HTML
  import_legacy_timeline.py # 从归档的旧版交互式时间线 HTML 提取结构化运动数据
  ocr_corrections.json      # 可追溯的构建层 OCR 校正规则与资料来源
  source_catalog.json       # 不含本机路径的底本书目、资料形态和公开核验链接
  provenance.py             # 题目到底本书目、PDF/OCR 页码的映射
  source_block_repair.py    # 构建层重建答案键粘连的选择题块
  fill_repair.py            # 构建层补示填空空位并规整短答案分隔符
  ocr_blank_repair.py       # 按扫描 OCR 片段坐标间隙定位丢失的填空横线
  fill_block_repair.py      # 从文本 PDF 或扫描 OCR 页重建粘连后续题目的填空题块
  audit_ocr_quality.py     # 扫描低置信 OCR 块、错词和解析结构异常
  extract_pdf_text.py       # 文本型 PDF 抽取
  ocr_pdf_pages.py          # 扫描 PDF 逐页 OCR 缓存
  parse_shengcai_bank.py    # 题库文本解析
  build_timeline_board.py   # 可选：世界史时间轴展板/PDF 生成器
dist/
  index.html                # 公开单文件构建，不含私有题库
  world-timeline.html       # 世界史时间轴展板构建产物
private-data/               # OCR、解析 JSONL、结构化导图/时间线、旧 HTML 归档、私有 HTML；禁止提交/公开发布
```

## 常用命令

```bash
# 校验数据并构建公开网站
python3 tools/build.py

# 从归档旧 HTML 重建设计运动时间线 JSON（仅在旧稿更新后需要重跑）
python3 tools/import_legacy_timeline.py

# 从 private-data/*.jsonl、mindmap-trees/*.json 和 design-timeline.json 重建私有题库版
python3 tools/build_private_preview.py

# 文本型 PDF 抽取与题库解析（输出均位于 private-data/）
python3 tools/extract_pdf_text.py /path/to/exam.pdf
python3 tools/parse_shengcai_bank.py <world-extracted.txt...> --subject world
python3 tools/parse_shengcai_bank.py <china-extracted.txt...> --subject china
# 仅当 extracted/ 内全部文本属于同一科目时，才可使用 --all-extracted

# 重建世界史时间轴展板
python3 tools/build_timeline_board.py

# 浏览器语法、控制台和交互自检（使用本机 html skill）
python3 "<html-skill>/scripts/shot.py" dist/index.html --only desktop
```

直接用浏览器打开 `dist/index.html` 即可。学习进度保存在浏览器 `localStorage`，键前缀为 `dhbank`。

可选工具依赖：PDF 文本抽取和页面渲染需要 `PyMuPDF`（`pip install pymupdf`）；扫描页 OCR 另需本机可用的 `mediakit-cli`。核心网站构建只使用 Python 标准库。

## 扩充内容

### 新增艺术史时期或条目

编辑 `data/art-history.json`。每个时期必须包含：

- `id`、`worldPeriodId`、`title`、`range`、`summary`
- `tracks`：固定为 `china` 和 `world` 两条线索
- 每条线索包含 `media`、`movements`、`works`、`designLinks`

`worldPeriodId` 必须能在 `data/world-history.json` 的六时期中找到。

### 新增对照年份

编辑 `data/atlas.json` 的 `compareYears`：

```json
{
  "periodId": "interwar",
  "year": 1919,
  "label": "1919 年",
  "chinaHint": "中国侧说明",
  "worldHint": "世界侧说明"
}
```

负数年份表示公元前。世界视图当前覆盖约公元前 3400 年至 2024 年；中国视图早期边界和数据精度与世界视图不同，不能把两侧视为同一统计口径。

### 新增题目

公开示例题写入 `data/questions.sample.json`。私有 OCR/解析结果使用 JSONL，字段至少包括：

```json
{
  "id": "唯一编号",
  "type": "term|short|essay|fill|choice",
  "subject": "china|world|theory",
  "question": "题干",
  "answerText": "参考答案或解析",
  "chapter": "章节",
  "reviewStatus": "needs_proofread"
}
```

自动解析结果必须保留 `needs_proofread`。`build_private_preview.py` 只在生成私有 HTML 时应用 `ocr_corrections.json`、来源括号清洗、填空空位补示、OCR 坐标间隙定位和短答案分隔符规整，不回写原始 JSONL；答案键粘连、多题未拆分等结构问题标记为 `needs_structural_split`。扫描版填空题若丢失横线但 OCR 片段间保留明显水平间隙，`ocr_blank_repair.py` 仅在左右文本锚点能唯一映射回题干时插入空位；无法可靠定位的记录继续保留 `blank-position-unknown` 校对标记。已知选择题答案键粘连块会由 `source_block_repair.py` 尝试从本地文本抽取页按题号、选项、答案和解析重建；无法完整匹配时保留坏记录并在前端隐藏粘连正文，仍需回原卷处理。

题目来源分三层展示：题内 `examRefs` 是原书收录的院校/年份真题来源；`source_catalog.json` 记录题库底本书目、扫描影印或文本 PDF 形态；`pageStart` 映射为 PDF 物理页，扫描件同时给出 OCR 页编号。导图页显示资料名称、章节顺序、物理页数和结构化状态；私有节点放在 `private-data/mindmap-trees/*.json`，构建时注入为 `window.PRIVATE_MINDMAP_TREES`，不再把 PDF/截图位图注入 HTML。旧版设计运动时间线由 `tools/import_legacy_timeline.py` 从 `private-data/legacy-html/` 归档稿提取到 `private-data/design-timeline.json`，构建时注入为 `window.PRIVATE_DESIGN_TIMELINE`。构建产物和审计 CSV 不展示 `/Users/...` 本机绝对路径；原始资料路径只保留在被 Git 忽略的解析 manifest 中。运行 `python3 tools/audit_ocr_quality.py` 可生成带底本书名和页码的 `private-data/ocr-quality-audit.csv`。

## 地图与版权边界

- 地图通过在线 iframe 和深度链接接入 [江山时序](https://github.com/DeanChensj/jiangshan-map) 及其世界视图分支 [Geeprox/jiangshan-map](https://github.com/Geeprox/jiangshan-map)。
- 当前仓库不复制上游代码、CHGIS 数据、Cliopatria 政权几何、瓦片或其他地理数据。
- 上游代码、CHGIS 派生数据、Cliopatria 数据和 Natural Earth 数据分别适用 GPL-3.0、学术非商用/不得再分发、CC BY 4.0 和公共领域等不同条款；若未来改为离线内嵌或公开发布，必须逐项复核许可证。
- 私有题库、OCR 文本、源 PDF 渲染图和解析 JSONL 只用于个人学习校对，不提交公开 Git 远端，不重新分发商业题库原文。

## 版本记录

- `0.9.12`：中外设计史框架新增公开版「风格时间轴」视图（16 个现代风格节点、彩色光晕圆点与上下交错短标签、年代严格递增校验、色卡与视觉关键词详情），数据置于公开 design-framework.json，不依赖私有题库文件。
- `0.9.11`：艺术史框架新增「时间轴框架」视图（默认），以主干交错时间轴呈现中外艺术先后，支持阶段聚焦、点击节点看人物作品与中外对照切换，原卡片框架保留在「时期明细」。
- `0.9.10`：世界史坐标内页签顺序调整为“时间轴展板 | 坐标内容”。
- `0.9.9`：世界史展板页改为前端直接读取 `world-history.json` 原生渲染，不再用 iframe 嵌入独立 HTML；固定尺寸展板仅用于打印/PDF 导出。
- `0.9.8`：世界史坐标页内增加“坐标内容 / 时间轴展板”切换，展板路由保持侧边栏“世界史坐标”高亮。
- `0.9.7`：世界史坐标页增加展板入口，支持页内预览 `world-timeline.html`，也可新窗口打开并导出 PDF。
- `0.9.6`：修正第二轮全盘体检中的明确内容硬伤：托内特 14 号椅等 19 世纪产品移入工业革命单元，《凯尔经》和《荷拉斯兄弟之誓》等作品回到对应流派，元代绘画改归中古、明初年代缺口补齐，宋代示例题时期改为中古；世界史后四期补入中国脉络，战间期标题覆盖 1914—1945。同步统一题库、地图和页脚标题，压缩理论/导图重复页头，展板屏幕态按视口等比缩放且打印仍固定 1600×900，同步修复移动端统计卡布局。
- `0.9.5`：收口外部 review 发现的前后端与构建工具问题：公开全景副标题按时间线数据可用性生成，自测卡片可切回试卷模式；抽取 manifest 按哈希合并、题库解析按科目区分默认输出，私有构建增加空题库和 dist 输出保护；同步时间轴展板、艺术时间线边界校验和 README 工具说明。
- `0.9.4`：修正公开构建试卷页仍显示“私有解析版 / PRIVATE STUDY COPY”的文案，公开版改为示例试卷标识；补充试卷与资料来源页面截图。
- `0.9.3`：将补充讲义中的设计需求层次、设计范畴、工业设计定义、现代设计教育方法、设计哲学及设计/美术/工程边界合并进既有设计学概论节点，不新增重复条目。
- `0.9.2`：依据《世界现代设计史》补充笔记，在外国设计史最前面新增“工业革命前的欧洲设计与新古典运动”单元，覆盖陶瓷印刷、新古典家具建筑、民间产品和托内特弯木家具，并同步全景阶段索引。
- `0.9.1`：根据框架顺序反馈，将全景长图从等高列改为阶段时序带，补充年代范围、阶段编号和全局单元序号，避免列高不齐造成的顺序误读。
- `0.9.0`：设计史框架新增“全景长图”模式，按五列主线、时间轴、重点流派卡、一句话主线和答题骨架组织；中国史/外国史均可切换，并增加 panorama 单元覆盖校验。
- `0.8.1`：调整艺术本质论表述，以理念/摹仿、表现、审美判断、艺术美、形式符号和社会语境等问题史路径并列呈现；补充柏拉图、亚里士多德、康德、黑格尔中译原典。
- `0.8.0`：新增独立“艺术学概论”模块，按艺术本质与功能、文化系统、门类语言、发展思潮、创作—作品—接受—批评组织；补充王宏建、彭吉象核心教材，并将艺术/设计理论模块改为通用数据校验与渲染结构。
- `0.7.3`：导航与首页入口采用教材常用名“设计学概论”，页面内部保留“设计理论 / 设计学概论”完整标题。
- `0.7.2`：按“学科概念先行、历史材料随后”的复习路径，将设计理论入口移到设计史框架之前；首页快捷入口同步调整。
- `0.7.1`：左侧导航拆分为“总览与导图 / 史论框架 / 地图与题库”，明确知识导图是聚合视图，设计理论与设计史、时间线同属学科框架；私有构建只加载真实题库，不再把 3 道公开示例并入题量。
- `0.7.0`：将“设计理论 / 设计学概论”从设计史结构树中拆为独立数据模块、顶部导航页面和知识导图集合；理论专题通过 `sourceIds` 关联学术书目，构建时校验引用有效性。
- `0.6.13`：扩充“设计学概论 / 设计理论”结构树，按学科本体、方法与用户研究、设计师与批评、中国思想与当代议题分组，并补充设计学核心教材、事理学、设计心理、设计伦理和中国工艺美学书目。
- `0.6.12`：题库长卷滚动时保留左侧导航独立滚动，并提供“返回顶部”悬浮按钮；顶部站名可直接返回总览。
- `0.6.11`：按扫描 OCR 坐标间隙补示填空题丢失的横线，并将空引号、空括号渲染为可见填空位；无法唯一映射的题干保留校对提示。
- `0.6.10`：扫描版填空题支持按 OCR 页文本重建连续题号，拆分“诸匠营”答案后吞入第 3–7 题的题嵌题块。
- `0.6.9`：填空题短答案中被 OCR 误识为冒号的并列分隔符按答案键格式规整为分号，并保留构建修复标记。
- `0.6.8`：OCR 校正规则扩展到选择题选项，并将误识 `1BM` 校正为 `IBM`。
- `0.6.7`：总览首屏改为“时空坐标—世界史语境—艺术/设计专史—题库检验”的递进表述。
- `0.6.6`：题干、答案和解析首次出现“髹”等低频难字时以括号显示拼音，不改动原始题库文本。
- `0.6.5`：按底本连续题号重建填空题块，拆分答案或解析中吞入的后续题目；无法可靠拆分的记录标记为结构待拆分并隐藏粘连正文。
- `0.6.4`：私有构建层识别 OCR 丢失的填空横线，对“还有和”等句式保守补示空位，并在题目上标注需回底本核对。
- `0.6.3`：知识导图新增由艺术史 JSON 生成的结构树；导图页移除未结构化 PDF 队列展示，仅保留可用节点与题库优先级。
- `0.6.2`：将艺术史框架与艺术时间线移至世界史坐标之后，同步调整总览快捷入口顺序。
- `0.6.1`：重整知识导图页，只把已结构化导图作为标签页，按题库章节题量给出提取优先级，并把未处理 PDF 移入底本队列。
- `0.6.0`：新增中外艺术史时间线，支持六时期与中国/世界地区筛选、流派详情和参考来源。
- `0.5.3`：侧边导航将“知识导图”移至“总览”之后、“世界史坐标”之前。
- `0.5.2`：资料来源页增加英文学术著作中译本优先级、版本核验信息、扫描导图重构流程和第三方论文工具边界。
- `0.5.1`：调整史论框架导航顺序，将知识导图移至艺术史框架之后。
- `0.5.0`：合并桌面旧版设计史 HTML，新增原生设计运动时间线、章节/地区筛选和详情笔记；扩充世界现代设计史结构化导图。
- `0.4.0`：知识导图改为原生节点卡片渲染；未结构化 PDF/扫描件只保留索引和待处理状态，不再内嵌位图。
- `0.3.0`：加入知识导图索引、本机 PDF 导图渲染和私有 HTML 内嵌预览（位图方案，已被 `0.4.0` 取代）。
- `0.2.0`：加入艺术史框架、中外同年双图对照、综合导航和私有题库重建。
- `0.1.0`：世界史六时期、设计史框架、公开题库样例、江山时序中国/世界地图入口。
