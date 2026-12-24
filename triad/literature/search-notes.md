# 检索记录与边界

截至 2026-12-24（北京时间）。研究问题为固定自然语言要求、实现可能不正确时，怎样生成既不漏检又能容纳合法差异的可执行测试。依据 [CCF 目录](https://www.ccf.org.cn/Academic_Evaluation/By_category/) 第七版的 A 类会议系列整理，目标为覆盖方向和发现最近邻。没有把会议主页访问、录用、正式出版混为一谈。

## 2026 年

- [逐会覆盖清单](coverage.tsv) 包含 58 个会议系列。[DBLP XML](https://dblp.org/xml/) 本次文件为 1,132,521,132 字节，ETag 为 `4380e6ac-6634149e3f086`。按 year=2026 和会议流、关联期刊筛取，44 个系列得到 34,281 条按系列和标准化标题去重的候选题录，关键词筛得 [122 条](matches.tsv)。这是召回优先的宽口径。包括 companion、Findings 和相关期刊卷，可能收进非主会论文，也会漏掉跨年卷和迟收录论文。
- 补充 [ASE](https://conf.researchr.org/track/ase-2026/ase-2026-research-track) 和 [ISSTA](https://conf.researchr.org/track/issta-2026/issta-2026-research-papers) 研究轨、[ICML](https://icml.cc/static/virtual/data/icml-2026-orals-posters.json) 和 [NeurIPS](https://neurips.cc/static/virtual/data/neurips-2026-orals-posters.json) 会议公开列表、[RTSS](https://2026.rtss.org/program/program/) 及 [MobiCom 第三方索引](https://github.com/RealZST/csconf-papers/blob/main/papers/2026/MobiCom.md) 的 [80 条命中](additional.tsv)。共 50 系列 50,616 条标题，202 条关键词命中。它们不是 202 篇均与课题相关的主会论文。MobiCom 仅作补查，原始文件 Git blob 为 `5ff3bac5206c08690bb31c0ae6aa4d93306f9d4d`。
- 另检索 [MICRO](https://microarch.org/micro59/program/)、[SC](https://sc26.supercomputing.org/proceedings/papers/index.html)、[FOCS](https://focs.computer.org/2026/accepted-papers/)、[CCS](https://www.sigsac.org/ccs/CCS2026/program/accepted-papers.html) 页面文本，单独记录页面行数，未混入题录总数。[MM 程序 PDF](https://2026.acmmm.org/site/ACMMM2026_Full_Programme.pdf) 定向查找 test generation、test oracle、unit test、test case、assertion generation、software testing、failure attribution、test suite，发现第 31 页 VISTA 轨迹归因相关标题，未将其作为算法依据。[CSCW 程序](https://programs.sigchi.org/cscw/2026/program) 需要动态加载，改查 DBLP 的 PACMHCI 2026 年 457 条宽口径题录，没有命中本次表达式，覆盖不完备。[ATC 停办公告](https://www.usenix.org/blog/usenix-atc-announcement) 和 [ICCV 届次](https://iccv.thecvf.com/Conferences/2027) 单列。
- [scan.py](scan.py) 给出正式的标题筛选表达式，包括 test oracle、metamorphic testing、program specification、failure attribution 等。[supplement.py](supplement.py) 处理补查目录。复核时运行 `python3 -B scan.py /tmp/titles.tsv /path/to/dblp.xml.gz` 和 `python3 -B supplement.py /path/to/programs`，后者读取 [programs.json](programs.json) 中六个补充系列同名的 `.pub` 原始页面文件。动态页面可能更新。若用当日以外的快照，应记录新日期及差异。网页补查记录见 [pages.json](pages.json)。

## 2027 年及去重原则

按 ICSE、AAAI、ICLR 分别检索 test generation、assertion、oracle、code verification、trajectory、failure attribution、execution evidence、agent self-verification，并核对本地[已有资料](../../文献-2027.md)、作者预印本、作者项目页、会议和程序页。以同一工作的正式题目或稳定预印本为主，排除重复版本、MDPI、与软件测试和可迁移归因无关的工作。优先记录能提出反例、给出干预、暴露评价偏差或构成强基线的工作。2027 年非完整会议名录，公开状态见[逐篇证据](papers.md)。未用检索空白证明新颖性。

## 可复核性

数据集失败记录只在本地分析，检索只使用公开主题和论文名称。标题筛选会漏掉标题不含关键词的工作，另加入既有会议清单和引文线索。不能据此声称逐篇通读、完整系统综述或首创。匿名投稿前应复核主会轨道、DOI、版本和代码可用性。

本次 DBLP 压缩快照的 SHA-256 为 `0462238da0a49192e92289dc3639d1a7a3fc2e75c1a2093183cb2319caa7220c`。
