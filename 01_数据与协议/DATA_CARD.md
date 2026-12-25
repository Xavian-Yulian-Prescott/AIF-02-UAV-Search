# DATA_CARD｜RefDrone × VisDrone2019-DET 离线评测基准（AIF-02 v2）

本文档记录 `01_数据与协议/` 下离线评测子集的公开来源、许可协议、原始规模、分层抽样规则、坐标校验、质量检查与已知局限，供实验模块（M2）与报告模块（M3、M7）直接引用。

---

## 1. 数据来源与版本

| 组成部分 | 公开来源 | 核验标识 / 版本 | 用途 |
| --- | --- | --- | --- |
| 指称表达与框标注 | [sunzc-sunny/RefDrone（Hugging Face）](https://huggingface.co/datasets/sunzc-sunny/RefDrone) | 仓库 commit SHA `ac85a66e1731c3f06749b475a19f5fb25e2622cc`（`lastModified: 2026-05-22`）；MDETR 格式 JSON（`train`/`val`/`test`） | 提供英文指称描述、`xywh` 目标框与 `empty` 无目标标记 |
| 关联论文与代码 | [arXiv:2502.00392](https://arxiv.org/abs/2502.00392) / [sunzc-sunny/refdrone](https://github.com/sunzc-sunny/refdrone) | arXiv `2502.00392v3`（首次提交 `2025-02-01`，修订在线日期 `2025-11-24`） | 方法背景与标注格式定义 |
| 原始无人机图像与目标框真值 | [VisDrone/VisDrone-Dataset（GitHub）](https://github.com/VisDrone/VisDrone-Dataset) | `VisDrone2019-DET`（`val` 548 张、`test-dev` 1,610 张）；本机下载镜像为 [ultralytics/assets v0.0.0](https://github.com/ultralytics/assets/releases/tag/v0.0.0) | 提供原始静态航拍 JPEG 图像与 `annotations/*.txt`（用于同类干扰计数、遮挡与截断核对） |

### 原始文件校验和（SHA256）

所有原始下载文件均存放于 `.gitignore` 已忽略的 `01_数据与协议/raw_downloads/`，不提交至 Git：

| 文件名 | 字节数 | SHA256 |
| --- | ---: | --- |
| `RefDrone_train_mdetr.json` | 13,027,978 | `cfe7222234b2c9fd95a184102561cb790ca9ab3913bd71bf809d1eb0f7e08000`（与 Hugging Face LFS OID 一致） |
| `RefDrone_val_mdetr.json` | 2,613,340 | `7a1563d238500446b0886ddbe541b0401667a978df89f377659c7d7df69d54aa` |
| `RefDrone_test_mdetr.json` | 3,287,485 | `b670d85d6b3c44120deaec4e66f481b1a63d2f638411542e865512b57626d4cc` |
| `VisDrone2019-DET-val.zip` | 81,638,851 | `abeea063037e5d20398837deb11084e652402a34ddf4f207bdf541a6f2a35ef9` |
| `VisDrone2019-DET-test-dev.zip` | 311,251,787 | `b28a94b06dfd9e36ce77ff8155fb82b9d2c030f198a76105933bd56c6ea6a68d` |

---

## 2. 许可协议与合规说明

1. **RefDrone 标注与代码**：Hugging Face 数据卡（`cardData.license`、`metadata_Croissant.json`）与 GitHub README 均明确声明为 **Creative Commons Attribution 4.0 International（CC BY 4.0）**（允许在署名条件下共享与改编）。
2. **VisDrone2019-DET 原图**：官方 GitHub 仓库 `VisDrone/VisDrone-Dataset` **未包含独立 `LICENSE` 文件**（GitHub API 返回 `license: null`，`/LICENSE` 返回 HTTP 404）；其官方下载站（`aiskyeye.com`）由天津大学 AISKYEYE 团队维护，检索结果与学术通行说明表明其面向学术研究与非商业教学使用并要求引用原论文。部分第三方镜像站点对衍生包装标注了不同 CC 协议，本基准不以其替代原始授权声明。
3. **本基准使用范围**：仅用于西北工业大学《人工智能前沿》课程非商业教学与实验评测，保留原始署名，不混入任何未核实授权的第三方或课题组私有标注，不涉及个人身份识别标注。若后续公开发布或用于非教学用途，需另行向 VisDrone 原作者核实授权条款。

### 引用信息

- RefDrone: Zhichao Sun, Yepeng Liu, Zhiling Su, Huachao Zhu, Yuliang Gu, Yuda Zou, Zelong Liu, Gui-Song Xia, Bo Du, Yongchao Xu. *RefDrone: A Challenging Benchmark for Referring Expression Comprehension in Drone Scenes*. arXiv:2502.00392, 2025.
- VisDrone: Pengfei Zhu, Longyin Wen, Dawei Du, Xiao Bian, Heng Fan, Qinghua Hu, Haibin Ling. *Detection and Tracking Meet Drones Challenge*. IEEE TPAMI, 44(11):7380–7399, 2021.

---

## 3. RefDrone 原始全量规模与格式核查

通过本地脚本直接解析三份 MDETR JSON 核得：

| 官方划分 | 描述数（`images`） | 唯一原图数（`file_name`） | 标注记录数（`annotations`） | 单目标 | 多目标 | 无目标（`empty=true`） | 其中空描述无目标 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `train` | 13,022 | 6,407 | 47,557 | 4,101 | 8,238 | 683 | 0 |
| `val` | 1,428 | 534 | 4,741 | 439 | 982 | 7 | **7** |
| `test` | 3,432 | 1,595 | 12,105 | 1,148 | 2,128 | 156 | 0 |
| **合计** | **17,882** | **8,536** | **64,403** | **5,688** | **11,348** | **846** | **7** |

核查发现三项重要格式细节：

1. **顶层键名**：实际 JSON 文件顶层键为 `info`、`licenses`、`images`、`annotations`、`categories`（Hugging Face README 正文误写为 `"annotaions"`）。
2. **类别编号偏移（重要）**：JSON 顶层 `categories` 数组使用 0 起始编号（`0: pedestrian` … `10: others`），但实际 `annotations[].category_id` 使用与 VisDrone 原始 `annotations/*.txt` 第 6 列一致的 **1 起始字符串编号**（`'1': pedestrian`、`…`、`'9': bus`、`'10': motor`，空目标为 `-1`）。本地核验中 `val` 439/439、`test` 1,148/1,148 条单目标框均以 **1 起始类别编号** 在 `IoU ≥ 0.9` 下精确匹配到 VisDrone 原始 GT 框。
3. **无目标（`empty`）与划分选择**：`RefDrone_val_mdetr.json` 的 7 条 `empty=true` 标注 `caption` 全为空串 `""`，不可用作指称题；`RefDrone_test_mdetr.json` 的 156 条 `empty=true` 标注全部包含有效英文描述，且涉及的 92 张原图与 `test` 单目标原图**零重叠**。官方 `train` / `val` / `test` 三者 `file_name` 之间均为零重叠。

---

## 4. 抽样协议与防泄露设计

脚本入口：`01_数据与协议/build_subset.py`（固定随机种子 `SEED = 2026`，纯确定性规则，不按展示效果或模型输出选题）。

### 4.1 划分与源图隔离

- `mve_30`（开发集，30 条）：取自 `RefDrone_val_mdetr.json` + `VisDrone2019-DET-val.zip`。
- `full_eval`（单目标留出测试集，200 条）：取自 `RefDrone_test_mdetr.json` + `VisDrone2019-DET-test-dev.zip`。
- `no_target`（原生无目标留出测试集，33 条）：取自 `RefDrone_test_mdetr.json` + `VisDrone2019-DET-test-dev.zip`。
- 全基准 **263 条样本对应 263 张互不重复的 VisDrone 原图**（每张 `source_image` 仅抽取 1 条描述，且跨集合严格零重叠）。
- **编号与路径中性化**：完成抽样后，使用 `seed=2026+1` 打乱样本顺序并分配中性编号 `s0001`–`s0263`；使用 `seed=2026+2` 打乱唯一原图顺序并分配中性文件名 `images/i0001.jpg`–`images/i0263.jpg` 及 `thumbs/i0001.jpg`–`thumbs/i0263.jpg`。`id` 与图像相对路径均不含答案、集合划分、分层类别或 VisDrone 序列前缀（`0000` / `9999`）线索；原始文件名仅保留在元数据 `source_image` 中。

### 4.2 过滤与排除计数

为消除 RefDrone 半自动标注中“复数主语配单个目标框”的歧义，并防止 `full_eval`（单目标）与 `no_target`（无目标）之间出现单复数句式泄露，预登记排除复数主语/复数谓语（`are/were/have`）描述与空串描述，并单列排除全部多目标样本：

| 来源集合 | 多目标排除 | 空描述无目标排除 | 复数单目标排除 | 复数无目标排除 | 可用单数单目标（图数） | 可用单数无目标（图数） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `val` | 982 | 7 | 321 | 0 | 118（87） | 0（0） |
| `test` | 2,128 | 0 | 393 | 110 | 755（552） | 46（33） |

- `no_target` 目标区间为 30–50 条；在严格执行“单数表述 + 每张原图仅 1 条”后，`test` 唯一原图上限为 **33** 张，故如实保留全部 33 条，未用复数表述或同图重复描述凑数。（若后续需扩充，`test` 中尚有 13 条同图单数空标注及 110 条复数空标注。）

### 4.3 标签与主分层规则

脚本先依据英文原文 `query_en`（目标主句在空间介词前切分，避免把地标修饰如 `"building with a red roof"` 误计入目标属性）及 VisDrone2019-DET 有效目标框真值，为每条样本记录真实可用的全部标签（`tags`）：

- `color_attr`：目标主句含颜色/外观形容词。
- `part_or_feature_attr`：目标主句含服饰、部件、配饰、装载物或局部特征（如 `backpack`、`license plate`、`stroller`、`covered cargo area`、`container trailer`、`bright headlights`、`awning-tricycle` 等）。
- `spatial_relation`：描述含方位、方向或地标空间关系词（如 `left/right/top/bottom/center/corner`、`near`、`next to`、`in front of`、`intersection`、`viaduct`、`ramp`、`side of` 等）。
- `action_or_state`：含运动/姿态/停放动词（如 `walking`、`parked`、`turning`、`driving` 等）。
- `multi_distractor`：同一帧 VisDrone 有效标注中与目标同类（同 1 起始类别）实例数 **`vd_same_class_count >= 5`**。
- `composite`：同时具备目标属性（`color_attr` 或 `part_or_feature_attr`）与 `spatial_relation`。
- `category_only`：不含上述属性、空间与动作线索。

主层 `category` 按预登记优先级抽取（同一原图一经选中即锁定）：

- `mve_30`：`fine_attribute`（10，先 `part_or_feature_attr` 后纯 `color_attr`）→ `spatial_relation`（10，优先无属性且同类 `< 5`）→ `multi_distractor`（10，`same_class >= 5`）。
- `full_eval`：`fine_attribute`（50，先 `part_or_feature_attr` 后无空间关系的 `color_attr`）→ `spatial_relation`（50，无属性，优先同类 `< 5`）→ `composite`（50）→ `multi_distractor`（50，`same_class >= 5`）。
- `no_target`：全部 33 张唯一单数 `empty=true` 原图（`gt_bbox: null`）。

> **面积分层说明**：`bbox_area_px`、`bbox_area_ratio` 与 `scale_bucket`（采用 COCO 像素面积阈值：`small < 1024 px²`、`medium 1024–9215 px²`、`large >= 9216 px²`）以及 `vd_truncation`、`vd_occlusion` **仅用于事后分层评价**，不作为推理输入或抽样依据。

---

## 5. 实际子集分布统计

`dataset_manifest.json`（SHA256: `474e0775ac6eb6b6a361364d3c949b9cf7233f1be485d8f46f114f11dd5f757a`，`schema_version: 2`）共 **263 条**样本、**263 张**唯一原图：

### 5.1 集合与主分层

| 集合 | `fine_attribute` | `spatial_relation` | `multi_distractor` | `composite` | `no_target` | 合计 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `mve_30` | 10（部件/特征 8，纯颜色 2） | 10 | 10 | 0 | 0 | **30** |
| `full_eval` | 50（部件/特征 10，纯颜色 40） | 50 | 50 | 50 | 0 | **200** |
| `no_target` | 0 | 0 | 0 | 0 | 33 | **33** |

注：`RefDrone` 原生单目标描述以颜色+方位组合为主，部件级/局部特征描述数量有限（`val` 单数池 9 条、`test` 单数池 10 条），上表如实区分了部件/特征级与纯颜色级样本，未凭空补写题面未提及的属性（如行李架）。

### 5.2 事后评价维度（目标尺度、遮挡、截断）

| 集合 | `small` | `medium` | `large` | 无遮挡 (`occ=0`) | 部分遮挡 (`occ=1`) | 重度遮挡 (`occ=2`) | 未截断 (`trunc=0`) | 截断 (`trunc=1`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `mve_30` | 5 | 15 | 10 | 21 | 8 | 1 | 29 | 1 |
| `full_eval` | 35 | 125 | 40 | 151 | 45 | 4 | 185 | 15 |

### 5.3 多标签覆盖与类别、分辨率分布

- **`tags` 出现次数**：
  - `mve_30`：`spatial_relation` 23、`color_attr` 21、`composite` 16、`action_or_state` 14、`multi_distractor` 13、`part_or_feature_attr` 8。
  - `full_eval`：`spatial_relation` 151、`color_attr` 123、`multi_distractor` 89、`action_or_state` 78、`composite` 78、`part_or_feature_attr` 10、`category_only` 3。
  - `no_target`：`spatial_relation` 27、`color_attr` 9、`action_or_state` 8、`composite` 6、`category_only` 3。
- **目标类别（1 起始 VisDrone 类别）**：
  - `mve_30`：`car` 10、`pedestrian` 5、`awning-tricycle` 4、`truck` 3、`tricycle` 3、`bicycle` 2、`bus` 2、`van` 1。
  - `full_eval`：`car` 66、`bus` 59、`truck` 30、`van` 27、`pedestrian` 6、`awning-tricycle` 5、`motor` 4、`tricycle` 2、`bicycle` 1。
- **原图分辨率（263 张）**：`1400×788`（161）、`1400×1050`（35）、`1360×765`（34）、`960×540`（15）、`1916×1078`（14）、`1920×1080`（4）。
- **来源序列前缀核查**：`full_eval` 中 `9999` 序列 184 张（92.0%）、`0000` 序列 16 张（8.0%）；`no_target` 中 `9999` 序列 26 张（78.8%）、`0000` 序列 7 张（21.2%）；`mve_30` 全部来自 `val` 的 `0000` 序列。因推理输入路径已完全中性化，模型不可见序列前缀。

### 5.4 输出目录体积

| 路径 | 文件数 | 总大小 | 说明 |
| --- | ---: | ---: | --- |
| `01_数据与协议/dataset_manifest.json` | 1 | 0.33 MB | v2 统一数据契约清单 |
| `01_数据与协议/build_subset.py` | 1 | 51.2 KB | 可复跑抽样、翻译映射、校验与出图脚本 |
| `01_数据与协议/images/` | 263 | 43.89 MB | 原始未重编码 VisDrone JPEG 字节（供 M2 原图裁剪与检测） |
| `01_数据与协议/thumbs/` | 263 | 39.15 MB | 宽度 ≤ 1280px、JPEG 质量 80 轻量预览图（供离线网页打包） |
| `01_数据与协议/qa_gt_preview/` | 18 | 3.27 MB | 叠加金框、类别、尺度、遮挡与中英文题面的 QA 抽检图 |

---

## 6. 数据校验与目检结论

1. **坐标转换**：严格按 MDETR `[x, y, w, h]` → 原图像素 `[x1, y1, x2, y2]`（`x2 = x + w`, `y2 = y + h`）转换；`empty=true` 无目标统一填 `gt_bbox: null`（原始 `[0, 0, 0, 0]` 仅保留于 `orig_bbox_xywh` 溯源字段）。
2. **图像与合法性校验**：
   - 全量 `val`（534 张）与 `test`（1,595 张）共 2,129 张 RefDrone 引用原图在 VisDrone 压缩包中缺失数为 0、解码错误为 0、与 JSON 宽高不一致为 0。
   - 263 条选中样本导出后逐张解码校验宽高一致，非空 `gt_bbox` 100% 满足 `0 <= x1 < x2 <= img_width` 与 `0 <= y1 < y2 <= img_height`。
   - 全部 263 条 `thumbs/` 宽度均 ≤ 1280px（实测最大宽度 1280px）。
3. **跨集合防泄露与接口兼容校验**：
   - 直接调用 `02_实验代码与结果/policy.py` 的 `validate_splits(manifest["samples"])`：**通过**。
   - 直接调用 `02_实验代码与结果/team.py` 的 `assignments(manifest, ..., 3)`：生成 3 片盲测任务（78 / 78 / 77 条，共 233 条留出题），验证任务条目不含 `gt_bbox`、`split`、`category`、`query_zh`、`source_image`、`orig_empty`、`scale_bucket`、`tags`。
   - 运行 `python -m unittest discover -s "02_实验代码与结果" -p "test_*.py"`：14/14 通过。
4. **人工目检（`qa_gt_preview/` 全部 18 张）**：覆盖 `mve_30`（每层 2 张，共 6 张）、`full_eval`（每层 2 张，共 8 张）及 `no_target`（4 张），逐张核验确认 14 张正样本金框均精准包裹所指目标、无坐标偏移或缩放错位，底部 4 行说明栏无文字裁切；4 张 `no_target` 图像确无符合描述的目标。

---

## 7. 已知局限与标注噪声记录

为保持抽样零人工挑拣，以下在核查中发现的 RefDrone 原生数据特性未做主观篡改或手改真值框，如实记录供 M2 误差分析参考：

1. **开发集 `mve_30` 中发现的 2 例半自动标注语义偏差**：
   - `val:1114`（`The construction vehicle at the corner.`）：VisDrone 未标注挖掘机类别，RefDrone 将该描述绑定到了挖掘机铲臂旁的自行车框（`cid=3`），属原生标注噪声。
   - `val:1283`（`The small market stall near the bottom left corner.`）：目标框位于一辆装满橙红色水果的白色平板货车（`cid=6`）上，系道路边售货车辆被表述为小摊位。
2. **细粒度车型混用**：部分描述与 VisDrone 类别标签存在合理视觉邻近差异（如 `car` 与 `van`/`bus`、`motor` 与 `bicycle`、`tram` 归入 `bus`），属数据集固有口径。
3. **3 词修饰复数边界样例**：`test:2967`（`The black and blue buses in the image.`）因名词前存在 3 个修饰词（`black and blue`）绕过了正则复数过滤，保留于 `full_eval/fine_attribute`；其 `query_zh` 按原文忠实译为“画面中的黑蓝相间公交车。”。
4. **夜间低照度与重遮挡困难样本**：`full_eval` 含香港等城市夜间航拍图，如 `s0237`（`test:3414`，`occ=1`）目标极暗且被遮挡，属真实复杂场景挑战；不得据测试集结果事后剔除。
5. **非静态视角/动作局限**：全部样本均为静态单帧航拍图，不含连续视频动作或多视角几何配对，因此仅用于静态单图语言引导搜索评测。

---

## 8. 复现步骤

```powershell
# 前提：已按上表 SHA256 将 5 份原始文件置于 01_数据与协议/raw_downloads/
python 01_数据与协议/build_subset.py
python -m unittest discover -s "02_实验代码与结果" -p "test_*.py"
```

脚本每次执行均会重新校验 5 份原始文件 SHA256、清空并确定性重建 `images/`、`thumbs/`、`qa_gt_preview/` 与 `dataset_manifest.json`，并调用 `02_实验代码与结果/policy.py` 执行 `validate_splits()`。
