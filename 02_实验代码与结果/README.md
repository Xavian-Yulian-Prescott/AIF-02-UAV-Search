# M2｜实验与复现

在仓库根目录运行 `python -m unittest discover -s "02_实验代码与结果" -p "test_*.py"`。Python 3.10+，工具仅依赖标准库。见[总控协议](../00-总控方案与数据契约.md)。

已提供 policy.py 与测试。M2 仍需接入候选生成、模型和裁剪，保存 src/、eval_results.json、crops/、EXPERIMENT_REPORT.md、脱敏 raw_logs/ 与 HANDOFF_M2.md。严禁提交密钥。接口示例（先将本目录加入 Python 模块搜索路径）：

```python
from policy import rank, choose_review, validate_splits, summarize
labels = ["1", "2"]
checks = [[["match", 1], ["unknown", 0]], [["match", 1], ["match", .5]]]
for key in ("C","D","W","R"):
    print(key, rank(labels, checks, key))
for fixed in (False, True):
    print(choose_review(labels, checks, fixed=fixed))
```

同一份冻结 checks 分别供两种复查策略选择。返回 (编号, 条件下标)，下标从 0 起，None 表示无重点条件；无候选返回 None。两个策略使用完全相同的复查提示，条件下标仅供选区解释。先深复制矩阵，各自替换所选行有新证据的项，再调用 rank(..., "D")。禁止后一组看到前一组的结果。

区分权重为 1+4pn/(p+n)²（p、n 是已知符合和不符的个数，无已知票取 1）。得分是带可靠度的有符号加权和除以列权重和。复查优先级是列权重 × (1−可靠度) × (与竞争候选有分歧或未知时取 2，否则取 1)。并列按 D 排名、再按列顺序。全部清晰时退回首名。D 的可靠度与 W/R 消融使用同一明确冲突否决规则。

先对清单全部样本调用 validate_splits；开发集逐题用 score(row, key) 核对。正式文件仅含留出集，写入 data["summary"] = summarize(data["items"])。按 0–1 保存比率，delta_pp 和 ci95_pp 用百分点。配对区间按源图 2000 次百分位重采样，种子 2026，小样本与稀少不一致对须注明不稳定。报告需区分同图多描述。
