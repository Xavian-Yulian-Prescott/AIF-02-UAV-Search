# M6 · 只多看一眼，应该看哪里？

## v3 放映版 · 5 分 08 秒

[全 AI 配音版 MP4](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/download/m6-v3-308s/M6-v3-full.mp4) · [纯配乐版 MP4](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/download/m6-v3-308s/M6-v3-score.mp4) · [完整离线放映包](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/download/m6-v3-308s/M6-v3-offline.zip) · [复现工程](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/download/m6-v3-308s/M6-v3-project.zip)

课堂放映建议下载完整离线包。解压后双击 **本机试看.html**。可以按章节跳转，或在同一画面切换两条声轨。两版共用 18,480 帧画面，均含中文字幕。短时演示仍可使用下方的 88 秒版或 55 秒版。

[分镜预览](v3/qc_v3_sheet.jpg) · [片尾署名](v3/片尾署名.jpg) · [数据和重建步骤](v3/README.md) · [交接回执](HANDOFF_M6.md) · [发布页](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/tag/m6-v3-308s)

## 88 秒与 55 秒实测版

[88 秒完整演示](实测版/只多看一眼_88s.mp4) · [55 秒课堂版](实测版/只多看一眼_55s.mp4) · [分镜预览](实测版/实测版分镜.jpg) · [复现说明](实测版/README.md) · [交接回执](HANDOFF_M6.md)

下载或克隆后，双击 [现场播放.html](实测版/现场播放.html)。单独携带时，复制此网页和两部同名 MP4 到同一目录。空格播放，F 全屏，数字键 1–5 切换章节。无需联网，中文字幕和配乐已内嵌，旁白留给现场。

88 秒版包括弯道白车、黄色公交车和 200 道单目标题的对照。55 秒版在第一题揭晓后结束，适配原讲稿。两版均为 1080p、60 fps。

---

## 早期 MOCK 排练版存档

以下说明及本目录原有脚本对应早期的静音排练版。正式放映和重建请使用上面的实测版。

### M6 · 只多看一眼，你会看哪里？

双击 animation.html 即可离线播放或拖动。内置的是程序绘制的停车场，常驻 MOCK 水印，只供排练。金色标注和最终正误由网页揭晓。合成案例的两处复查位置不同，最后选择相同，适合解释“看哪里”和“选谁”的区别。

## 本地导出

从本目录运行。需要 Python 3.10+、FFmpeg（含 libx264）、中文字体 Microsoft YaHei 或 Noto Sans CJK SC。默认用 Playwright。先检查每镜截图，确认字幕、框和编号再导出。

```sh
python -m pip install playwright pillow
python -m playwright install chromium
python render_video.py --qc-only
python render_video.py
```

也可以使用 Node.js 22+ 的 Canvas 后端。这次排练采用 Node 24、@napi-rs/canvas 0.1.100。两个后端执行同一段绘图代码，字体度量可能不同。

```sh
npm install --no-save @napi-rs/canvas@0.1.100
python render_video.py --backend canvas --qc-only
python render_video.py --backend canvas
```

检查 qc_frames/S1.png 到 S11.png。重点看编号避让、S3 关系线、S6 问号、S9–10 裁剪和 S11 青色决定。过长文字或无编号空位会停止导出。排练输出 output/mock.html、mock.srt 和 aif02_MOCK_55s.mp4。不要将排练片混入正式展示。

## 绑定真实数据

保留仓库内 02_实验代码与结果/policy.py。--images 指向含 thumbs 的数据根目录，复查图片相对结果文件。将下面的路径与样本 ID 换成冻结值；只有一条 opening_candidate 时可省略 --id。Canvas 后端同样可加 --backend canvas，真实图需要 Pillow。

```sh
python render_video.py --results ../02_实验代码与结果/eval_results.json --images ../01_数据集 --id SAMPLE_ID --qc-only
python render_video.py --results ../02_实验代码与结果/eval_results.json --images ../01_数据集 --id SAMPLE_ID
```

仅接收 schema_version=2、is_mock=false、完整汇总和单目标开场题。需至少两个候选、两个条件、两份有效复查记录及同尺寸正方形图。核对 summary、C/D 排名、选区与更新后的决定。缺图或失败不自动回退为合成素材。真实版取被复查条件和另一列作示范，排序用全部条件。数据契约没有参照物坐标，真实版只讲条件，不推测参照物位置。请复核所选样本确实适合讲解，尤其检查真实图的框位置、长条件、选区原因和现场读音。真实版页面内嵌图片，按数据许可控制分发。

正式输出 output/review.html、review.srt、aif02_topic3_principle_silent.mp4。核对 M5 的 run_id 与 id。可用下列命令复核和混入自有旁白。

```sh
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration output/aif02_topic3_principle_silent.mp4
ffmpeg -i output/aif02_topic3_principle_silent.mp4 -i narration.wav -map 0:v -map 1:a -c:v copy -c:a aac -af apad -shortest output/narrated.mp4
```

## 时间与视觉接口

timeline.json 是导出的时间源，单位秒。每镜 start、end、line 和 beats[].at 共同控制场景与字幕。调整后重新导出，使用 output 中对应的 HTML 与 SRT。源 animation.html 自带初始时间表供双击预览。可用 window.seekTo(23.5) 跳到指定时刻。S1–S11 对应已合入 M4 分镜；主版 00:30 插入，01:25 回网页。

候选 #8a99a6，当前关注 #77e2cd，证据图标 #4ade80、#ff6b6b、#f5b642。复查位置取 predictions[m].review.label，最终选择取 predictions[m].label。三值证据取 checks，区分权重与顺序从 policy.rank 导出。视频不以红绿框判定最终对错。
