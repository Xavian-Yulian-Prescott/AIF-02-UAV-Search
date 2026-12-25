## 模块交接回执｜M4-展示大纲与逐秒分镜脚本

- **完成时间**：2026-12-25 （以本机 `date` 为准，交接前请回填实际 HH:mm +08:00）
- **执行者 / 认领成员**：（由认领本模块的组员填写）
- **运行环境**：千问办公桌面端（本地工作区）；输入=上传的 3 份轻文件 + 仓库内 `policy.py`/`build_review.py`/`review.template.html` 交叉核对字段
- **实际产出文件路径（相对仓库根目录）**：
  - `03_展示大纲与讲稿/展示总大纲与口播讲稿.md`
  - `03_展示大纲与讲稿/代码动画逐秒分镜与视觉规范.md`
  - `03_展示大纲与讲稿/HANDOFF_M4.md`（本文件）
- **核心结果摘要**：
  - 3:15 主版 + 2:00 压缩版讲稿，开场 30 秒内完成“投票 → 直接提示 → 逐项核验 → 揭晓真值”，随后讲权重与选区；含“正向提升 / 方向不确定 / 退化”三口播分支（依 `summary.paired.ci95_pp`/`delta_pp` 现场选一），投票题与总体结论显式分离；含现场断网/网页失效/动画缺失的兜底过渡句与静帧①②③回退链。
  - 统一视觉系统（16:9 安全区、字体层级、语义配色 + 双层配色定义）、55 秒代码动画逐秒分镜表（11 镜，含 7 列）、M5 三屏结构与状态机（`S0_vote→S1_verify→S1_review→S2_reveal→S3_stats→S4_provenance`，含配色门控）。
  - **本阶段为规划/脚本产出，未涉及真实实验数字，全部以 v2 占位符表示；未产生 `is_mock` 运行记录。**
- **校验结果**：
  - 文件完整性：3 份 Markdown 已落盘目标目录；两文件均无写死实测数字（自查通过）。
  - 字段一致性：分镜表与状态机字段路径逐条对齐 `00-总控方案与数据契约.md §三` 与 `policy.py`、`build_review.py.fixture()`；`summary.*` 路径与 `policy.summarize()` 实际返回结构一致。
  - 防重叠：分镜“防重叠校验点”列 + 视觉系统安全区/字幕带（≥110px@1080p）已定义，M5/M6 落地后须按 `--qc-only` 关键帧复检。
  - 无密钥与私有数据：本回执与两文件不含任何密钥、令牌或私有样本数据。
  - **未能核验项（须总控协调）**：`00_云端投喂包/选题3-任务原件.pdf` 为密码保护，本地无法打开，故未逐字比对老师原件原文；当前以《00-总控方案与数据契约.md》《选题3-开场与方案摘要.md》为准，若原件含额外硬性时长/题量要求，请提供可解版本后再校订。

### A. 统一语义配色表（M5 网页与 M6 动画必须逐字一致）

| 语义 | 样式 | HEX | 施加时机 |
|---|---|---|---|
| 候选框（默认） | 中性灰实线 | `#8a99a6` | 全程 |
| 模型选择 / 当前关注 | 青色实线加粗 | `#77e2cd` | 揭晓前后均可，不表对错 |
| 真值框 GT | 金色虚线 | `#ffce68` | 仅揭晓时 |
| 命中（最终选择正确） | 绿色实线 + 绿勾 | `#4ade80` | 仅揭晓后，只施加于最终选择 |
| 错误（最终选择错误） | 红色实线 + 红叉 | `#ff6b6b` | 仅揭晓后，只施加于最终选择 |
| 三值证据 match | 绿勾图标 | `#4ade80` | 模型自述，揭晓前可出（条件行图标） |
| 三值证据 mismatch | 红叉图标 | `#ff6b6b` | 同上 |
| 三值证据 unknown | 琥珀问号 | `#f5b642` | 同上 |
| 权重条 / 排序强调 | 青→琥珀进度 | `#77e2cd`/`#f5b642` | 无红绿含义 |
| 背景 / 面板 / 正文 | 深底浅字 | `#0b1722`/`#142633`/`#f5f9fd` | 全程 |

双层配色定义：第一层“证据三值图标”（match/mismatch/unknown，模型自述，可早于揭晓）；第二层“候选框命中/错误着色”（红/绿，必须晚于金色虚线 `gt_bbox`）。硬门控：揭晓前候选框只允许灰/青。

### B. M5 / M6 需从 `eval_results.json` 读取的展示标签与字段清单

展示标签（`items[].showcase_tag`，仅从冻结实验挑选，不改汇总）：
- `opening_candidate` —— 开场投票 + 核验 + 揭晓 + 复查主案例（`split=full_eval`、候选数 ≥2）。
- `positive_case` —— 改对样例（配对 gain）。
- `regression` —— 退化/改错样例（配对 loss）；无则用同错、漏检或无目标误报替代，禁止虚构。
- `failure_boundary` —— 候选漏检 / 无目标误报 / 解析失败边界。

每条 item 需读：`id`、`run_id`、`is_mock`、`model_id`、`config`、`source_image`、`thumb_rel_path`、`img_width/img_height`、`query_en/query_zh`、`gt_bbox`、`candidates[].label/.bbox/.crop_rel_path`、`conditions[]`、`checks[][2]`（状态+可靠度）、可选 `evidence`、`predictions.{A,B,C,D,E,E_fixed,W,R}.{label,error,seconds,tokens,reviews}`、复查组 `predictions.{E,E_fixed}.review{label,reason,crop_rel_path,before,after}`。
排序/权重导出：`policy.rank` 的 `weights`、`order`、`scores`。
汇总层（`summary`）：`full_eval.*.{n,acc,miou,seconds,tokens,reviews,error_rate}`、`no_target.*.{reject,false_alarm,error_rate}`、`paired.{gain,loss,both,neither,delta_pp,ci95_pp,images}`、`coverage`、`by_category.<cat>.*`。

### C. 待 M2 回填的占位变量清单（回填前禁止写死任何数值）

| 占位符 | v2 字段路径 |
|---|---|
| `{{A_label}}` | `items[opening].predictions.A.label` |
| `{{C_label}}` | `items[opening].predictions.C.label` |
| `{{E_label}}` / `{{E_fixed_label}}` | `items[opening].predictions.E/E_fixed.label` |
| `{{changed_or_not}}` | `predictions.D.label` 是否 == `predictions.E.label` |
| `{{A_acc}}` / `{{C_acc}}` | `summary.full_eval.A.acc` / `summary.full_eval.C.acc` |
| `{{n_desc}}` | `summary.full_eval.E.n` |
| `{{n_images}}` | `summary.paired.images` |
| `{{gain}}` / `{{loss}}` | `summary.paired.gain` / `summary.paired.loss` |
| `{{delta_pp}}` | `summary.paired.delta_pp` |
| `{{ci95_pp}}` | `summary.paired.ci95_pp` |
| `{{E_cost_delta}}` | `summary.full_eval.E.seconds − .E_fixed.seconds`（或 tokens 差） |
| `{{E_false_alarm}}` | `summary.no_target.E.false_alarm` |
| `{{coverage}}` | `summary.coverage` |
| `{{failure_phenomenon}}` / `{{unrecoverable_info}}` | 反例 item 的 `error`/`checks`/`coverage`（人工核实前标“推测”） |
| `{{conclusion_sentence}}` | 依 `summary.paired.ci95_pp`/`delta_pp` 从三分支选一 |
| `{{run_id}}` | `eval_results.json.run_id` |

### D. 下游可直接接手的输入清单

- **M5**：《代码动画逐秒分镜与视觉规范.md》§1（安全区/字体/配色/双层门控）+ §3（三屏与状态机、字段清单）；直接作为骨架与 `data_bundle.js` 字段映射合同。
- **M6**：同文件 §1 配色 + §2 的 55s 逐镜表 → 生成 `timeline.json` / `subtitles.srt` / `animation.html` / `render_video.py --qc-only` 关键帧抽检点。
- **M7**：《展示总大纲与口播讲稿.md》的三分支结论句与占位符对照表 → 与 `eval_results.json` 口径对齐做事实一致性终审。

- **卡点与待总控协调项**：
  1. 老师选题 3 原件 PDF 密码保护、暂不可读，请提供可解版本以逐字核对硬性要求。
  2. 展示样本 `opening_candidate` 及全部统计数值需 M2 合入后按 §C 回填；正式展示以 `is_mock=false` 数据为准，Mock 仅排练。
  3. 建议 PR 分支：`feat/m4-storyboard`；合入后通知 M5/M6 以本视觉合同为准对齐。
