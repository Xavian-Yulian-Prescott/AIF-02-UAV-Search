# M5｜离线汇报

仓库根目录运行（Python 3.10+）：

```sh
python "04_互动网页Demo/build_review.py" --mock
python "04_互动网页Demo/build_review.py" --results "02_实验代码与结果/eval_results.json"
```

第一条生成 rehearsal.html，仅供合成案例排练，无成绩。第二条需 M1 清单和 thumbs/、M2 实测 JSON，输出 review_offline.html。两者均在本目录，双击即可投票，左右键翻页，F 全屏。正式模式重新核对全部留出题 ID、清单字段、统计与开场选区，选题需标记 opening_candidate、有至少两个候选，建议选择框不互相遮挡且字数合适的 2–4 候选题。打包器只内嵌该题和汇总，不能验证日志真实性。

这是四屏保底页。完整 M5 版沿用同一协议，增加真实裁剪对比、分层浏览、反例切换及投影验收，保留 index.html、data_bundle.js、build_offline_bundle.py、demo_offline.html 与 HANDOFF_M5.md。参见[口播与断网预案](../00_云端投喂包/选题3-开场与方案摘要.md)。
