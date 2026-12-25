# M5｜离线汇报

仓库根目录运行（Python 3.10+）：

```sh
python "04_互动网页Demo/build_review.py" --mock
python "04_互动网页Demo/build_review.py" --results "02_实验代码与结果/eval_results.json"
```

第一条生成 rehearsal.html，仅供合成案例排练，无成绩。第二条需 M1 清单和 thumbs/、M2 实测 JSON，输出 review_offline.html。两者均在本目录，双击即可投票，左右键翻页，F 全屏。正式模式重新核对全部留出题 ID、清单字段、统计与开场选区，选题需标记 opening_candidate、有至少两个候选，建议选择框不互相遮挡且字数合适的 2–4 候选题。打包器只内嵌该题和汇总，不能验证日志真实性。

这是四屏保底页。完整 M5 版沿用同一协议，增加真实裁剪对比、分层浏览、反例切换及投影验收，保留 index.html、data_bundle.js、build_offline_bundle.py、demo_offline.html 与 HANDOFF_M5.md。参见[口播与断网预案](../00_云端投喂包/选题3-开场与方案摘要.md)。

## 三屏互动演示（Mock 骨架）

从仓库根目录进入 `04_互动网页Demo/`。原有 `build_review.py`、`review.template.html` 和上面的四屏用法保持不变。三屏版独立运行。开场节奏来自 `00_云端投喂包/选题3-开场与方案摘要.md`。

### 直接预览

- 双击 `index.html`，同目录保留 `styles.css`、`app.js`、`data_bundle.js`。也可只复制并双击 `demo_offline.html`。使用近期桌面版 Edge 或 Chrome，无须服务器、联网、登录、字体下载或浏览器安全设置变更。
- 预览包中 `data_bundle.js` 来自 `mock_data_bundle.js`。所有画面、运行成本和统计数值均为合成演示。检查右上红标“MOCK 骨架预览，非真实实验结果”。不得作为实测数据展示。放大图仍有标识。
- `F` 进入或退出全屏，`Space` 步进，`←` / `→` 切屏。演示保持 16∶9，建议浏览器缩放 100%。现场按节奏手动切换，等待投票时不会自动超时。只有揭晓后才开放统计与口径页。

| 建议时间 | 操作和核对点 |
| --- | --- |
| 0–10 秒 | 主图固定。点框、编号按钮或数字键记录一次现场选择，可选“无匹配”、重投或跳过。未选时按空格等同跳过。 |
| 10–20 秒 | 对比 A 与 C。点核验表单元格，查看三值、可靠度和可选短证据。此时没有真值或判分。 |
| 20–30 秒 | 揭晓投票和 A、C。金色虚线及 GT 只用于有目标样本。无目标不绘制标注。 |
| 30 秒后 | 继续按空格看 D 的排序，再看 E_fixed 与 E 的复查位置、裁剪、变化与最终选择。点裁剪或“放大”查看细节，Esc 关闭。再次按空格进入统计，也可在揭晓后直接按 →。 |
| 统计与反例 | 切换方法、分类和无目标统计。按全部、改对、退化或同错筛选，点样本回到该题揭晓步骤。可重投。第三屏可切换反例，或回到原开场题。 |

### 正式数据准备与打包

在 `04_互动网页Demo/` 中运行。只用 Python 3.10+ 标准库，所有路径由脚本所在目录定位。下面的 PowerShell 命令使用本机约定的虚拟环境，其他机器可将 `$exe` 指向可用 Python 的绝对路径。

```powershell
$exe = Join-Path $env:LOCALAPPDATA 'ai-motion-creation\venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $exe)) {
    $exe = Join-Path $env:LOCALAPPDATA 'Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\ai-motion-creation\venv\Scripts\python.exe'
}
& $exe -X utf8 .\build_offline_bundle.py
```

1. 准备 `../01_数据与协议/dataset_manifest.json` 及 `thumbs/`，以及 `../02_实验代码与结果/eval_results.json` 及 `crops/`。清单应含数据名称、来源、许可和 samples。缩略图须是未加答案的完整画面，方向与原图一致，按原图 xyxy 等比映射。接受 PNG、JPG、JPEG。复查图按 `review.crop_rel_path` 从实验目录读取，要求同尺寸正方形。两组复用同一区域时使用相同图像字节。不会用主图或合成图补缺失裁剪。
2. 依照根目录 v2 契约。使用布尔 `is_mock=false`、同一 `run_id`、`model_id`、含 `budget` 的 `config`、全部留出题和对应 `summary`。记录输入分辨率、裁剪尺寸、生成器和版本等信息。唯一开场题标为 `opening_candidate`，属于 `full_eval`，至少两个候选，各方法无运行错误。候选 label 为正整数字符串。无目标 `gt_bbox=null`。NONE 保存为 `label=null, error=null`。错误用 `label=null` 与非空 error，禁止把错误当拒答。
3. 打包前核对清单 ID、同图隔离、原图坐标、条件矩阵、选择与复查记录、成本、统计和图片。若有 `manifest_sha256` 则一并核对。缺文件或校验失败时命令返回非零，保持原有预览，勿将旧文件当成新结果。检查错误信息中的样本 ID 和字段。不要在配置、题面、错误文本或图片中夹带密钥、私人路径或身份信息。脚本无法证明模型执行、图片来源或授权的真实性。
4. 成功后会替换 `data_bundle.js` 和 `demo_offline.html`。先核对终端提示、页面“离线真实推理记录”、run_id 及开场题，再比对 summary 和实际裁剪。若需恢复预览，先保存正式产物，再执行 `& $exe -X utf8 .\build_offline_bundle.py --mock`，它会用合成包覆盖这两个生成文件。修改网页源码后也要重新打包以更新单文件。

### 统计与断网验收

- 页面只读 `window.AIF02_DATA`。前端不请求 JSON，也不发送推理请求。主图和复查图由 `assets` 中的本地 data URI 提供。打包端按输入记录核对 `summary`，页面直接使用它。D 权重按已知符合数 p、不符数 n 计算 `1 + 4pn / max(1,p+n)²`，可靠度为启发式数值。
- 分母为全部单目标留出描述。预测框回查候选，IoU ≥ 0.5 算命中，漏检保留，错误按零 IoU。E 相对 E_fixed 的改对、退化和同错仅筛选单目标。净变化与按源图分组重采样的 95% 区间以百分点报告。无目标误报、正确拒答和运行错误单列。缺失成本或不可估计的区间显示“未测”。
- 断开网络，分别在 1280×720 与 1920×1080 全屏重放两种入口。检查投票、跳过、重投、上一步、快捷键、揭晓前锁定、无目标、运行失败、放大、同选区复用与标签避让。打开浏览器开发者工具的网络面板，重新加载，确认无 HTTP(S) 依赖。样本切换前后核对 run_id、分母、配对值和各方法汇总不变。
- Mock 可用 S-001 复核改对，S-002 复核退化，S-003 复核候选未覆盖，S-004 复核共用裁剪，S-006 复核共享核验失败，S-007 和 S-008 分别复核无目标误报与拒答。正式包不得沿用这些合成样本。长文本和样本列表可在面板内滚动，标签过密无安全位置时页面会明确提示。
- 可在任一有图步骤的开发者工具控制台运行下段只读检查。三个值为标签数、标签相交或碰框数、标签超界或文字截断数。后两项应为 0，另需目视确认框与原图目标对齐。

```js
(() => {
  const scene = document.querySelector('#large') || document.querySelector('.scene');
  const frame = scene.getBoundingClientRect();
  const tags = [...scene.querySelectorAll('.tag')];
  const all = [...tags, ...scene.querySelectorAll('.box')];
  let collisions = 0, clipped = 0;
  for (const el of tags) {
    const a = el.getBoundingClientRect();
    if (a.left < frame.left || a.right > frame.right || a.top < frame.top ||
        a.bottom > frame.bottom || el.scrollWidth > el.clientWidth + 1 ||
        el.scrollHeight > el.clientHeight + 1) clipped++;
    for (const other of all) {
      if (other === el) continue;
      const b = other.getBoundingClientRect();
      if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom) collisions++;
    }
  }
  return [tags.length, collisions, clipped];
})()
```
