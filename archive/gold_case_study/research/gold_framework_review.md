# 黄金分析框架：机构与学术文献综述

> 编写日期：2026-12-05。用途：为基于 GDELT 新闻 + GLD 价格的黄金研究报告提供结构参考和补充实验思路。
> 说明：所有数字都来自下文标注的来源。如果某条信息只来自新闻转述或摘要，会在文中写明。卖方的目标价在 2025-2026 年间修订过多次，各家媒体的报道也互相矛盾，所以本文只用它们来说明"他们怎么论证"，不把它们当作结论。
> 第 6 节的内容是研究证据综述，**不构成投资建议**。

---

## 1. 总结：关键启发

1. **好报告都把价格拆成"驱动因子贡献"，不停留在"相关性"。** WGC 的 GRAM（Gold Return Attribution Model）用回归把每月或每周的黄金回报拆成四类贡献：经济扩张、风险与不确定性、机会成本（利率和美元）、动量/持仓，再加一个残差。2025 年约 61% 的涨幅里，四类模型因子大致各贡献 9-12 个百分点，另有约 20 个百分点落在"其他"里（主要被归因为央行购金）。**你的项目最自然的升级方向，是先做一个"宏观因子版 GRAM"，再看 GDELT 新闻能否解释它的残差。** 这比直接预测次日涨跌方向有意义得多。
2. **2022 年以后，"实际利率解释黄金"的范式失效了，这是当前最核心的研究问题。** RBC 统计的金价与 10Y TIPS 的 R² 从 2005-2021 年的 84% 掉到 2022-2023 年的 3%。ECB 指出，实际利率与金价原有的负相关已经被"翻转"。主流解释是央行购金和地缘/制裁风险（IMF、Fed IFDP、WGC 央行调查）。你观察到"驱动从 Fed 转向关税"，正好可以放进这个 regime change 框架里检验。
3. **卖方的核心工具是"流量模型"（flows → price）。** J.P. Morgan 的说法是：每季投资者加央行的净需求约 350 吨才能让金价持平，每多 100 吨约对应季度 +2%，这个关系能解释约 70% 的季度价格变动。Goldman 的说法是："conviction buyers"（央行、ETF、投机者）每 100 吨净买入对应约 1.7% 的涨幅（后来的报告给出约 2.4%）。Goldman 还用伦敦 OTC/托管数据做央行购金的 nowcast。**加入 ETF 持仓变化（GLD shares outstanding / tonnes）和 CFTC 持仓，是你的项目性价比最高的补充。**
4. **地缘风险的效应区分 "threats" 和 "acts"，而且依赖金融条件。** Baur & Smales (2020) 发现贵金属主要对"威胁"作出反应。BIS WP 1380（Guerra & Zelpo, 2026）发现地缘冲击只有在金融条件宽松时才显著推高金价：威胁的效应立即出现（约 +0.6%），事件的效应在约 6 个月达到峰值（约 +1.0%）。这对你的 shock-day 发现很有启发：**新闻效应应当用 local projection / 事件研究看多期累计响应，并按 regime 分组，不能只看次日。**
5. **新闻文本更适合解释波动率，而不是方向。** Smales (2015) 发现负面新闻对黄金期货波动率的冲击大于正面新闻。Gupta 等 (2024) 用一个世纪的数据发现国别 GPR 有助于预测黄金波动率。你的 AUC≈0.5 其实和文献一致。**把目标变量从方向换成 realized volatility 或极端日概率，更可能得到正结果。**
6. **"深度"来自情景和估值，不来自更多描述。** WGC Outlook 2026 把宏观共识和三个情景映射到金价区间（-20% 到 +30%）。SSGA 给 base/bull/bear 情景加概率（50/30/20）。Erb & Harvey 用"实际金价相对历史均值"做估值锚，并指出历史上金价在历史新高之后的多年回报偏低。Man Group 则用"金价/开采成本"、金/油比、金/银比判断估值是否极端。
7. **对长期分批买入：** 以美股为对象的研究显示，即使拥有完美预知，"等回调再买"在 70% 以上的 40 年窗口里也跑输按月定投（Of Dollars and Data）。Estrada（IESE）用 155 年美国数据也没有发现 buy-the-dip 能带来更好的风险调整收益。没有找到专门针对黄金的同类严谨研究，所以**你可以自己用 GLD 做这个回测，作为报告里的一节**（见第 5 节实验 E7）。这只是研究，不是投资建议。

---

## 2. 机构的分析框架

### 2.1 World Gold Council (WGC)：最完整的"框架供应商"

WGC 有三个互补的工具：GRAM 做事后归因，Gold Valuation Framework / Qaurum 做供需均衡和情景，Gold Demand Trends 和央行调查提供流量数据。

**(a) GRAM（Gold Return Attribution Model）**
- 核心：对黄金周度或月度回报做多元回归，把驱动因子分成 economic expansion、risk & uncertainty、opportunity cost（FX 和利率两部分）、momentum & trends 几组，用来量化每组对某段回报的贡献。WGC 说明，它可以识别现有驱动因子"do not fully explain gold's returns"的时期，即残差大的时期，这往往对应一次性事件或新的驱动因素。
- 估计窗口：Outlook 2026 里写的是"五年估计期"的月度回归；更早的 Outlook 2022 写的是 2007-02 到 2021-12。
- 具体变量和系数在需要登录的方法论文档里，**我没有读到完整设定**。
- 2025 年的归因（来自 Outlook 2026）：总回报约 61%，其中风险与不确定性约 12pp（地缘约 8pp），机会成本约 10pp（主要是美元走弱，约 8pp），经济扩张约 10pp，动量/持仓约 9pp，"其他"约 20pp。WGC 形容这一年四类因子"unusually balanced"。
- 来源：https://www.gold.org/goldhub/tools/gold-return-attribution-model （已读页面，方法细节需登录）

**(b) Gold Valuation Framework (GVF) / Qaurum**
- 核心理念：黄金没有现金流，不能用 DCF 估值，所以用供需相互作用来解释价格。需求分为 jewellery、technology、investment、central banks 几个部分，各自由宏观变量驱动。宏观情景由 Oxford Economics 提供，用户可以选择或自定义情景，工具输出隐含的金价回报。
- 与简单模型的比较（WGC 2021 年的文章 "Evaluating Qaurum: why simple isn't always best"）：简单模型只用 10Y TIPS 和广义贸易加权美元。在年度数据、1989-2020 样本上，Qaurum 的样本内 R² 约 59%，简单模型从 47% 降到 36%；样本外方向准确率和 RMSE 也是 Qaurum 更好。文章同时承认局限：年度数据、观测少、驱动因子有限。另外两点很有用：金价对 TIPS 的敏感度在 2008 年末之后大约上升了六倍；用水平值建模有 spurious regression 风险，用差分建模则误差会累积。
- 2010 年以来约 58% 的黄金需求来自非投资用途；超过三分之二的年度投资需求来自欧美以外。这提醒我们：**只看美国宏观变量（Fed、TIPS）天然会漏掉很大一部分驱动。**
- 来源：https://gold.org/goldhub/research/qaurum-vs-us-real-rates-and-dollar-model （已读）；https://www.gold.org/goldhub/portfolio-tools/gold-valuation-framework （只看到搜索摘要）

**(c) Gold Outlook 2026（2025-12-04 发布）：报告结构的范本**
- 章节顺序：引言 → 2025 年的上涨及驱动（地缘、美元、央行和投资需求）→ 用 GRAM 归因 2025 年回报（Chart 3、Table 1：2023-2025 年各因子贡献）→ 2026 年的不确定性与尾部风险（Chart 4：S&P 500 的峰度和偏度）→ 用 GVF 把宏观共识映射到金价（基准情景）→ 三个情景 → wildcards（央行需求、印度黄金抵押贷款与回收供给）→ 结论。
- 情景表（以 2025 年 11 月 LBMA PM 均价为基准，WGC 强调这是"hypothetical illustrations"，不是预测）：

| 情景 | 金价 | 关键假设 |
|---|---|---|
| 宏观共识 | -5% 至 +5% | GDP 2.7-2.8%，Fed 降息约 75bp，美元小幅走强 |
| Shallow slip | +5% 至 +15% | 降息约 120bp，10Y 下行 30-40bp，risk-off |
| Doom loop | +15% 至 +30% | 降息约 175bp，10Y 下行超过 100bp，美元走弱，避险 |
| Reflation return | -5% 至 -20% | Fed 按兵不动或加息 25-50bp，10Y 上行，美元走强，risk-on |

- 图表：资产 YTD 回报对比、GRAM 月度贡献堆叠柱状图、尾部风险、美元 REER 与 10Y TIPS、全球 ETF 持仓和流量、EM/DM 储备中黄金的占比、央行实际购金量与估计量（2025 年估计 750-900 吨）、印度黄金贷款与回收量。
- 来源：https://www.gold.org/goldhub/research/gold-outlook-2026 （已读）

**(d) Gold Demand Trends（季度）**：按 jewellery / technology / investment（bar & coin、ETF）/ central banks / supply（mine、recycling）分项统计。Q3 2026 版（2026-11-03）的展望说：全年投资需求增量预测从约 +400 吨下调到约 +200 吨；央行全年购金预计至少与 2025 年持平，"购买看起来对价格敏感"，可以提供支撑但不是硬底；回收量偏低。来源：https://www.gold.org/goldhub/research/gold-demand-trends/gold-demand-trends-q3-2026/outlook （已读）

**(e) 央行黄金储备调查 2026（2026-06-16 发布）**：89% 的受访央行预计全球官方黄金储备会在未来 12 个月上升；创纪录的 45% 表示本行会增持；74% 预计美元在全球储备中的份额会在 5 年内下降；计划增持的 34 家中有 31 家以分散化为理由；样本约 74-76 家央行，调查时间为 2026 年 2-5 月。来源：WGC 新闻稿与 Kitco 转述（**只读到二手报道，未打开原报告**）：https://www.kitco.com/news/article/2026-06-16/record-45-central-banks-plan-increase-gold-holdings-wgc-survey-finds

### 2.2 Goldman Sachs：流量模型加央行 nowcast

- 核心观点：金价主要由"conviction buyers"（央行、ETF、投机者）的净买入决定。早期报告称这类流量能解释约 70% 的月度价格变动，每 100 吨净买入约对应 +1.7%；后来的报告给出 100 吨实物需求至少对应 +2.4%。（**两个数字都来自 Kitco、Yahoo 等转述，原报告需付费，我没有读到原文。**）
- 央行 nowcast：用伦敦 OTC 流向各国本国金库或第三方托管机构的数据，估计官方未披露的购买。2026-05 有报道说，Goldman 因为原 nowcast 自 2025-08 起"系统性低估"而修订了模型。2026-09 的报告估计 7 月央行购金约 44 吨（2022 年前的月均约 17 吨），其中中国约 35 吨，接近其官方披露数的两倍。
- ETF 模块：西方 ETF 持仓对 Fed 政策利率敏感。基准情景假设 2026 年降息 50bp，ETF 流入约贡献每盎司 120 美元。如果 Fed 加息，利率敏感的 ETF 持有者会卖出。
- 期权/做市商对冲：2026-09 的报告提到看涨期权持仓偏高，做市商的 delta 对冲会放大金价的涨跌。
- 情景：2026-09 的报告给出 2026 年底基准 4,900 美元/盎司，Fed 加息情景下约 4,440 美元。（2026-01 曾上调到 5,400 美元，之后的报道又回到 4,900 美元，修订顺序在不同媒体中说法不一。）
- 来源：https://www.kitco.com/news/article/2026-09-23/gold-price-will-hit-4900oz-2026-strong-sovereign-demand-china-buys-75-more （已读，二手）；https://goldmansachs.com/insights/articles/gold-forecast-to-rise-by-the-middle-of-2026 （403，未能读取）

### 2.3 J.P. Morgan：季度净需求阈值模型

- 核心模型：把投资者需求加央行需求的季度净吨数，与金价的季度环比变动做回归。报道称这个关系可以解释约 70% 的季度价格变化；需求约 350 吨/季度时金价大致持平，每多 100 吨约对应季度 +2%。（Kitco 2025-12-22 的报道，引用 Gregory Shearer 和 Natasha Kaneva。）
- 2026 年的假设：投资加央行需求约 585 吨/季，其中央行约 190 吨/季（全年约 755 吨）、金条金币约 330 吨/季，ETF 和期货全年约 275 吨。目标价在 2025-12 是 Q4 2026 均价 5,055 美元，2026-02 上调到年底 6,300 美元。
- 启发：这是"把需求表格变成价格"的最简洁桥梁，你可以用 WGC 的季度数据复现一个粗糙版本。
- 来源：https://www.kitco.com/news/article/2025-12-22/jp-morgan-sees-gold-5055-q4-2026-china-and-cryptosphere-add-new-demand （已读，二手）

### 2.4 UBS（Wealth Management CIO）

- 论证框架：结构性支撑（央行购金、亚洲珠宝需求、高政府债务、去美元化分散化），加上周期性逆风或顺风（实际利率、美元、ETF 和期货流量）。2026-05 把年底目标从 5,900 下调到 5,500 美元，理由是美债收益率高、美元强，"Markets are rediscovering the concept of opportunity cost"。报告还指出，历史上战争带来的涨幅在紧张局势缓和后往往会回吐（俄乌、海湾战争、伊拉克战争）。配置建议是：喜欢黄金的投资者可以配置到个位数中段的比例。
- 启发：UBS 关于"战争溢价会回吐"的观察，可以直接用你的 shock-day 数据检验（冲突驱动的大涨之后 20 或 60 日是否回落）。
- 来源：https://www.kitco.com/news/article/2026-05-27/ubs-lowers-2026-gold-price-forecast-5500oz-markets-are-rediscovering （已读，二手）

### 2.5 Bank of America（Michael Widmer 团队）

- 论证：黄金投资（实物加纸黄金）占全球股债市场的比例已超过 5%（两年前约 2.8%）；投资需求只需再增长 14%，就能推动金价到 5,000 美元，到 6,000 美元则需要约 28%。驱动因素包括财政赤字、债务、Fed 转鸽、通胀约 3%。2026-01 又提出春季到 6,000 美元的看法。
- 启发：这是一种"配置占比"视角，即黄金在全球金融资产中的份额，类似 Erb & Harvey 讲的 financialization。
- 来源：https://www.kitco.com/news/article/2025-10-14/bank-america-calls-5000-gold-and-65-silver-2026 （已读，二手）

### 2.6 State Street Global Advisors（SPDR，GLD 的发行方）

- 报告 "Gold 2026 Outlook: Can the Structural Bull Cycle Continue to $5,000?"（2025-12-05，Aakash Doshi 等）。
- 结构：摘要 → 五大结构性力量（债务与货币贬值交易、股债相关性高企、ETF 再补库、Fed 宽松与美元、实物与央行需求）→ 疫情后价格 regime 的变化（"$4,000 could be the new $2,000"）→ 再配置（市场规模比较）→ ETF 需求 → Fed → 关税与美债 → 央行 → 亚太（中国、印度、日本）→ 情景。
- 情景带概率：Base 50%（4,000-4,500）、Bull 30%（4,500-5,000）、Bear 20%（3,500-4,000）。每个情景都写明 ETF 流量达到 2025 年节奏的多少比例，这是很好的"可证伪假设"写法。
- 图表亮点："Anatomy of a gold bull cycle"（分阶段的驱动和价格区间）、ETF 补库周期表。
- 来源：https://www.ssga.com/us/en/institutional/insights/gold-2026-outlook-can-the-structural-bull-cycle-continue-to-5000 （已读）

### 2.7 Bridgewater / Ray Dalio

- Bridgewater 把黄金放在 "contra-currencies"（反货币资产）的框架下讨论，Daily Observations 有专门讨论黄金上涨和战略配置的访谈（2025-03，与 contra-currencies 负责人 Hudson Attar；2025-10 "Taking Stock of the Gold Rally"）。**我只读到页面预告，没有读到正文**，所以无法总结它的具体框架。
- Dalio 个人（2025 年 7 月已卖出 Bridgewater 剩余股份）多次公开建议在分散化组合中配置 10-15% 的黄金，理由是债务周期和货币秩序。这是个人观点，不是 Bridgewater 的官方立场。
- 来源：https://www.bridgewater.com/research-and-insights/gold-hits-all-time-highs-assessing-the-rally-and-golds-role-in-portfolios （已读预告）；https://fortune.com/2025/10/08/ray-dalio-investors-gold-portfolio-allocation-risk-hedges/ （仅搜索摘要）

### 2.8 Incrementum "In Gold We Trust"（年度，约 400+ 页）

- 2025 版 "The Big Long"（第 19 版，466 页）的结构：黄金现状（过去 12 个月的表现与影响因素）→ 主题章节（Incrementum Gold Model 更新、"New Gold Playbook"即东方与新兴市场主导、央行对比西方 ETF 需求、美国地缘经济重组）→ 白银（金银比）→ 矿业股（基本面与技术面）→ 嘉宾辩论。价格模型给出 2030 年基准 4,800 美元，通胀情景 8,900 美元。2026 版标题为 "Back to the Monetary Future"（**我没有读它的结构**）。
- 特点：宏观叙事（货币秩序）很强，同时有长期价格模型和情景；资料量极大。偏多头倡导立场，引用时需要注意。
- 来源：https://www.incrementum.li/en/journal/the-big-long-igwt-report-2025/ （已读）；Chartbook PDF：https://sprott.com/media/fhpgqrjy/igwt-2026_chartbook.pdf （未读）

### 2.9 Man Group："Golden Fears"（反方视角，2025 年末）

- 结构：持有黄金的两个理由（通胀对冲、危机 alpha）→ 逐一用历史检验 → 放进组合看边际贡献 → 持有黄金的三个成本 → 长期供给冲击。
- 方法与数字：约 150 年里的 16 次通胀期（CPI 依次穿越 2%、5% 再到峰值），贵金属只有 5 次取得正实际回报，中位数为 -4.7%，而其他通胀对冲资产的中位数为 +6.4%。自 1968 年以来 32 次美股 10% 以上的回撤中，黄金的中位回报为 +1.8%，成功率 59%。防御组合加入黄金只提升约 20bp。
- 估值警示：金价约为开采成本的 3-3.5 倍（约 15 年来最高），与 TIPS 的相关系数约 -0.2（约 25 年来最弱），一盎司黄金约可换 66 桶油（约 55 年来最高）。
- 启发：**一份"深"的报告应当有一节专门写反方论证和估值风险。**
- 来源：https://www.man.com/insights/road-ahead-golden-fears （已读）

### 2.10 RBC Wealth Management："Gold's regime change?"（2025-06-26）

- 用分段 R² 展示 regime change：金价与 10Y TIPS 的 R² 在 1997-2004 年为 69%，2005-2021 年为 84%，2022-2023 年为 3%，2024 年以来为 7%。央行购金 2010-2021 年平均每年 473 吨，2022-2024 年每年超过 1,000 吨。结论是黄金更适合做战略配置，而不是战术交易。
- 来源：https://www.rbcwealthmanagement.com/en-us/insights/golds-regime-change （已读）

### 2.11 官方与政策研究

- **ECB Financial Stability Review 专栏（2025-05）**：在高地缘风险、高政策不确定性和高 VIX 时期（各取第 90 百分位）比较股票、黄金、美债和美元的 Sharpe；极端叠加时期（911、COVID、俄乌）黄金与美元同涨，股债下跌。专栏指出，黄金需求上升已经翻转了长期实际利率与金价的负相关；2025-01 COMEX 交割通知达到 2007 年以来最高；欧元区黄金衍生品的名义敞口约 1 万亿欧元。来源：https://www.ecb.europa.eu/press/financial-stability-publications/fsr/focus/2025/html/ecb.fsrbox202505_02~7f616fcd3f.en.html （已读）
- **IMF WP/23/14，Arslanalp, Eichengreen & Simpson-Bell (2023)**，"Gold as International Reserves: A Barbarous Relic No More?"，后发表于 JIE：覆盖 144 个国家，发现多边制裁比单边制裁更能推高储备中黄金的占比；1999 年以来黄金占比增幅最大的 10 次中有一半发生在受制裁当年或之后两年内。来源：https://www.imf.org/en/publications/wp/issues/2023/01/27/gold-as-international-reserves-a-barbarous-relic-no-more-528089 （只读到摘要和转述）
- **Fed IFDP 1420，Colin Weiss (2025-09)**：国家层面的黄金积累一般与"去美元化"无关（中国、俄罗斯、土耳其是例外），更像是"modest diversification"；2022-2023 年同样如此。来源：https://www.federalreserve.gov/econres/ifdp/exploring-central-bank-gold-purchases-and-the-dollars-role-in-international-reserves.htm （已读摘要页）
- **BIS WP 1380，Guerra & Zelpo (2026)**，"Chasing El Dorado"：见第 3 节。

### 2.12 一个有价值的怀疑视角：LBMA Alchemist（Adrian Ash，约 2022 年）

- 论点：是"谁在买"而不是"什么宏观变量"在驱动金价，但因果方向不清楚。珠宝、零售金条金币和央行的需求多数时候是对价格作出反应；ETF 加 COMEX managed money 的流量与价格方向最吻合。方法包括 20 日滚动的金价与 TIPS 相关、ETF 持仓加 COMEX 净多头、WGC 季度分项需求与价格方向的一致率（珠宝只有约 35%）。
- 启发：用流量解释价格必须处理 **reverse causality**（例如用滞后流量或外生冲击）。
- 来源：https://www.lbma.org.uk/alchemist/issue-106/the-mystery-of-gold-prices-who-if-not-what （已读）

---

## 3. 学术论文要点

| 论文 | 结论 | 方法 | 链接 / 阅读状态 |
|---|---|---|---|
| Erb & Harvey (2013), "The Golden Dilemma", FAJ 69(4) / NBER w18706 | 黄金在超长期（几百年）能保值，但在实际投资期限内是不可靠的通胀对冲；实际金价高于历史均值时，之后的实际回报偏低（均值回归） | 实际金价（名义金价/CPI）、"golden constant"、与通胀的滚动关系 | https://www.nber.org/papers/w18706 （摘要） |
| Erb & Harvey (2024), "Is There Still a Golden Dilemma?" | 1975 年以后金价波动率与 S&P 500 相当，与 10 年期通胀无相关；历史新高之后的 10 年预期回报很低；ETF（financialization）和去美元化可能改变了历史关系，但是否永久还不清楚 | 同上 | https://www.fuqua.duke.edu/duke-fuqua-insights/future-gold-prices （读了 Duke 的介绍文章，没读原文） |
| Erb & Harvey (2025), "Understanding Gold", SSRN 5525138 | 黄金更像保险：11 次股市大跌中黄金 8 次上涨，另外 3 次跌幅小于股市；历史新高之后多年回报低或为负；当前高价来自 financialization 和去美元化（中俄十年约增持 2,500 吨）；Basel III 若把黄金列为一级资产，可能带来新的需求；结构变化主要体现为截距平移 | 历史、回撤、储备数据 | https://papers.ssrn.com/abstract=5525138 （SSRN 返回 403，只读了 QuantPedia 的摘要） |
| Baur & Lucey (2010), Financial Review 45(2) | 黄金平均而言是股票的 hedge，在股市极端下跌时是 safe haven，但组合分析显示这种避险效应持续时间很短（具体天数未在原文核实）；对债券不是 safe haven | 对股票和债券极端分位数的回归，区分 hedge 与 safe haven | https://econpapers.repec.org/RePEc:bla:finrev:v:45:y:2010:i:2:p:217-229 （摘要） |
| Barsky & Summers (1988), JPE 96(3) | 用金本位下"价格水平等于实际金价的倒数"解释 Gibson 悖论（利率与价格水平正相关）；实际利率上升会提高持有黄金的机会成本，这是"实际利率-黄金"理论的源头 | 理论加历史数据 | https://www.nber.org/papers/w1680 （摘要） |
| Jermann (2023/2025), "Gold's Value as an Investment", NBER w31386 / RFS 2025 | 资产定价模型：投资者持有黄金，用户有效用；金价对实际利率的敏感度是非线性的，在低利率期最强；金价的大部分价值来自投资属性而非使用价值 | 无套利两类主体模型，用 Vasicek 模型校准 10Y 实际利率 | https://www.nber.org/papers/w31386 （摘要） |
| Caldara & Iacoviello (2022), "Measuring Geopolitical Risk", AER 112(4) | 用报纸文本构建 GPR 指数（分 threats 和 acts），地缘风险的负面经济影响主要来自"威胁" | 报纸文本计数 | https://www.matteoiacoviello.com/gpr.htm （**未直接打开，信息来自搜索结果**） |
| Baur & Smales (2020), "Hedging geopolitical risk with precious metals", JBF 117 | 贵金属对 GPR，特别是 GPR threats 有对冲作用，股债则反应为负；极端 GPR 时只有金银表现出 safe haven 特性 | GPR 回归，区分 threats 与 acts | https://ideas.repec.org/a/eee/jbfina/v117y2020ics037842662030090x.html （摘要） |
| Guerra & Zelpo (2026), BIS WP 1380, "Chasing El Dorado" | 地缘威胁与事件都会推高金价，但只在金融条件宽松时显著：威胁的影响立即出现，事件的影响约 6 个月达到峰值；主要通过信用和流动性渠道传导 | 累计脉冲响应，按金融条件分 regime，1990-2026 年月度数据 | https://www.suerf.org/publications/suerf-policy-notes-and-briefs/gold-prices-geopolitical-risks-and-financial-conditions-how-are-they-related/ （读了 SUERF 简报；原 PDF 无法解析） |
| Gupta, Karmakar & Pierdzioch (2024), Computational Economics 64 | 1915-2021 年月度数据显示，39 个国别的 GPR（加随机森林）能改善黄金波动率预测，且效应是非线性的 | Random forest 预测 | https://ideas.repec.org/a/kap/compec/v64y2024i1d10.1007_s10614-023-10452-w.html （摘要） |
| Smales (2015), JIFMIM 34 | 新闻情绪对黄金期货波动率有不对称影响：负面新闻的冲击更大；交易者先过度反应再修正；衰退期反应放大 | 新闻情绪加 GARCH 类模型 | https://econpapers.repec.org/RePEc:eee:intfin:v:34:y:2015:i:c:p:161-172 （摘要） |
| Apergis, Hayat & Saeed (2021), Economics and Business Letters | 宏观新闻和地缘新闻的情绪都会影响黄金回报和波动，地缘新闻的影响更强 | 情绪评分加 GARCH | https://reunido.uniovi.es/index.php/EBL/article/view/14904 （页面超时，只看到搜索摘要） |
| Moskowitz, Ooi & Pedersen (2012), "Time Series Momentum", JFE 104 | 58 个期货品种（含商品）都存在 12 个月的时间序列动量 | 12 个月回看、1 个月持有 | https://papers.ssrn.com/abstract=2089463 （摘要；**未找到黄金单独的结果**） |
| Hurst, Ooi & Pedersen (2017), "A Century of Evidence on Trend-Following Investing" | 1880 年以来 67 个市场的趋势跟随策略都有效，在股市极端年份表现尤其好（"trend smile"） | 长样本时间序列动量 | https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing （摘要） |
| Weiss (2025), Fed IFDP 1420；Arslanalp 等 (2023), IMF WP/23/14 | 见 2.11 | | |

**GDELT 专门研究黄金的论文**：我搜索了 "GDELT + gold + tone/GKG"，**没有找到可靠的同行评审论文**。找到的只有 GDELT 情绪用于宏观预测的论文（UCL, arXiv 2009.14281）和一篇未确认数据源的 2025 预印本。这说明你的项目在数据源上有一定新意，但也需要自己证明 GDELT 指标的效度，例如与 GPR 指数做对照（见实验 E3）。

**关于 2022 年后实际利率关系失效的学术证据**：我没找到正式的 2022 年后结构断点检验论文。现有证据主要来自机构（RBC、ECB、WGC、Goldmoney）和 Erb & Harvey 关于截距平移的描述。**这是你可以自己补上的一块**（见实验 E2）。

---

## 4. 一个"由浅入深"的通用黄金分析框架

下面每一层都建立在上一层之上。好报告通常按这个顺序走：描述 → 驱动 → 量化归因 → 流量与持仓 → 估值 → 情景 → 风险 → 结论。

### L0 描述层：价格、回报、波动、回撤
- 内容：多币种金价、年化回报、realized volatility、最大回撤、历史新高的次数，以及与股债的相关性。
- 数据：GLD 日度价格（你已有）。LBMA 定盘价在 FRED 上已停更（原 series GOLDAMGBD228NLBM 于 2022 年移除，**请自行确认**），可以从 WGC Goldhub 下载。黄金隐含波动率用 FRED **GVZCLS**（CBOE Gold ETF Volatility Index）。股市用 VIX（FRED **VIXCLS**）和 SP500。

### L1 宏观驱动层（opportunity cost 与美元）
- 实际利率：FRED **DFII10**（10Y TIPS）、**DFII5**
- 美元：FRED **DTWEXBGS**（Nominal Broad USD Index），也可以用 DXY
- 通胀预期：FRED **T10YIE**、**T5YIFR**
- 政策利率与预期：**DFF**、**DGS2**；Fed funds futures 的隐含路径（CME FedWatch，非 FRED）
- 金融条件：Chicago Fed **NFCI**（FRED）、**BAMLH0A0HYM2**（HY spread）

### L2 风险与不确定性层
- **GPR index**（Caldara & Iacoviello，月度和日度，分 threats 与 acts）：https://www.matteoiacoviello.com/gpr.htm
- **EPU / Trade Policy Uncertainty**（Baker-Bloom-Davis；Caldara 等的 TPU）：https://www.policyuncertainty.com
- VIX、MOVE、股债相关性
- 你的 GDELT 主题与 tone 属于这一层，可以作为高频、可分解（按主题和人物）的不确定性代理变量

### L3 量化归因层（GRAM-style）
- 滚动窗口（如 52 周或 60 个月）回归：Δlog(gold) 对 ΔDFII10、Δlog(USD)、ΔT10YIE、GPR、VIX、equity return、lagged return（动量）回归，然后把每个时期的回报拆成各因子的贡献加残差。
- 重点看两件事：系数是否随时间漂移（regime），以及残差在什么时候变大（新的驱动出现）。

### L4 流量与持仓层（"谁在买"）
- ETF：GLD 持仓吨数和 shares outstanding（SPDR 官网有历史持仓下载）；WGC Goldhub 的全球 ETF 流量（月度，按地区，需免费注册）
- 期货持仓：**CFTC Commitments of Traders**（Disaggregated，COMEX Gold，合约代码 **088691**，**请在 CFTC 网站核对**），关注 Managed Money 净多头
- 央行：WGC 月度央行统计（基于 IMF IFS）；季度 Gold Demand Trends；年度央行调查
- 实物：中国上海金溢价、印度进口（WGC 有提供）

### L5 估值层
- 实际金价（金价/CPI，FRED **CPIAUCSL**）相对长期均值（Erb-Harvey）
- 金/油比、金/银比、金价/全维持成本 AISC（Man Group 的做法）
- 黄金占全球金融资产的比例（BofA 的做法）、黄金占央行储备的比例
- 供需均衡（WGC GVF 思路）：需求分项弹性 × 宏观情景

### L6 情景层
- 2-4 个宏观情景（参考 WGC：共识、温和放缓、doom loop、reflation），每个情景写明利率、美元、增长和 ETF 流量的假设，再通过 L3 的系数或 L4 的流量弹性映射到金价区间。最好像 SSGA 那样给出概率，并写明可证伪的触发条件。

### L7 风险与反方论证
- 实际利率回升或 Fed 加息、美元走强、地缘溢价回吐（UBS 指出历史上战争涨幅会回吐）、央行需求对价格敏感、印度黄金抵押贷款与回收供给、期权 gamma 放大下跌、"历史新高之后回报偏低"（Erb-Harvey）、估值处于极端（Man Group）。

### L8 结论与"so what"
- 用一个表回答"现在处于哪个 regime"、"哪些驱动在主导"、"什么信号会让结论改变"。

---

## 5. 针对你项目的补充实验建议（按"价值 × 可行性"排序）

> 总体思路：把"新闻能否预测次日方向"（已证伪）改成三个更有意义的问题：(1) 新闻能否**解释**宏观因子解释不了的那部分回报（残差）？(2) 新闻是否预测**波动率和极端日**？(3) 不同驱动（Fed 与关税/地缘）的**多期冲击形态**（会不会回吐）有何不同？

**E1. 宏观因子归因（mini-GRAM）加 GDELT 解释残差** ★★★★★
- 问题：2021-2026 年 GLD 的回报中有多少能被宏观因子解释？剩下的残差是否与 GDELT 主题有关？
- 方法：周度（降噪）回归 ΔlogGLD ~ ΔDFII10 + ΔlogDTWEXBGS + ΔT10YIE + ΔVIX + SPX return + lag return，用 52 周滚动窗口；画出因子贡献的堆叠图（模仿 WGC Chart 3）；然后把残差对 GDELT 主题强度和 tone 做回归或 LASSO，用 HAC 标准误，做样本外检验。
- 数据：FRED（免费 API）、你已有的 GDELT 和 GLD。
- 预期：给出"新闻的增量解释力"（ΔR²），比 AUC 更有说服力；同时能直接画出"2025 年哪些涨幅属于其他因素"。
- 工作量：1-2 天。

**E2. 实际利率关系的结构断点与 regime 检验** ★★★★★
- 问题：金价与 DFII10 的关系在什么时候断裂？你的"Fed 时期到关税时期"转变是否对应统计上的断点？
- 方法：rolling beta 和 rolling correlation 图；Bai-Perron 多重断点检验（Python 的 `ruptures`，或 R 的 `strucchange`）；或者 2-state Markov-switching regression（statsmodels `MarkovRegression`），比较各状态下 Fed 类和关税类 GDELT 主题的强度。可以对照 RBC 的分段 R²。
- 数据：FRED 加 GLD（可以把 GLD 延伸到 2004 年，以覆盖 2005-2021 年的"正常期"作对照）。
- 预期：给"驱动转换"一个定量证据，这正是报告中"regime"一章的核心。
- 工作量：1-2 天。

**E3. 用 GDELT 构建自己的地缘/关税不确定性指数，并与 GPR、TPU 对照** ★★★★
- 问题：你的 GDELT 指标是否测到了 GPR/TPU 测到的东西？它有没有额外信息？
- 方法：按天计算冲突、威胁、关税主题的文章占比（标准化），拆成 "threat" 类（威胁、警告、制裁预告）和 "act" 类（攻击、实施）；与 Caldara-Iacoviello 的日度 GPR（threats/acts）做相关性分析和图形对照；检验你的指数在控制 GPR 后是否仍能解释金价。
- 预期：这是效度验证（文献里几乎没有 GDELT 做黄金的研究，需要先证明指标有效），也是你最有原创性的贡献。
- 工作量：1-2 天。

**E4. Local projections：分驱动、分 regime 的冲击响应（扩展 shock-day 分析）** ★★★★
- 问题：Fed 类冲击与地缘/关税类冲击之后 1-60 日的累计回报路径有什么不同？哪类冲击会回吐（UBS 观点），哪类会持续？这种差异是否依赖金融条件（BIS WP 1380）？
- 方法：Jordà local projections，r(t→t+h) = α_h + β_h·Shock_t + controls，h = 1..60；Shock 用 GDELT 主题强度的标准化 surprise（例如 AR 残差）；按 NFCI 高低或按年份（2021-23 与 2024-26）交互。另外对 41 个 shock days 做事件研究，用 bootstrap 构造"随机同等规模日"作为置信带，避免 41 个样本的小样本偏差。
- 预期：把"Fed 驱动的下跌 20 日内恢复"这一观察变成带置信区间的结论，并与 BIS 论文的发现对话。
- 工作量：2 天。

**E5. 把目标变量从"方向"换成"波动率和极端日"** ★★★★
- 问题：新闻能否预测次日或下周的 realized volatility，以及 |return| > 2.5σ 的概率？
- 方法：HAR-RV 基准（用 GLD 日内数据，或以 |r|、Parkinson 估计量作代理）加 GDELT 特征；或者 GARCH-X（`arch` 包支持外生变量）；用 GVZ（GVZCLS）作隐含波动率对照；对极端日用 logistic 模型，评估 PR-AUC 和 Brier 分数。
- 依据：Smales (2015)、Gupta 等 (2024) 都在波动率上找到了效应。
- 工作量：1-2 天。

**E6. 流量与持仓层：GLD 持仓变化和 CFTC managed money** ★★★
- 问题：新闻是通过"谁在买"传导到价格的吗？例如关税新闻 → ETF 流入 → 价格上涨。
- 方法：周度 VAR 或 local projection，变量顺序为 GDELT 主题 → ΔETF 持仓 → ΔCOT 净多头 → 回报；也可以用简单的中介分析。注意 LBMA 指出的反向因果问题，使用滞后项。
- 数据：SPDR GLD 历史持仓（官网 CSV）、CFTC COT（周二数据，周五发布，有 `cot_reports` Python 包）、WGC 月度 ETF 流量。
- 工作量：2-3 天（数据清洗为主）。

**E7. 长期分批买入规则的回测（研究性质）** ★★★
- 问题：对 GLD 而言，固定月度定投与"等待回调"规则（如低于 200 日均线、从高点回撤 X%、或者"Fed 驱动下跌日后买入"）相比，在 2004-2026 年或 2021-2026 年的结果如何？
- 方法：模仿 Of Dollars and Data 的设计：每月固定现金流入；策略 B 把现金存着，触发条件出现时才买；比较期末财富、平均成本、"现金闲置时间"，以及对起始日期的敏感性（滚动起点）。加入交易成本，并说明样本期（金价大牛市）带来的偏差。
- 预期：给第 6 节提供"黄金版"证据；结论很可能高度依赖样本期，这本身就值得报告。
- 工作量：1 天。

**E8. 估值与长期视角章节** ★★
- 计算实际金价（GLD 或金价/CPI）相对 1975 年以来均值的偏离，以及金银比、金油比，复现 Erb-Harvey 的"历史新高后 N 年回报"散点图。数据：FRED CPIAUCSL、WCOILWTICO、WGC 金价。工作量：半天。

**E9. 简易季度流量-价格模型（JPM 风格）** ★★
- 用 WGC Gold Demand Trends 的季度数据（2010 年至今约 60 个观测），回归季度金价变动对"投资加央行"净需求吨数，看能否复现约 70% 的解释力和约 350 吨的阈值。样本小，只作说明用途。工作量：半天到 1 天（数据需要从 WGC 下载）。

**建议的报告结构（整合以上内容）**
1. 执行摘要（3-5 条结论加一张"驱动仪表盘"图）
2. 描述：2021-2026 年金价、波动和 regime 概览（L0）
3. 宏观驱动与归因：mini-GRAM（E1）加实际利率断点（E2）
4. 新闻层：GDELT 指数的构建与验证（E3）→ 残差解释（E1）→ shock-day 和 local projection（E4）→ 波动率预测（E5）
5. 流量与持仓（E6，可选）
6. 估值与长期视角（E8），以及反方论证（Man Group、Erb-Harvey）
7. 情景（借鉴 WGC 和 SSGA：用 E1 的系数把 2-3 个宏观情景映射成区间）
8. 局限：样本期是牛市、GDELT 的覆盖偏差、多重检验、反向因果
9. 附录：长期分批买入的回测（E7，研究性质，非投资建议）

---

## 6. 长期分批买入的研究证据（DCA 与择时）

> **以下是研究文献综述，不构成投资建议。**

- **先区分两个问题。** (1) 手里已有一笔钱，是一次性投入还是分几个月投入？这是"lump sum vs DCA"问题。(2) 每月从收入中拿出一部分，是马上买还是攒着等"低价"再买？这是"DCA vs buy-the-dip"问题。你的情况更接近 (2)。
- **Lump sum vs DCA（Vanguard）**：在 1976-2022 年多个市场的历史和模拟数据中，一次性投入约三分之二的时间胜过分 3 个月投入，原因是提前承担风险溢价；分批的时间越长，落后越多。分批投入在最差的下行情景中更好，并且通常好过一直持有现金，适合非常厌恶损失的人。来源：https://corporate.vanguard.com/content/dam/corp/research/pdf/cost_averaging_invest_now_or_temporarily_hold_your_cash.pdf （只看到搜索摘要和转述，未读原 PDF）
- **DCA vs Buy the Dip（Of Dollars and Data, Nick Maggiulli）**：对象是美股（S&P 500 实际总回报），设计为 40 年滚动窗口、每月 100 美元。即便能完美预知每一个底部（两次历史新高之间的最低点），buy-the-dip 也在 70% 以上的窗口里跑输 DCA；如果抄底时机偏差 2 个月，跑输比例约为 97%。buy-the-dip 只在早期出现巨大跌幅的时期（如 1928-1957 年）胜出。作者后来写了续篇承认原文"too extreme"，但结论方向不变。**这项研究没有涉及黄金。** 来源：https://ofdollarsanddata.com/even-god-couldnt-beat-dollar-cost-averaging/ （已读）
- **Estrada（IESE）**：用 155 年美国数据得出 buy-the-dip 不能带来更好的风险调整收益（不计交易成本和税）。**只看到新闻转述**：https://www.fa-mag.com/news/buy-the-dip--not-so-fast-87890.html
- **适用于黄金时需要注意的差异**：
  1. 黄金没有股息和票息，长期实际回报接近零（Erb-Harvey 的 "golden constant"），所以"推迟买入的机会成本"比股票小。这在理论上会让"等回调"的代价比股票小，但我**没有找到专门针对黄金的严谨研究**来证实这一点。建议用实验 E7 自己检验。
  2. 黄金有趋势性（时间序列动量文献），也有"历史新高后回报偏低"的证据（Erb-Harvey）。两者在不同期限上互相矛盾，所以任何择时规则都要做样本外和滚动起点检验。
  3. 机构的建议几乎都是"战略配置、不择时"（RBC："strategic allocation rather than tactical trade"），配置比例从 UBS 的个位数中段到 Dalio 的 10-15% 不等。Man Group 则提醒黄金在组合层面的边际贡献可能很小。
- **可以作为研究结论写进报告的说法**：在现有文献（以股票为主）中，固定节奏的分批买入通常不比"等低价"差，而且更稳健；黄金是否例外，取决于你的 E7 回测，并且需要注意 2021-2026 年是单边大牛市，结论可能不适用于其他时期。

---

## 7. 参考文献列表

标注说明：**[读]** 实际打开并阅读了页面内容；**[摘]** 只看到搜索结果摘要、摘要页或二手报道；**[未]** 尝试读取失败或仅知道存在。

**机构与行业**
1. WGC, Gold Return Attribution Model（工具页）：https://www.gold.org/goldhub/tools/gold-return-attribution-model **[读，方法细节需登录]**
2. WGC, Gold Outlook 2026 "Push ahead or pull back"（2025-12-04）：https://www.gold.org/goldhub/research/gold-outlook-2026 **[读]**
3. WGC, "Evaluating Qaurum: why simple isn't always best"（2021-09-22）：https://gold.org/goldhub/research/qaurum-vs-us-real-rates-and-dollar-model **[读]**
4. WGC, Gold Valuation Framework：https://www.gold.org/goldhub/portfolio-tools/gold-valuation-framework **[摘]**
5. WGC, Gold Demand Trends Q3 2026 – Outlook（2026-11-03）：https://www.gold.org/goldhub/research/gold-demand-trends/gold-demand-trends-q3-2026/outlook **[读]**
6. WGC 央行储备调查 2026（Kitco 报道）：https://www.kitco.com/news/article/2026-06-16/record-45-central-banks-plan-increase-gold-holdings-wgc-survey-finds **[摘]**
7. Goldman Sachs（Kitco 报道，2026-09-23）：https://www.kitco.com/news/article/2026-09-23/gold-price-will-hit-4900oz-2026-strong-sovereign-demand-china-buys-75-more **[读，二手]**；GS Insights 原页：https://goldmansachs.com/insights/articles/gold-forecast-to-rise-by-the-middle-of-2026 **[未，403]**；1.7% 与 2.4% 每百吨的敏感度来自搜索摘要 **[摘]**
8. J.P. Morgan（Kitco 报道，2025-12-22）：https://www.kitco.com/news/article/2025-12-22/jp-morgan-sees-gold-5055-q4-2026-china-and-cryptosphere-add-new-demand **[读，二手]**；6,300 美元目标：https://www.kitco.com/news/article/2026-02-25/gold-price-will-rise-22-above-current-level-reach-6300-year-end-2026-jp **[摘]**
9. UBS（Kitco 报道，2026-05-27）：https://www.kitco.com/news/article/2026-05-27/ubs-lowers-2026-gold-price-forecast-5500oz-markets-are-rediscovering **[读，二手]**
10. Bank of America（Kitco 报道，2025-10-14）：https://www.kitco.com/news/article/2025-10-14/bank-america-calls-5000-gold-and-65-silver-2026 **[读，二手]**
11. State Street GA, "Gold 2026 Outlook"（2025-12-05）：https://www.ssga.com/us/en/institutional/insights/gold-2026-outlook-can-the-structural-bull-cycle-continue-to-5000 **[读]**
12. Bridgewater, Gold rally 页面：https://www.bridgewater.com/research-and-insights/gold-hits-all-time-highs-assessing-the-rally-and-golds-role-in-portfolios **[读，仅预告]**
13. Dalio 的配置建议（Fortune）：https://fortune.com/2025/10/08/ray-dalio-investors-gold-portfolio-allocation-risk-hedges/ **[摘]**
14. Incrementum, In Gold We Trust 2025 "The Big Long"：https://www.incrementum.li/en/journal/the-big-long-igwt-report-2025/ **[读]**；2026 Chartbook：https://sprott.com/media/fhpgqrjy/igwt-2026_chartbook.pdf **[未]**
15. Man Group, "Golden Fears"（Neville & Barclay）：https://www.man.com/insights/road-ahead-golden-fears **[读]**
16. RBC Wealth Management, "Gold's regime change?"（2025-06-26）：https://www.rbcwealthmanagement.com/en-us/insights/golds-regime-change **[读]**
17. LBMA Alchemist #106, Adrian Ash, "The Mystery of Gold Prices: Who if not What?"：https://www.lbma.org.uk/alchemist/issue-106/the-mystery-of-gold-prices-who-if-not-what **[读]**
18. ECB FSR Box, May 2025：https://www.ecb.europa.eu/press/financial-stability-publications/fsr/focus/2025/html/ecb.fsrbox202505_02~7f616fcd3f.en.html **[读]**
19. IMF WP/23/14, Arslanalp, Eichengreen & Simpson-Bell：https://www.imf.org/en/publications/wp/issues/2023/01/27/gold-as-international-reserves-a-barbarous-relic-no-more-528089 **[摘]**
20. Fed IFDP 1420, Weiss (2025)：https://www.federalreserve.gov/econres/ifdp/exploring-central-bank-gold-purchases-and-the-dollars-role-in-international-reserves.htm **[读，摘要页]**
21. BIS WP 1380, Guerra & Zelpo (2026)：https://www.bis.org/publications/working-paper-1380-chasing-el-dorado-gold-under-shifting-geopolitical-and-financial-condition.pdf **[未，PDF 无法解析]**；SUERF 简报：https://www.suerf.org/publications/suerf-policy-notes-and-briefs/gold-prices-geopolitical-risks-and-financial-conditions-how-are-they-related/ **[读]**

**学术**
22. Erb & Harvey (2013), The Golden Dilemma：https://www.nber.org/papers/w18706 **[摘]**
23. Erb & Harvey (2024), Is There Still a Golden Dilemma?（Duke 介绍）：https://www.fuqua.duke.edu/duke-fuqua-insights/future-gold-prices **[读，介绍文章]**
24. Erb & Harvey (2025), Understanding Gold：https://papers.ssrn.com/abstract=5525138 **[未，403]**；QuantPedia 摘要：https://quantpedia.com/understanding-gold-hedge-diversifier-or-overpriced-insurance/ **[读]**
25. Baur & Lucey (2010)：https://econpapers.repec.org/RePEc:bla:finrev:v:45:y:2010:i:2:p:217-229 **[摘]**
26. Barsky & Summers (1988)：https://www.nber.org/papers/w1680 **[摘]**
27. Jermann (2023/2025)：https://www.nber.org/papers/w31386 **[摘]**
28. Caldara & Iacoviello (2022), AER；数据：https://www.matteoiacoviello.com/gpr.htm **[摘]**
29. Baur & Smales (2020)：https://ideas.repec.org/a/eee/jbfina/v117y2020ics037842662030090x.html **[摘]**
30. Gupta, Karmakar & Pierdzioch (2024)：https://ideas.repec.org/a/kap/compec/v64y2024i1d10.1007_s10614-023-10452-w.html **[摘]**
31. Smales (2015)：https://econpapers.repec.org/RePEc:eee:intfin:v:34:y:2015:i:c:p:161-172 **[读，摘要页]**
32. Apergis, Hayat & Saeed (2021)：https://reunido.uniovi.es/index.php/EBL/article/view/14904 **[未，超时；摘]**
33. Moskowitz, Ooi & Pedersen (2012)：https://papers.ssrn.com/abstract=2089463 **[摘]**
34. Hurst, Ooi & Pedersen (2017)：https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing **[摘]**
35. GDELT 情绪用于宏观预测（UCL）：https://arxiv.org/abs/2009.14281 **[摘]**

**DCA 与择时**
36. Of Dollars and Data, "Even God Couldn't Beat Dollar-Cost Averaging"：https://ofdollarsanddata.com/even-god-couldnt-beat-dollar-cost-averaging/ **[读]**
37. Vanguard, Cost averaging: invest now or temporarily hold your cash?：https://corporate.vanguard.com/content/dam/corp/research/pdf/cost_averaging_invest_now_or_temporarily_hold_your_cash.pdf **[摘]**
38. Estrada / buy-the-dip（FA Magazine）：https://www.fa-mag.com/news/buy-the-dip--not-so-fast-87890.html **[摘]**

**未能核实或没有找到的内容**：GRAM 的完整变量与系数；Goldman 和 JPM 原始研报（均需付费，只能依赖媒体转述，且转述之间数字有矛盾）；Bridgewater Daily Observations 正文；AQR 或 Sprott、Crescat、Van Eck 的黄金专题（本次没有深入检索）；专门使用 GDELT 研究黄金的同行评审论文（没有找到）；2022 年后实际利率断点的正式学术检验（没有找到）；黄金专属的 DCA 与择时研究（没有找到）。
