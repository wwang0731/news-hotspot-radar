# HANDOFF: 新方向「全球新闻热点雷达」

写于 2026-12-06，交给新 Session。读完这一份就能开工，旧的黄金研究在 `archive/gold_case_study/`，需要时再看。

**一句话：** 用 Spark 处理一年的 GDELT 全球新闻做历史基线，再用 streaming 每 15 分钟接入新数据，
在一张可点击的世界热力图上标出"哪些国家、哪些话题正在异常升温"，服务视频创作者选题。

---

## 1. 课程要求（ADSP 32030 Scalable Data，Final Project）

截止：**Fri 2026-12-11 23:59 CT**（Canvas: courses/73379/assignments/911690，2026-12-06 核对过原文）。

交付物三件：
1. GitHub repo 链接：README 写清问题、架构图、如何运行 pipeline。
2. 全部材料的 zip：code、SQL、notebooks、slides、app。数据不用放，README 里写明来源。
3. 约 10 分钟录屏（MP4 或 Zoom）：讲 slides、展示做了什么、跑 demo、以结论收尾。

**任何地方都不能出现 key、password、token、connection string**（repo、zip、slides、录屏）。

评分（200 分）：

| 项 | 分 | 满分标准 |
|---|---|---|
| 1 Business problem | 20 | 具体的问题，**有名字的受众**，为什么重要，好答案会改变什么 |
| 2 Data sources | 20 | 每个来源写明规模或速率、如何获取；满足 big-data rule；难点被点名并处理 |
| 3 EDA | 40 | shape、分布、缺失、离群值；**影响了设计的发现**；清晰的图 |
| 4 Queries | 40 | 复杂且正确的查询（跨源 join、window、聚合、search 或 pipeline stages）；结果和源数据核对；考虑性能 |
| 5 Architecture | 40 | 端到端 pipeline，**至少 3 个课程工具**，各有清楚分工；架构图；选型理由；能从 repo 跑起来 |
| 6 Findings | 40 | 回答问题的结论，可视化（看板或 app）；demo（MCP、app、live pipeline）；录屏覆盖 slides 和 demo |

计入"三个工具"的课程工具：**MongoDB Atlas（含 Atlas Search）、Spark、Kubernetes on GKE、DuckDB、Claude + MongoDB MCP**。
BigQuery 不算（只作为取数入口）。Airflow 课上讲过，但不在这个清单里。

课程特别看重的五点：
- **Scale out**：Spark 分布式处理，并说明为什么一台机器不够。
- **Right store**：文档进 MongoDB Atlas，文件进 DuckDB 或 Parquet，各写一句为什么适合它的访问模式。
- **Search or streaming**：Atlas Search，或者**到达即处理的 streaming feed（原文举例 Spark Structured Streaming）**。
- **AI step**：Claude 经 MongoDB MCP，或模型打分、分类，**输出要被检查**。
- **Ask it twice**：至少一个关键数字用两种方法算出来并一致（例如 SQL 和 MQL）。

教授对 proposal 的反馈（2026-11-14，针对旧黄金题目，方法上仍适用）：
- 在一个月的数据上展示去重和时间对齐确实有效；
- 给出目标变量的类别平衡，让指标有参照。

---

## 2. 新方向（已和用户确认）

- **受众**：视频创作者，带一点记者、编辑的性质。他们的痛点是不知道哪些热点值得追。
- **核心问题**：每天几十万条新闻，**哪些国家、哪些话题正在异常升温**？哪些是"正在升温、还没到顶"，值得现在就做？
- **好答案改变什么**：
  - 创作者能比只看热搜榜更早发现新兴话题；
  - 知道同一事件在哪些地区升温。
- **UI 设想（用户提出）**：
  - 世界地图热力图，颜色 = 该国新闻"过热"程度；
  - 点击某个国家，显示该国正在升温的话题、近期曲线、代表性报道（标题、媒体、链接）。
- **关键设计**：
  - 颜色用**异常程度**，不用总量：相对该国自身过去 60 天基线偏离多少个 sd。否则美国永远最红。
  - 区分"升温中"和"已到顶"：看异常程度的变化速度。
- **不和金融资产挂钩**。黄金只作为 Findings 里一页"外部验证"案例（见第 8 节）。
- **用户偏好**：所有数据处理放在云端，本机内存小，只用浏览器看。

### 建议的评价方式（Findings 需要）
- **验证**：系统标出的异常飙升，能否对上真实事件。参照来源：
  - 维基百科 Current events 或年度大事；
  - 已手工核实的 41 个事件 `archive/gold_case_study/results/shock_events.csv`。

  报告命中率和提前或滞后的时间。
- **对比基线**：
  - 按总报道量排名（热搜榜式）；
  - 异常分数（本项目）。

  看哪个更早、更多地抓到真实事件。
- **发现候选**：
  - 过去一年最大的飙升；
  - 不同话题类型热度的**半衰期**；
  - 同一事件在不同国家的升温顺序；
  - 话题之间的连锁。

---

## 3. 资源检查（2026-12-05/06 实测）

| 资源 | 状态 |
|---|---|
| GCP 免费试用额度 | **剩 $283**（用户在控制台查看），试用约 20 多天后到期（约 2026-12 下旬），够用。**不要升级为付费账户。** |
| BigQuery 免费额度 | 12 月用量 0，本月 1 TB 免费。11 月用了 1.029 TB，超出部分约 $0.2，从 credits 扣 |
| Dry run：近一年 `DATE, DocumentIdentifier, V2Locations` | 54 GB |
| Dry run：近一年 `DATE, DocumentIdentifier, SourceCommonName, V2Themes, V2Locations, V2Tone, Extras` | **226 GB**（推荐：一次导全，`Extras` 里有 `<PAGE_TITLE>` 标题） |
| MongoDB Atlas | 共享或免费档（`hostInfo` 无权限，版本带 `-patch`，大概率 M0，上限 512 MB）；现有 `gold_news` 库约 20 MB |
| GCS `gs://adsp32030-adsp32030/gdelt/` | 约 393 GB，每月约 $8 |
| Dataproc 集群 | 当前 0 个在运行 |
| Chrome 打开 GCP Console | 被 2SV（两步验证）拦截，Claude 无法查看控制台；额度问题需要用户自己看 |

dry run 的时间范围是 `_PARTITIONTIME` 从 2025-12-01 到 2026-12-01。新 Session 可以把结束日期改到当天。

---

## 4. 架构方案

```mermaid
flowchart LR
    subgraph Sources
        BQ[(GDELT GKG<br/>BigQuery public table<br/>近一年, 7 列, 226 GB 扫描)]
        LIVE[GDELT live feed<br/>lastupdate.txt<br/>每 15 分钟一个 GKG 文件]
    end
    subgraph GCP
        GCS[(GCS Parquet)]
        SPARK[Spark on Dataproc<br/>解析地点和主题 · 去重<br/>国家 × 主题 × 天/小时 聚合<br/>60 天基线 z-score]
        VM[小型 VM<br/>poller + Spark Structured Streaming<br/>每 15 分钟增量]
        APP[3D 地球看板<br/>globe.gl 前端 + FastAPI<br/>热力 · 点击详情 · 搜索<br/>见第 12 节]
    end
    subgraph Atlas[MongoDB Atlas]
        MDB[(country_day / country_hour<br/>文档内嵌主题<br/>近 30 天代表文章)]
        SEARCH[Atlas Search<br/>标题全文检索]
    end
    DUCK[(DuckDB over Parquet<br/>历史基线, EDA, ask-twice)]
    CLAUDE[Claude via MongoDB MCP 只读<br/>为热点国家写选题简报]

    BQ -- EXPORT DATA --> GCS --> SPARK
    SPARK --> GCS
    SPARK --> MDB
    GCS --> DUCK
    LIVE --> VM --> MDB
    MDB --> SEARCH --> APP
    DUCK --> APP
    MDB <--> CLAUDE
```

这是 batch + streaming 的 **Lambda architecture**：
- 历史部分由 Spark 一次回填；
- 新数据由 streaming 持续追加；
- 两部分用同一套解析和聚合规则。

### 待新 Session 开头和用户确认的一处改动

用户选择了"方案 A：Airflow 装在一台小型云 VM 上"，并说过"有更好的推荐也可以"。核对课程原文后，**我建议主干改用 Spark Structured Streaming**，理由：
- 课程原文两次点名它作为 streaming 的例子；
- Spark 是计分工具，Airflow 不是；
- 旧项目里已有可用的骨架：
  - `archive/gold_case_study/streaming/gdelt_poller.py`：读 `lastupdate.txt`，下载并解压到 `landing/`；
  - `archive/gold_case_study/streaming/stream_news.py`：Structured Streaming 监视 `landing/`。

部署仍然是方案 A 的形态：一台小 VM，例如 e2-standard-2，约 $1.6/天；poller 加 streaming job 常驻，看板也放在这台 VM 上。

Airflow 可作为可选的编排层，比如每小时把 15 分钟数据 rollup 成小时级、每天重算基线。时间紧就不做。
**Cloud Composer（托管 Airflow）不要用**，每月几百美元，会烧光 credits。

### 每个工具的分工（README 要写）

| 工具 | 职责 | 为什么 |
|---|---|---|
| Spark on Dataproc | 一年 GKG 的解析、去重、国家 × 主题聚合、基线 | 原始数据几百 GB，单机放不下，需要 scale out |
| Spark Structured Streaming | 每 15 分钟新文件到达即处理 | 和批处理用同一套规则；课程点名 |
| DuckDB + Parquet | 历史聚合表、EDA、ask-twice 的 SQL 一侧 | 列式数值，分析型 SQL，无需服务器 |
| MongoDB Atlas + Atlas Search | 看板读取的近期数据；文章文档；标题全文检索 | 每个国家一天一个文档、内嵌主题，正好对应"点击一个国家"的访问模式 |
| Claude + MongoDB MCP | AI step：读热点国家的标题，生成选题简报和事件归因 | 输出要和人工核对（见第 6 节） |

---

## 5. 数据设计

### 要导出的 GKG 列
`DATE, DocumentIdentifier, SourceCommonName, V2Themes, V2Locations, V2Tone, Extras`，近一年，按月导到新文件夹，例如 `gs://adsp32030-adsp32030/gdelt/radar/month=YYYY-MM/`。

`scripts/export_months.sh` 可以直接复用：用环境变量 `COLS=...` 和 `BUCKET=...` 指定列和目标，按月导出、已导过的月份跳过。

### 解析要点（也就是 Data challenges，写进 README）
- `V2Locations`：分号分隔的多个地点，每个形如 `type#name#countrycode#adm1#adm2#lat#long#featureid#offset`。
  - **国家代码是 FIPS 10-4，不是 ISO**：做 Plotly 地图要映射到 ISO-3。这是一个必须处理的难点，例如 `UK`、`GM`、`CH` 和 ISO 不同。
  - 一篇文章可能提到多个国家：要决定每篇文章计入每个国家各一次，还是只取首个或主要地点。
- `Extras` 里的 `<PAGE_TITLE>...</PAGE_TITLE>` 是标题，可能缺失或带日期前缀。旧项目里清理过前导日期数字。
- `V2Themes`：几千个原始主题，要归并成 15–25 个大类，例如冲突、选举、灾害、科技、经济、健康、气候。
- **转载去重**（旧项目验证过）：同一天且 7 个 tone 数值完全相同、词数 ≥100 的视为转载。一个月里 15.8% 是副本。代码在 `archive/gold_case_study/spark/gkg_clean.py`。
- 新项目**不需要**"收盘后对齐到下一交易日"，按 UTC 小时或天聚合即可。
- 规模参考：
  - 2024-03 一个月 1,188 万篇；
  - 现在一个 15 分钟文件约 1,300 篇，解压约 18 MB、zip 约 6 MB。样本在 `data/gdelt_sample/`。

### 颗粒度分层（控制数据量）

| 范围 | 颗粒度 | 存在哪 |
|---|---|---|
| 最近 24 小时 | 国家 × 主题 × 15 分钟 | streaming 输出 → MongoDB |
| 最近 7–30 天 | 国家 × 小时，文档内嵌主题计数 | MongoDB `country_hour` |
| 近一年 | 国家 × 天，文档内嵌主题计数 | Parquet/DuckDB 全量；MongoDB `country_day` |
| 文章 | 每国每天前 N 条（例如按转载数或媒体数排前 20），只留近 30 天 | MongoDB `articles` + Atlas Search |

M0 上限 512 MB，所以每个国家每天一个文档、主题内嵌，约 200 × 365 ≈ 7.3 万个文档，很小；文章只留近 30 天。
建议新建数据库，比如 `news_radar`，不动 `gold_news`。

### 异常分数
`z = (share_t − 过去 60 天均值) / 过去 60 天 sd`，窗口截止到前一期，不含当期。
- `share` = 该国该主题文章 / 该国全部文章，或者全球全部文章。两种口径要在 EDA 里比较后选定。
- 旧项目把 z 截断在 10；超过 2 sd 视为 spike。实现参考 `archive/gold_case_study/scripts/theme_analysis.py`。
- 小国样本少、sd 不稳，需要设置最低文章数门槛。这也是一个 EDA 发现点。

---

## 6. 满足 rubric 的具体做法

- **EDA**：
  - 每天、每小时文章量，周末效应；
  - 国家分布（长尾，美国占比）；
  - 缺失地点、缺失标题的比例；
  - 转载比例；
  - 异常分数的分布和离群值；
  - 写明哪些发现改变了设计，例如必须用异常分数而不是总量。
- **Queries**：
  - Spark 的 explode + join（地点 × 主题）和 window（60 天基线）；
  - MongoDB aggregation pipeline；
  - Atlas Search；
  - DuckDB 的 window 查询；
  - 和源数据核对：抽一个 15 分钟文件手算；
  - 性能：列裁剪、分区、各步耗时。
- **Ask it twice**：同一个数字（例如某周各国文章数前 10）分别用 DuckDB SQL 和 MongoDB MQL 计算。旧实现可参考 `archive/gold_case_study/scripts/ask_twice.py`。
- **AI step**：Claude 经 MCP 读取热点国家当天标题，输出"发生了什么、值得做什么选题"。随机抽 N 条人工核对，报告准确率。
  - 旧的 200 条标题打分脚本 `archive/gold_case_study/scripts/ai_tone_check.py` 可参考，但没有完成。
- **Demo**：
  - 看板（地图、点击、搜索）；
  - streaming 运行中，数据在增加；
  - Claude MCP 问答。

---

## 7. 可复用资产与路径

主目录（新项目）：
- `scripts/export_months.sh`：BigQuery → GCS 按月导出，可用 `COLS`、`BUCKET` 参数化。
- `scripts/check_mongo.py`：检查 `.env` 里的 Atlas 连接，不打印连接串。
- `scripts/mongodb_mcp.sh` + `.mcp.json`：MongoDB MCP server，**只读**，连接串从 `.env` 读。
- `scripts/inspect_gkg.py`、`scripts/readable_view.py`：查看 GKG 列。
- `data/gdelt_sample/`：一个 15 分钟的 GKG 和 events 样本。
- `.env`（git-ignored，含 `MONGODB_URI`，**永远不要打印**）；`.env.example`；`requirements.txt`；`.venv/`（Python 3.12）。
- `proposal/`：原 proposal（旧题目）。

`archive/gold_case_study/`（旧黄金项目，结构原样保留，脚本仍可在该目录下运行）：
- `spark/gkg_clean.py`：解析、去重、funnel 的 Spark 实现，新 Spark job 的模板。
- `scripts/run_full.sh`：Dataproc 建集群（1 master + 3 workers，n2-standard-4，空闲 30 分钟自动删除）、按年提交 job 的模板。
- `streaming/`：poller + Structured Streaming 骨架。
- `app/app.py`：旧 Streamlit 看板。
- `scripts/load_mongo.py`、`ask_twice.py`：MongoDB 加载和 ask-twice 的模板。
- `README.md`、`PLAN.md`：旧项目完整记录，含 Session log。
- `results/`、`research/`、`data/`：旧结果和数据。

GCS 现有文件夹（`gs://adsp32030-adsp32030/gdelt/`）：
- `gkg5/`：**全量**新闻 5 列（DATE、来源、URL、主题、tone），2021-01 到 2026-10，317 GB，**没有地点列**。
- `clean/`、`themes/`、`entities/`、`entity_daily/`、`top_articles/`、`shock_articles/`、`test_v1_2024-03/`、`code/`：旧项目产物。
- **全部未删除。** 删除需用户确认。`gkg5/` 可在新导出完成后再问用户是否删除。

GCP：project `adsp32030`，region `us-central1`。
- 默认 compute service account 只在两个 Dataproc staging/temp bucket 上有 `storage.objectAdmin`（用户批准过的唯一 IAM 改动）。
- vCPU 配额 32。

---

## 8. 旧项目可以带过来的结论（Findings 里放一页"外部验证"）

- 新闻关注度预测的是**波动**，不是**方向**。旧的结论是新闻对次日 GLD 方向的样本外 AUC 没有增益。
- 41 个黄金大涨大跌日里，36 个能对上真实事件（`archive/gold_case_study/results/shock_events.csv`）。
- 自然实验：
  - FOMC 14:00 那一小时金价波动是平时的 5.2 倍（p = 4.5e-08）；
  - 周末或收盘后发生的事件，开盘第一段波动 1.14% vs 平时 0.59%（p = 0.003），方向 6/6 一致。
- 汇总在 `archive/gold_case_study/results/causal_evidence.md`。

这些可以用来说明"异常升温的新闻对应真实世界的可观测冲击"。

---

## 9. 约束（必须遵守）

- 任何地方都不出现密钥或连接串。`.env` 只在本地且 git-ignored，不要 cat 或打印它。
- 不升级 GCP 付费账户；只用 credits 和免费额度。
- MongoDB MCP 保持 `--readOnly`。
- Claude 不输入密码、不处理凭据。
- **启动云任务（BigQuery 导出、Dataproc、VM）和删除任何数据前，先征得用户同意。**
- 用完就关：Dataproc 设置空闲自动删除；VM 在录屏后停掉。
- 沟通：中文叙述，技术术语用英文。job 不要译成"作业"。用户常用手机 Remote Control，文件用 SendUserFile 发送。
- 用户是经济学背景，这次刻意转向大数据工程。**不要再扩展经济学或因果分析。**
- **每一步运行都要留证据**：计量数据和截图，按第 11 节执行。不要等到最后补。

---

## 10. 时间计划（2026-12-06 至 12-11）

| 日期 | 任务 |
|---|---|
| 12-06 | 和用户确认 streaming 方案；导出近一年 7 列（226 GB）；写新的 Spark job：地点解析、FIPS → ISO、主题归并、去重、国家 × 主题 × 天/小时、60 天 z-score；先在本地样本上验证 |
| 12-07 | Dataproc 跑一年；结果进 Parquet/DuckDB 和 MongoDB；建 Atlas Search 索引；EDA |
| 12-08 | 建 VM：poller + Structured Streaming → MongoDB；FastAPI 数据接口；3D 地球看板（第 12 节），先做功能再做视觉 |
| 12-09 | AI step（Claude MCP 选题简报 + 核对）；ask-twice；对照真实事件验证；Findings 图 |
| 12-10 | README（架构图、运行方法、数据来源）；slides；新建 GitHub repo（目前项目**还不是 git 仓库**）；zip |
| 12-11 | 用户录屏，约 10 分钟；提交；之后停 VM，问用户是否删除 GCS 数据 |

录屏结构建议：

| 部分 | 时长 |
|---|---|
| 问题与受众 | 1 分钟 |
| 数据与难点 | 1.5 分钟 |
| 架构 | 2 分钟 |
| EDA 与查询 | 2 分钟 |
| 看板 + streaming + MCP demo | 2.5 分钟 |
| 结论 | 1 分钟 |

---

## 11. 计量与截图规范（用户要求：一边运行一边留证据，供 PPT 使用）

原则：**每运行一步，就同时记录数字和截图**，不要等到最后补。所有证据放在 `evidence/` 目录：

```
evidence/
  metrics/run_log.csv          每一步一行的计量账本（自动写入）
  metrics/streaming_progress.jsonl   Structured Streaming 每个 micro-batch 的进度
  metrics/summary.md           汇总成 "By the numbers" 一页（最后生成）
  screenshots/                 PNG 截图，命名见下
  SCREENSHOTS.md               截图清单：文件名、对应 PPT 章节、说明、证明了哪个数字
```

### 11.1 计量工具（新 Session 先写 `scripts/metrics.py`）

一个小模块，提供 `log_step(stage, tool, **fields)`，往 `run_log.csv` 追加一行。所有 pipeline 脚本都调用它。

字段：
- `ts_utc, stage, tool, job_id`
- `input_bytes, output_bytes, rows_in, rows_out`
- `duration_s, vcpu_hours, est_cost_usd, notes`

各工具的数字从哪里取：

| 工具 | 记录什么 | 取数方式 |
|---|---|---|
| BigQuery | 每次导出的扫描量、计费量、耗时、slot 时间 | `region-us.INFORMATION_SCHEMA.JOBS_BY_PROJECT`（`total_bytes_processed`、`total_bytes_billed`、`total_slot_ms`）；按 on-demand 公开价换算"如果不在免费额度内要花多少" |
| GCS | 每个文件夹大小、文件数 | `gcloud storage du -s` |
| Dataproc / Spark | 集群配置、每个 job 的开始和结束时间、vCPU-hours、输入输出行数、funnel（每步剩多少行） | `gcloud dataproc jobs describe`；job 内用 `df.count()` 写 funnel；成本 = vCPU-hours × 公开单价（Compute + Dataproc 附加费） |
| Structured Streaming | 每批 `numInputRows`、`inputRowsPerSecond`、`processedRowsPerSecond`、`batchDuration`；端到端延迟：GDELT 发布时间 → 写入 MongoDB 时间 | `query.lastProgress`，写进 `streaming_progress.jsonl` |
| MongoDB Atlas | 各 collection 文档数、数据和索引大小；关键查询的 `explain("executionStats")`（扫描文档数、耗时）；Atlas Search 查询耗时 | `dbStats`、`collStats`、`explain` |
| DuckDB | 关键查询耗时、`EXPLAIN ANALYZE` 输出 | Python 计时 + `EXPLAIN ANALYZE` |
| VM | 机型、运行小时数、成本 | `gcloud compute instances describe` + 运行时长 |
| 总成本 | credits 起点 $283（2026-12-06）→ 终点；分项估算合计 | 账本汇总 + **用户在 Billing 页面截图**（Console 有 2SV，Claude 进不去） |

最终 `summary.md` 要能直接做成一页 "By the numbers"。内容包括：
- 扫描和处理的原始数据量（GB）、文章数；
- 去重后剩余量；
- 覆盖国家数、主题数；
- Spark 总 vCPU-hours 和 job 耗时；
- streaming 已处理的批次数和端到端延迟；
- MongoDB 大小；
- 关键查询耗时；
- **总花费（$）及占 credits 的比例**。

### 11.2 截图标准

清晰度：
- PNG，不用 JPEG。浏览器缩放 100%，窗口约 1600×900 或 1920×1080。
- Mac Retina 屏幕会自动输出 2 倍分辨率。
- 截图放进 16:9 的 PPT 后，正文文字要能看清（截图里字号约 ≥14px）。看不清就局部放大重截，不要缩小整页。
- 只截相关区域，去掉书签栏、无关标签页和通知。同一类页面风格一致：都用浅色或都用深色主题。

隐私：
- 截图前遮挡或裁掉以下内容：
  - 邮箱；
  - Atlas 连接串、IP 白名单；
  - API key；
  - Billing account ID。
- **含连接串的页面一律不截。**

命名：`NN_章节_工具_内容.png`，例如 `05_arch_dataproc_jobs.png`。每张图同时在 `SCREENSHOTS.md` 里登记一行：
- 文件名；
- PPT 章节；
- 一句说明；
- 它证明的数字。

截图方式：
- **自己的页面**（看板、Spark UI 通过 SSH 隧道打开、本地报告）：用 Playwright 无头浏览器截图，`device_scale_factor=2`，清晰且可重复。
- **需要登录的控制台**（GCP Console、Atlas）：在 Chrome 里打开后，用 macOS `screencapture -R x,y,w,h` 截取指定区域（终端需要屏幕录制权限）。
  - GCP Console 被 2SV 拦截，Claude 进不去，这类截图由用户手动截。Claude 负责列出要截哪一页、截哪个区域。
- **终端输出**：尽量转成表格放进 PPT；必须截终端时，把字体调大。
- **Claude 生成的分析图**（matplotlib 等）：`dpi=200`、16:9（12×6.75 英寸）、字号 ≥14，同时存 PNG 和 SVG，全部图统一配色。

### 11.3 必截清单（按 PPT 章节）

| # | 章节 | 截什么 | 谁截 |
|---|---|---|---|
| 01 | Data | GDELT `lastupdate.txt` 页面，说明每 15 分钟更新 | Claude |
| 02 | Data | BigQuery 导出 job 详情：扫描字节数 | 用户（Console） |
| 03 | Data | GCS bucket 文件夹列表和大小 | 用户（Console），或 Claude 用 CLI 输出做表 |
| 04 | Architecture | 架构图（Mermaid 渲染成高清 PNG） | Claude |
| 05 | Architecture | Dataproc 集群配置页：节点数、机型 | 用户 |
| 06 | Architecture | Dataproc job 列表：全部 Succeeded，带耗时 | 用户 |
| 07 | Queries | Spark UI：主 job 的 DAG 和 stages。建集群时加 `--enable-component-gateway` | 用户或 Claude |
| 08 | Architecture | Spark UI 的 Structured Streaming 标签页：输入速率和处理速率曲线 | Claude（SSH 隧道） |
| 09 | Architecture | VM 实例页：机型、运行中 | 用户 |
| 10 | Architecture | Atlas 集群概览：存储用量 | 用户或 Claude |
| 11 | Data | Atlas 的 collection 视图：一个示例文档，内嵌主题 | 用户或 Claude |
| 12 | Queries | Atlas Search 索引页，加一次搜索的结果 | 用户或 Claude |
| 13 | Queries | MongoDB aggregation pipeline 和结果，加 `explain` 的耗时 | Claude |
| 14 | Queries | DuckDB 关键查询和 `EXPLAIN ANALYZE` | Claude |
| 15 | Queries | Ask-twice：SQL 与 MQL 结果一致 | Claude |
| 16 | EDA | EDA 图：文章量、国家长尾、缺失率、转载率、异常分数分布 | Claude |
| 17 | Findings | 看板首页：3D 地球热力全景 | Claude |
| 18 | Findings | 看板点击国家后的详情面板 | Claude |
| 19 | Findings | 看板搜索结果 | Claude |
| 20 | Findings | streaming 的前后对比：同一视图隔 30–60 分钟，数据更新了 | Claude |
| 21 | Findings | Claude 经 MCP 生成选题简报的对话截图 | Claude 或用户 |
| 22 | Findings | 异常飙升与真实事件对照的图 | Claude |
| 23 | Cost | GCP Billing 页面：credits 剩余和本项目花费 | 用户 |
| 24 | Cost | "By the numbers" 汇总表 | Claude |

---

## 12. 看板 UI 设想：3D 地球（用户初步想法，还没完全定型）

用户的设想：
- **全屏、有 3D 动画感的立体地球**。地球很大，占满屏幕，一屏只看到约 30% 的球面。
- 拖动可以转到地球其他部分。
- 球面上是**连续、均匀分布的热力层**：当前时间段某块地区新闻越"热"（异常），颜色越深。

### 建议的技术选型
- **前端：[globe.gl](https://globe.gl)**（基于 three.js，可以从 CDN 引入）。原生支持：
  - 拖动旋转和缩放；
  - 空闲时自动旋转；
  - 热力层（`heatmapsData`）或六边形柱（`hexBinPointsData`）；
  - 国家多边形着色；
  - 点击事件。

  大致实现：
  - 把相机拉近，`pointOfView` 的 altitude 调小，就能做到"地球占满屏幕、只看到一部分"；
  - 背景用星空或深色。
- **后端：FastAPI**，和 streaming 放在同一台 VM 上，同时托管前端静态页。浏览器**只调用 API，永远拿不到 MongoDB 连接串**。接口：
  - `GET /api/heat?window=24h`：热力点或格子；
  - `GET /api/country/{iso3}`：升温主题、曲线、代表文章；
  - `GET /api/search?q=`：走 Atlas Search。
- **备选**：时间来不及就用 Streamlit + pydeck 的 `GlobeView`，或者 Plotly 的 orthographic 投影。功能一样，视觉差一些。

### 交互和视觉
- 首屏地球缓慢自转，鼠标按下即停止。
- 热力颜色用单色渐变（浅 → 深），按异常分数映射，而不是按报道量。
- 异常最高的几个地点加"脉冲光圈"（globe.gl 的 `ringsData`）。
- 顶部有时间窗口切换：最近 1 小时、24 小时、7 天。
- 点击某个地区，右侧滑出面板，内容包括：
  - 正在升温的主题排行；
  - 近 7–30 天的曲线；
  - 代表报道：标题、媒体、链接；
  - Claude 生成的一句选题建议。
- 顶部一个搜索框：输入关键词，地球上只显示这个话题的热力。

### 对数据设计的影响
"连续均匀的热力"需要**地理格子**，不能只用国家：
- 用 `V2Locations` 里的经纬度，把文章落到格子上：1° 网格，或 H3 六边形，分辨率 2–3；
- 存"格子 × 小时"的计数和异常分数；
- 国家级聚合仍然保留，供点击详情使用。

格子数量要控制，只存有报道的格子，避免超过 Atlas M0 的 512 MB。

### 节奏
先把数据接口和一个能用的基础地球做出来（功能优先），再在 12-09 之后打磨视觉。UI 细节用户可能会继续调整：**动手做视觉之前，先给用户一个静态样稿确认。**
