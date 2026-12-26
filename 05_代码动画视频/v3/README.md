# 只多看一眼，应该看哪里？

AIF-02 航拍目标搜索 · M6 v3 · 05:08 · 1080p60 · myyy115922

| 文件 | 使用场景 |
| --- | --- |
| [全 AI 配音完整版](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/download/m6-v3-308s/M6-v3-full.mp4) | 直接播放，包含 16 段中文旁白、原声配乐和动作音效 |
| [纯配乐备用版](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/download/m6-v3-308s/M6-v3-score.mp4) | 现场口播，画面与字幕完全相同，只保留配乐 |
| [完整离线放映包](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/download/m6-v3-308s/M6-v3-offline.zip) | 两支 MP4、试看页、原始配乐、两份无损混音、字幕、分镜与校验文件 |
| [复现工程](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/download/m6-v3-308s/M6-v3-project.zip) | 含原声、航拍图、裁剪和代码，可在安装好依赖的电脑上离线重建 |

下载离线放映包并解压，双击 `本机试看.html` 即可播放。按 F 切换全屏，空格暂停或继续，左右键跳转 5 秒。可在同一播放位置换声。单独下载的两个英文名 MP4 可直接在播放器中打开。若使用仓库的 HTML，请把文件分别改名为 `只多看一眼_308s_全AI完整版.mp4`、`只多看一眼_308s_纯配乐备用版.mp4` 后放在此目录。

[看片说明](看片说明.md) · [片尾署名](片尾署名.jpg) · [精炼字幕](subtitles_v3.srt) · [时间轴](timeline_v3.json) · [验收结果](verification_v3.json) · [放映包文件摘要](SHA256SUMS-playback.txt)

## 从仓库重建

1. 使用含音源的复现工程可直接转到第 3 步。若只克隆仓库，从[项目音源发布页](https://github.com/Xavian-Yulian-Prescott/AIF-02-UAV-Search/releases/tag/v3-audio-assets)下载 `vo_shanshan_16shots.zip` 和 `flow_bgm_210s.wav`。
2. 在上一级 `05_代码动画视频` 解压配音包，确认 `v3_audio/vo/vo_01.wav` 至 `vo_16.wav` 与 `vo_manifest.json` 在同一目录。把配乐放入 `v3_audio/bgm/flow_bgm_210s.wav`。
3. 按[工程说明](工程说明.md)准备依赖，在本目录 PowerShell 下运行预检和重建。脚本按当前用户目录定位 ai-motion-creation 环境，也可通过 `-PythonExe` 指定对应解释器的完整路径。

```powershell
& './重建.ps1' -OnlyCheck
& './重建.ps1'
```

[冻结结果](record.json)含 233 道题的逐题判断和 5 个案例的坐标、证据与策略输出。完整仓库支持用 `-Rebind -OnlyCheck` 对原始清单和实验结果重新计算。M4 片尾名称为 **Qwen4-Max**，署名统一读取 [credits.json](../credits.json)。

![24 张最终成片关键帧](qc_v3_sheet.jpg)
