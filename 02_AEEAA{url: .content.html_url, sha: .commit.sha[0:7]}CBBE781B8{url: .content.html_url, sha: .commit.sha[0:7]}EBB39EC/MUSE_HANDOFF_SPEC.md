# AIF-02 选题 3｜M2 推理执行完整技术交接包（给 Muse）

日期：2026-12-25  
状态：与 `main` 分支中已验收的 M1（263 题公开基准）、`policy.py`、`team.py`、`build_review.py` 完全字段级对齐。

> **执行方案已锁定（勿改）**：
> - 候选检测：`IDEA-Research/grounding-dino-base`，类别词 `car / van / truck / bus / pedestrian / bicycle / motor`，输出 `candidates.json`（每图候选框 `[x1, y1, x2, y2, score, label]`，编号为字符串 `"1", "2", "3"...`），严禁触碰 `gt_bbox`。
> - VLM 推理：硅基流动 OpenAI 兼容 API（`https://api.siliconflow.cn/v1`，模型 `Qwen/Qwen2.5-VL-72B-Instruct`，具体 model slug 以平台核验为准），API Key 仅从环境变量 `OPENAI_API_KEY` 读取，不落盘、不进聊天。预算上限 ¥16 券（建议程序硬熔断设在 ¥15.0–¥15.5，超支立刻停下汇报）。
> - 执行顺序：先跑 `mve_30`（30 题开发集）验格式、覆盖率与真实费用 → 冻结 `settings.json` → 并发+断点续跑 233 题留出集（200 `full_eval` + 33 `no_target`）。
> - 回传产物：`eval_results.json`、`settings.json`、`crops/`、脱敏 `raw_logs/`、耗时与费用日志（不回传权重、不泄露 Key）。

---

## 1. `01_数据与协议/dataset_manifest.json` 完整结构说明

- **文件校验**：`schema_version: 2`，共 **263 条样本 / 263 张互不重复原图**（SHA256：`474e0775ac6eb6b6a361364d3c949b9cf7233f1be485d8f46f114f11dd5f757a`）。
- **顶层字段**：`schema_version`, `dataset_name` (`"RefDrone-VisDrone2019-DET-AIF02-v2"`), `source_url`, `image_source_url`, `image_mirror_url`, `paper_url`, `code_url`, `license`, `licenses`, `split_policy`, `samples`（长度 263 的数组）。
- **图片路径规则**：
  - `image_rel_path`（如 `"images/i0123.jpg"`）和 `thumb_rel_path`（如 `"thumbs/i0123.jpg"`，宽 ≤1280px）均**相对于 `01_数据与协议/` 目录**。
  - `id`（`"s0001"`–`"s0263"`）与文件名（`i0001.jpg`–`i0263.jpg`）均为固定种子打乱后的**中性编号**，不含任何划分或答案线索。
- **`split` 划分字段（严格三值，按 `source_image` 源图零跨集隔离）**：
  - `"mve_30"`：**30 条**（开发集：`fine_attribute` 10 / `spatial_relation` 10 / `multi_distractor` 10）
  - `"full_eval"`：**200 条**（留出单目标：`fine_attribute` 50 / `spatial_relation` 50 / `composite` 50 / `multi_distractor` 50）
  - `"no_target"`：**33 条**（留出原生无目标，`gt_bbox` 为 `null`）
- **单条样本完整字段（严格区分推理可见字段 vs 评测专用字段）**：
  - **推理端唯一允许读取的 5 个字段**：
    - `id` (`str`, 如 `"s0014"`)
    - `image_rel_path` (`str`, 如 `"images/i0123.jpg"`)
    - `img_width` (`int`, 原图像素宽)
    - `img_height` (`int`, 原图像素高)
    - `query_en` (`str`, 英文原描述，如 `"The car near the crosswalk on the right side of the image."`)
  - **严禁传给检测器或 VLM 的元数据/真值字段（仅用于事后校验与 `team.py merge` 评分）**：
    - `source_image` (`str`, VisDrone 原始文件名，263 条互不重复)
    - `split` (`"mve_30" | "full_eval" | "no_target"`)
    - `category` (`"fine_attribute" | "spatial_relation" | "multi_distractor" | "composite" | "no_target"`)
    - `tags` (`list[str]`)
    - `thumb_rel_path` (`str`)
    - `query_zh` (`str`, 仅用于课堂展示，**严禁传给模型**)
    - `gt_bbox` (`[x1, y1, x2, y2]` 原图像素 `xyxy`，当且仅当 `split == "no_target"` 时为 `null`)
    - 事后分析字段：`orig_split`, `orig_image_id`, `orig_ann_id`, `orig_empty`, `orig_category_id`, `orig_category_name`, `orig_bbox_xywh`, `orig_area`, `orig_iscrowd`, `tokens_positive`, `vd_same_class_count`, `vd_truncation`, `vd_occlusion`, `bbox_area_px`, `bbox_area_ratio`, `scale_bucket`。

---

## 2. `policy.py` 与 `team.py` 接口说明 + 五组提示词原文与 JSON Schema

### 2.1 `02_实验代码与结果/policy.py` 精确接口（严禁修改或覆盖）

- **常量**：
  - `METHODS = ("A", "B", "C", "D", "E", "E_fixed", "W", "R")`（8 个方法键必须齐全；其中 `D`、`W`、`R` 直接复用 `C` 的 `checks` 在 Python 本地算出，**零额外 API 调用**）
  - `VALUE = {"match": 1, "mismatch": -1, "unknown": 0}`
- **核心函数签名与硬约束**：
  1. `rank(labels: list[str], checks: list[list[list]], method: str = "D") -> dict`
     - `method` 仅限 `"C" | "D" | "W" | "R"`。
     - `labels` 为互不重复的非空字符串且不能为 `"NONE"`（统一用 `"1"`, `"2"`, ...）。
     - `checks` 为 `len(labels) × len(conditions)` 矩形二维数组，每个单元 `[state, r]` 必须严格满足：
       - `state in ("match", "mismatch", "unknown")`
       - `r in (0, 0.5, 1)`
       - **`(r == 0) == (state == "unknown")`**（`"unknown"` 必须配 `0`，`"match"`/`"mismatch"` 必须配 `0.5` 或 `1`，否则抛 `ValueError("invalid evidence")`）
     - 硬否决规则：某候选行含 `("mismatch", 1)` 则被否决；返回 `{"label": top if (top not in veto and scores[top] > 0) else None, "order": list[str], "weights": list[float], "scores": dict[str, float]}`。
  2. `choose_review(labels: list[str], checks: list[list[list]], fixed: bool = False) -> tuple[str, int | None] | None`
     - 无候选返回 `None`。
     - `fixed=True`（供 `E_fixed`）：返回 `(top[0], None)`。
     - `fixed=False`（供 `E`）：在前两名中按 `weights[j] * (1 - r) * (2 if (state != other[j][0] or state == "unknown") else 1)` 选最大优先级，返回 `(label, cond_idx)`（0-based），全部清晰时退回 `(top[0], None)`。
  3. `iou(a, b) -> float`：原图像素 `[x1, y1, x2, y2]`。
  4. `validate_splits(rows)`：校验 `split`、`id` 唯一性、`source_image` 零跨集泄露、无目标 `gt_bbox is None` 及所有框 `xyxy` 合法性。
  5. `score(row, key) -> tuple[bool, float | None]`：单题评分。
  6. `summarize(rows) -> dict`：**只接受留出集（`full_eval` + `no_target`），严禁混入 `mve_30`**，否则抛 `ValueError("held-out evaluation only")`。

### 2.2 `02_实验代码与结果/team.py` 精确接口与校验不变量

- **CLI 命令**：
  - 分片：`python team.py split <manifest> <settings> <workers> <folder>`（仅分发 `split != "mve_30"` 的 233 题；单机跑时 `workers=1` 生成 `job-1.json`）
  - 合并：`python team.py merge <manifest> <settings> <workers> <folder> [--opening SAMPLE_ID]`（生成校验后的 `eval_results.json`）
- **`settings.json` 必须包含的根字段与 `config` 键（缺一报错）**：
  ```json
  {
    "run_id": "sf_qwen25vl72b_v2_20261226",
    "model_id": "Qwen/Qwen2.5-VL-72B-Instruct",
    "config": {
      "code_version": "<git short sha>",
      "generator": "IDEA-Research/grounding-dino-base",
      "prompts_version": "v2.0",
      "resolution": "max_side_1280",
      "budget": "1_initial_full_plus_1_review_crop",
      "seed": 2026,
      "crop_size": 512,
      "retry_limit": 2
    }
  }
  ```
- **`team.py check_row(row)` 强制校验的不变量（违反则 merge 报错）**：
  1. `part-N.json` 保留 `job-N.json` 除 `jobs` 外的全部根字段，增加 `"is_mock": false` 和 `"items": [...]`；每条 item **只允许出现 6 个键**：`{"id", "candidates", "conditions", "checks", "evidence", "predictions"}`（严禁混入 `gt_bbox` 或 `split`）。
  2. `predictions` 必须恰好包含全部 8 个方法键 `A, B, C, D, E, E_fixed, W, R`。
  3. 通用字段：`{"label": str|None, "error": str|None, "seconds": float|None, "tokens": int|None, "reviews": 0|1}`。失败时 `error` 必须为非空字符串且 `label` 必须为 `None`；若 `C` 的共享核验失败，设 `checks=[]`，依赖组 `C/W/R/D/E/E_fixed` 全部写非空 `error`、`label=None`、`reviews=0`。
  4. `C/W/R/D` 无错时，`label` 必须与 `policy.rank(labels, checks, key)["label"]` 完全一致。
  5. `E` 与 `E_fixed` 额外包含 `"review"` 字段：
     - 无候选（`candidates == []`）时：`review=None`, `label=None`, `reviews=0`。
     - 有候选且无错时：`reviews=1`，`review = {"label": chosen_label, "reason": "<非空选区说明>", "crop_rel_path": "crops/<id>_<label>.jpg", "before": checks[i], "after": updated_row}`，`updated_checks` 替换第 `i` 行后调用 `rank(labels, updated_checks, "D")["label"]` 必须等于 `predictions[key]["label"]`。
     - **同区复用铁律**：若 `E` 与 `E_fixed` 选中的候选编号相同（`E.review.label == E_fixed.review.label`），**必须只调用 1 次 VLM 复查接口并复用完全相同的 `after` 和 `crop_rel_path`**，否则 `check_row` 会抛 `ValueError("same region: reuse the same observation")`。

### 2.3 五组协议（A / B / C / E & E_fixed）提示词模板原文（`prompts_version = "v2.0"`）

> **共用视觉输入约束**：
> - 初始整图（A / B / C）：将原图按长边 `≤1280px` 等比缩放后，在其上用统一醒目边框（如亮青色 2px 框 + 白底黑字小号角标 `1`, `2`, `3`...）绘出 `candidates.json` 中的全部编号框，**A / B / C 必须使用完全同一张编号图**；仅传英文 `query_en`，不传中文。
> - 独立上下文铁律：A、B、C、E(复查)、E_fixed(复查) 各自独立请求，严禁把前组输出放进后组对话历史。
> - 统一设置 `temperature=0`、`response_format={"type": "json_object"}`（若平台不支持则提取最外层 JSON 并做严格 schema 校验，失败重试最多 `retry_limit=2` 次）。

#### 协议 A（直接选号 Baseline）
- **输入图像**：编号整图（长边 ≤1280px）
- **System Prompt**：
```text
You are a precise aerial visual grounding assistant. Output valid JSON only, with no markdown fences or extra text.
```
- **User Prompt**：
```text
Look at the drone image with numbered candidate bounding boxes (labels: {candidate_labels_csv}).
Target description: "{query_en}"

Select the single candidate box number that best matches the target description. If no candidate box matches the description, return null.

Output JSON strictly in this schema:
{
  "label": "<one of the candidate number strings, or null if none matches>"
}
```
- **期望输出 Schema**：`{"label": "3"}` 或 `{"label": null}`。

#### 协议 B（详细任务经验长提示，单次自主选号）
- **输入图像**：与 A 完全相同的编号整图（长边 ≤1280px）
- **System Prompt**：
```text
You are an expert aerial drone visual grounding analyst. Output valid JSON only, with no markdown fences or extra text.
```
- **User Prompt**：
```text
You are given a high-altitude drone image with numbered candidate bounding boxes (labels: {candidate_labels_csv}).
Target description: "{query_en}"

Carefully apply these aerial grounding guidelines before making your single final choice:
1. Distinguish the target object from surrounding landmarks: modifiers attached to a reference landmark (e.g., "near a red roof building") describe the landmark, not the target itself.
2. Check object category first (car vs. van vs. truck vs. bus; pedestrian vs. bicycle vs. motor), then fine-grained appearance (color, roof/cargo/clothing/accessories), then motion or state (parked, driving, turning, walking).
3. Verify spatial relations carefully in image coordinates (left/right/top/bottom/center/corner, closest to, next to, in front of, at intersection, on the road/sidewalk).
4. In dense drone scenes with many similar distractors, compare all plausible candidates side-by-side and eliminate any candidate with a clear conflict.
5. Some queries describe a target that is NOT present in the image or not covered by any candidate box. Do NOT guess if no candidate genuinely satisfies the description—return null instead.

Output JSON strictly in this schema:
{
  "brief_reason": "<1-2 concise sentences explaining your decision>",
  "label": "<one of the candidate number strings, or null if no candidate matches>"
}
```
- **期望输出 Schema**：`{"brief_reason": "...", "label": "3"}` 或 `{"brief_reason": "...", "label": null}`。

#### 协议 C（结构化条件拆解 + 逐候选三值核验；D / W / R 零调用复用此结果）
- **输入图像**：与 A/B 完全相同的编号整图（长边 ≤1280px）
- **System Prompt**：
```text
You are a rigorous aerial visual verification engine. Decompose referring expressions into atomic verifiable conditions and evaluate every numbered candidate objectively. Output valid JSON only, with no markdown fences or extra text.
```
- **User Prompt**：
```text
You are given a drone image with numbered candidate bounding boxes (labels in exact order: {candidate_labels_json}).
Target description: "{query_en}"

Step 1: Decompose the target description into 2 to 5 concise, atomic, verifiable conditions (each bound to the target or its spatial relation to a reference object). Do not invent attributes not mentioned in the description.
Step 2: For EVERY candidate in the exact order {candidate_labels_json}, evaluate EVERY condition using strictly one of three states and reliability scores:
- ["match", 1] : clearly satisfies the condition
- ["match", 0.5] : partially visible / slightly blurry, appears to satisfy
- ["mismatch", 1] : clearly contradicts the condition
- ["mismatch", 0.5] : partially visible / slightly blurry, appears to contradict
- ["unknown", 0] : too small, occluded, or outside clear visibility to judge (NEVER guess match/mismatch when unclear)

Strict rules:
- state="unknown" MUST have reliability 0.
- state="match" or "mismatch" MUST have reliability 0.5 or 1.
- rows in "checks" and "evidence" MUST match the exact candidate order and length ({num_candidates}), and every row MUST have exact length equal to len(conditions).

Output JSON strictly in this schema:
{
  "conditions": ["<cond_1>", "<cond_2>", "..."],
  "checks": [
    [["match", 1], ["unknown", 0]],
    [["mismatch", 1], ["match", 0.5]]
  ],
  "evidence": [
    ["<short visible evidence <=12 words>", "<short evidence>"],
    ["<short evidence>", "<short evidence>"]
  ]
}
```
- **期望输出 Schema**：`conditions: list[str]`，`checks: list[list[[state, r]]]`，`evidence: list[list[str]]`。

#### 协议 E 与 E_fixed（等预算高清裁剪复查；两组必须使用完全相同的提示词）
- **裁剪生成规则（冻结一致）**：
  - 由 `policy.choose_review(labels, checks, fixed=False)`（供 `E`）与 `fixed=True`（供 `E_fixed`）分别得到 `(chosen_label, cond_idx)`。
  - 从**原始未压缩高清图**（`01_数据与协议/images/iXXXX.jpg`）围绕 `chosen_label` 的候选框中心截取**正方形裁剪窗口**：边长 `S = max(crop_size, int(2.5 * max(box_w, box_h)))`（且不超过 `min(img_width, img_height)`），越界则整体向图内平移保证正方形尺寸不变，最后统一缩放到 `crop_size × crop_size`（建议 `512 × 512`），在裁剪图内仅用亮青色细框标出该候选编号 `chosen_label`，保存到 `02_实验代码与结果/crops/<id>_<chosen_label>.jpg`。
  - **关键去重**：若 `E` 与 `E_fixed` 的 `chosen_label` 相同，直接复用同一次裁剪图与同一次 API 调用结果。
- **输入图像**：2 张图——图 1 为编号整图（全局上下文），图 2 为上述 `chosen_label` 的高清正方形局部/邻域裁剪图。
- **System Prompt**：
```text
You are a rigorous aerial visual verification engine performing a single high-resolution zoom-in review for one candidate. Output valid JSON only, with no markdown fences or extra text.
```
- **User Prompt**：
```text
You are reviewing candidate #{chosen_label} for the target description: "{query_en}"
Image 1 is the full drone image with numbered candidates for global context.
Image 2 is a high-resolution square zoom-in crop centered on candidate #{chosen_label}.

Below are the ordered conditions and the initial check records for candidate #{chosen_label}:
- Conditions: {conditions_json}
- Initial checks: {before_row_json}

Re-examine ALL conditions for candidate #{chosen_label} using the high-resolution crop (and global context if needed).
- Update any condition where the zoom-in crop gives clearer visual evidence.
- Keep the initial state and reliability unchanged for any condition that cannot be further verified from this crop (do NOT hallucinate occluded details).
- Allowed pairs ONLY: ["match", 1], ["match", 0.5], ["mismatch", 1], ["mismatch", 0.5], ["unknown", 0].

Output JSON strictly in this schema:
{
  "after": [["match", 1], ["match", 0.5]],
  "evidence": ["<short updated evidence>", "<short updated evidence>"]
}
```
- **期望输出 Schema**：`after`（长度严格等于 `len(conditions)`，每个单元满足 `policy.py` 合法值校验）与 `evidence`。随后深拷贝 `checks`，替换 `chosen_label` 所在行，调用 `policy.rank(labels, updated_checks, "D")` 写入 `predictions["E"]` / `predictions["E_fixed"]`。

---

## 3. `run_job.py` 接口规格（仓库尚未编写，请 Muse 按此实现）

1. **`02_实验代码与结果/src/detect_candidates.py`**：
   - `python detect_candidates.py --manifest <dataset_manifest.json> --images-dir <01_数据与协议> --out <candidates.json> [--box-threshold 0.25] [--text-threshold 0.25] [--max-candidates 20] [--nms-iou 0.7]`
   - 使用 `IDEA-Research/grounding-dino-base`，类别词 `car . van . truck . bus . pedestrian . bicycle . motor .`，输出 `{ "<id>": [{"label": "1", "bbox": [x1,y1,x2,y2], "score": 0.82, "det_class": "car"}, ...] }`，坐标裁剪到原图合法 `xyxy`。单独打印 `mve_30` 与 `full_eval` 候选覆盖率（仅日志，不入推理）。
2. **`02_实验代码与结果/src/run_job.py`**：
   - 模式一（`team.py` 兼容）：`python run_job.py --job <job-N.json> --candidates <candidates.json> --images-dir <01_数据与协议> --out <part-N.json>`
   - 模式二（开发集验收）：`python run_job.py --manifest <dataset_manifest.json> --split mve_30 --settings <settings.json> --candidates <candidates.json> --images-dir <01_数据与协议> --out <mve30_results.json>`
   - 必支持参数：`--concurrency 4`（遇 429 指数退避）、`--resume`（按 `<out>.checkpoint.jsonl` 逐题原子落盘断点续跑）、`--budget-limit-cny 15.5`（触达阈值立即停下保券）、`--crops-dir`、`--raw-logs-dir`。
   - 233 题留出集最简闭环：`team.py split ... 1 runs/final` → `run_job.py --job runs/final/job-1.json --out runs/final/part-1.json --resume --concurrency 4` → `team.py merge ... 1 runs/final` 自动完成 `check_row` 全量校验与 `eval_results.json` 汇总。

---

## 4. 评测指标定义（100% 对齐 `policy.py`）

- **单目标（`full_eval`）**：由 `label` 回查 `candidates` 框，命中当且仅当 `error is None` 且 `iou(pred_box, gt_bbox) >= 0.5`；失败或 `label=None` 记未命中、IoU=0。汇总 `n`, `acc`, `miou`, `error_rate`, `seconds`, `tokens`, `reviews`。
- **无目标（`no_target`，`gt_bbox is None`）**：`reject = mean(error is None and label is None)`（**报错不计正确拒答**）、`false_alarm = mean(error is None and label is not None)`、`error_rate = mean(error is not None)`，不算 IoU。
- **主对比配对（`summary["paired"]`，`E` vs `E_fixed` on `full_eval`）**：`gain`、`loss`、`both`、`neither`、`delta_pp = 100*(gain-loss)/N`，按 `source_image` 整组 2,000 次重采样（`seed=2026`）给出 `ci95_pp = [draws[49], draws[1949]]`。
- **附加项**：`coverage`（至少 1 个候选与 `gt_bbox` 的 `IoU >= 0.5` 的比例）与 `by_category`（四层分列 8 组聚合）。

---

## 5. 参数冻结清单

- **已硬冻结（不可改）**：`schema_version=2`；8 方法键 `A/B/C/D/E/E_fixed/W/R`；`IoU >= 0.5`；重采样 `seed=2026`、2000 次；`policy.py` 权重、否决规则 `("mismatch", 1)` 与 `r in {0, 0.5, 1}`；`IDEA-Research/grounding-dino-base` + 7 类别词；硅基流动 `Qwen2.5-VL-72B-Instruct`（`https://api.siliconflow.cn/v1`，≤¥16 券）；初始编号图长边 `≤1280px`；A/B/C 共用同一张编号图；E/E_fixed 同图同中心正方形裁剪、至多 1 次复查、同候选必复用同一次观测；严禁泄露 `gt_bbox`/`query_zh`/`split`/`category` 给推理端。
- **`mve_30` 验收后立即冻结写入 `settings.json`**：检测器 `box_threshold` / `text_threshold` / `nms_iou` / `max_candidates`（建议 15–20）；`crop_size`（建议 `512`）与窗口倍率（建议 `2.5×`）；`prompts_version="v2.0"`、`temperature=0`、`retry_limit=2`、精确 `model_id` 与 `code_version`。
