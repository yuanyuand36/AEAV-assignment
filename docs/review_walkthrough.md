# 成果检查顺序（Review walkthrough）— Student 5791377

按下面的顺序打开，先看"结论与概览"，再看"数据来源"，最后看"代码、测试与留痕"。
每个文件都标注了作用和检查要点。仓库根目录：`~/aeav-assignment`。

> 说明：`data/processed/`（bronze/silver/gold 输出和 `checks.json`）被 git 忽略，
> 是重跑管道生成的产物，不在仓库里；运行 `run_pipeline.py` 即可重新生成。

## 阶段 0 · 先建立全局（1 个文件）

| 顺序 | 文件 | 作用 | 检查要点 |
|---:|---|---|---|
| 1 | `README.md` | 项目概览：怎么跑、目录结构、五张 gold 表、核心口径约定 | 先看 "Run" 和 "Layout"，知道每个目录放什么；再看 "Key conventions"（逾期、罚款、孤儿、去重、币种口径） |

## 阶段 1 · 看最终报告与业务设计（理解成果）

| 顺序 | 文件 | 作用 | 检查要点 |
|---:|---|---|---|
| 2 | `docs/submission_report.md` | 主交付报告：封面 AI 声明 + 七节正文 + 附录 A（test log）+ 附录 B（prompt log） | 按节读：1 Pipeline in brief → 2 Key decisions → 3 How I checked → 4 Dashboard and results → 5 Links to code → 6 Your use of AI → 7 Reflection。正文应 ≤3,000 词；附录不计词数 |
| 3 | `docs/dashboard_spec.md` | 四个业务问题 → 对应哪张 gold 表、哪些字段、看什么、局限是什么 | 确认每个业务问题都能落到一张具体的 gold 表和字段 |
| 4 | `docs/tableau_build_guide.md` | Tableau 五个视图 + 一个仪表板的逐视图搭建步骤、导出截图方式、数字溯源对照 | 截图尚未放入 `docs/screenshots/`；这是待办项 |

## 阶段 2 · 看数据从哪来（原始层）

| 顺序 | 文件 | 作用 | 检查要点 |
|---:|---|---|---|
| 5 | `data/raw/data_dictionary.md` | 四张表的字段定义 | 记住 variant D：`loans` 用馆名（`branch`）而不是馆 ID |
| 6 | `data/raw/branches.csv` | 分馆参考表（8 行） | — |
| 7 | `data/raw/members.csv` | 会员原始表（832 行，含重复、拼写不一致、缺邮编） | 抽查重复 ID、日期三种写法、邮编大小写 |
| 8 | `data/raw/items.csv` | 书目原始表（1,200 行，类目拼写不一、部分缺成本） | 抽查类目变体、空成本 |
| 9 | `data/raw/loans.csv` | 借阅原始表（6,060 行，含重复、孤儿、异常罚款/日期） | 抽查重复行、馆名写法、负罚款、空归还日期 |
| 10 | `scripts/generate_library_data_by_id.py` | 课程自带的数据集生成器（原样复制，已注明出处） | 不需要逐行读；确认它是模块代码、被复用且署名 |
| 11 | `scripts/regenerate_raw.py` | 用学号调用生成器、写出 `data/raw/` 的包装脚本 | 理解"同学号 → 同数据，可复现" |

## 阶段 3 · 看配置与公共基础（代码底座）

| 顺序 | 文件 | 作用 | 检查要点 |
|---:|---|---|---|
| 12 | `config/settings.py` | 所有设置：学号、路径、类目/年龄段映射、会籍/种类白名单、罚款封顶、币种、gold 文件名 | 逻辑代码里不写死路径/ID/参考清单，都从这里来 |
| 13 | `src/parsing.py` | 公共解析：日期（三种格式，day-first）、金额、标签归一、非 GBP 币种标记检测 | 日期 day-first 避免月日颠倒；金额空值 → NaN；非 £/非 GBP 代码会被标记 |
| 14 | `src/checks.py` | 可复用检查零件：唯一键、非空、合法值、外键匹配、检查记录打包 | 各层检查在这里组合，便于留痕 |
| 15 | `src/dedup.py` | 冲突感知去重解析器：整行去重后，同键行按归一化签名比对；一致则确定性留一，分歧打 `dedup_conflict` 保留复核 | 确认"不按行顺序静默丢行"；冲突不会被自动合并 |

## 阶段 4 · 看三层管道代码（bronze → silver → gold）

| 顺序 | 文件 | 作用 | 检查要点 |
|---:|---|---|---|
| 16 | `src/bronze.py` | Bronze 层：原样读取、写 manifest（行数/列/哈希/加载时间）、基线行数核对、币种扫描 | 原始数据不被改动；raw 与 bronze 字节一致 |
| 17 | `src/silver.py` | Silver 调度器：读 bronze，依次调四个清洗器，写 silver CSV | 编排与具体清洗规则分开 |
| 18 | `src/silver_branches.py` | 分馆参考表清洗（标签去空格、去重） | — |
| 19 | `src/silver_members.py` | 会员清洗：日期解析、邮编/年龄段/会籍归一、两阶段去重 | 32 个缺邮编保留不补；冲突标记保留 |
| 20 | `src/silver_items.py` | 书目清洗：类目映射五标签、种类只去空格、成本解析、`Unknown` 兜底 | 24 个缺成本保留；认不出的类目归 `Unknown` |
| 21 | `src/silver_loans.py` | 借阅清洗：馆名解析为 ID、孤儿打标、有效性/逾期/罚款/时间异常标记、两阶段去重 | 孤儿保留不删；逾期只在有效归还里判定；负罚款/超封顶打标 |
| 22 | `src/gold.py` | Gold 层：关联书目/分馆/月份，产出五张业务汇总表 G1–G4 | 每张表有自己的粒度；孤儿书目归 `Unknown` 保证对账 |
| 23 | `src/silver_checks.py` | Silver 层检查：唯一性、合法值、外键、各类标记计数、冲突检查 | 对照 `docs/test_log.md` 的 bad-row 计数 |
| 24 | `src/gold_checks.py` | Gold 层对账：合计回对 silver 计数、逾期率 ∈[0,1]、罚款非负 | 对账不过则管道退出非 0 |
| 25 | `run_pipeline.py` | 端到端入口：bronze → silver → gold，每层检查，写 `data/processed/checks.json` | 对账失败会 `sys.exit(1)` |

## 阶段 5 · 看测试与留痕（证据）

| 顺序 | 文件 | 作用 | 检查要点 |
|---:|---|---|---|
| 26 | `tests/conftest.py` | 测试路径引导（把仓库根加进 `sys.path`） | — |
| 27 | `tests/test_parsing.py` | 解析单元测试：日期格式、金额、标签、非 GBP 标记 | — |
| 28 | `tests/test_silver_members.py` | 会员清洗测试：邮编归一、去重、冲突保留、日期解析 | 含"格式重复合并"与"冲突保留"两个用例 |
| 29 | `tests/test_silver_items.py` | 书目清洗测试：类目映射、种类不改写、成本解析、`Unknown`、冲突保留 | — |
| 30 | `tests/test_silver_loans.py` | 借阅清洗测试：去重、馆名解析、孤儿标记、逾期/有效归还、罚款标记、入会时间 | — |
| 31 | `docs/test_log.md` | 完整测试与对账记录（附录 A 同源）：环境、各层检查坏行数、gold 对账、24 个测试、确定性、已修问题 | 每个 bad-row 计数都应能在 `src/*_checks.py` 找到对应检查 |
| 32 | `docs/prompt_log.md` | 完整 prompt 记录（附录 B 同源）：15 条请求 → 来源 → 产出 → 独立核验 → 处置 | 每条产出都能对回 `src/` 文件；被否决的 `.twb` 也有记录 |

## 阶段 6 · 辅助文件、被否决方案与配置

| 顺序 | 文件 | 作用 | 检查要点 |
|---:|---|---|---|
| 33 | `tools/build_workbook.py` | **被否决**的离线 `.twb` 生成器，仅留档备查 | 未用于交付；失败原因见 prompt log 第 13 条 |
| 34 | `requirements.txt` | 依赖：pandas ≥2.2、pytest ≥8 | — |
| 35 | `pytest.ini` | 测试配置：禁用缓存提供程序（避免 iCloud 锁），测试目录 `tests/` | — |
| 36 | `.gitignore` | 忽略规则：`data/processed/`、缓存、Tableau 工作簿等 | 产物不进仓库，源码与 raw 留痕 |

## 建议的三遍检查法

1. **第一遍（结论）**：只看 `README.md` + `submission_report.md` 第 1–7 节，确认叙事、数字、口径自洽。
2. **第二遍（对账）**：把报告/`test_log.md` 里的每个数字，回到 `src/*_checks.py` 和 gold CSV 对一遍：6,000 借阅、5,715 有效归还、897 逾期、5,991 计罚款、£1,451.60。
3. **第三遍（追溯）**：按 `prompt_log.md` 15 条，确认每条产出对应到哪个 `src/` 文件、独立核验是什么、保留还是否决。

## 待办（尚未完成）

- Tableau 五个视图 + 一个仪表板，截图放入 `docs/screenshots/`；回填 prompt log 第 12 条状态。
- 截图就位后组装最终 `5791377.pdf`（正文 + 附录 + 封面 AI 声明）。
