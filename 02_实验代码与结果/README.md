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

## 多人分担推理额度

`team.py` 是离线分题、校验和合并工具。它不生成候选或调用模型。M2 仍需实现并小样本验收统一的 run_job.py。M1 清单就绪后，在本目录运行。下列 3 为参与正式推理的人数，可改为 1 或其他正整数。

1. 创建本地 settings.json，只含 run_id、model_id、config。config 至少提供 code_version、generator、prompts_version、resolution、budget、seed、crop_size、retry_limit；以实际冻结版本或文件摘要记录，不能填密钥、账号或私人路径。每位成员单独核实能执行同一版本。清单以中性文件名和字符串 id 标识，无按答案命名的目录。
2. 执行 `python team.py split ../01_数据与协议/dataset_manifest.json settings.json 3 runs/class01`。目标目录必须不存在。开发集不分发，按源图分组，整组留在一人处。任务只含必要输入和版本记录，真值、中文、分层不下发。另发对应图像，确保所有人拿到相同版本。不得把任务元数据作为模型提示。
3. 各成员使用[跑数提示词](../分工提示词/并行跑数.md)。每份 part-N.json 保留 job-N.json 根层元数据，删除 jobs，增加布尔 is_mock=false 和 items。每条只交 id、candidates、conditions、checks、可选 evidence 和 predictions。按总控 v2 保存，review.before 和 after 是更新前后完整的该行检查数组。没有候选时两种 review 都是 null。失败要保留 error，不能冒充无目标。路径按 crops/part-N/ 隔离。运行器的职责包括保证相同区域的同一次读图只执行一次。
4. 将各份 part-N.json 放回 runs/class01，裁剪图按相对路径归档。在评测结束后选有代表性的完整题代替下面的 SAMPLE_ID。执行 `python team.py merge ../01_数据与协议/dataset_manifest.json settings.json 3 runs/class01 --opening SAMPLE_ID`。省略 --opening 可只汇总统计；工具不覆盖既有文件。只接受完整且同配置的所有分片；按 ID 重新附真值、验证策略、重算全局统计。将核对后的 eval_results.json 放到本目录，供 M4–M7 使用。
5. 分片工具只能核对记录，无法证明实际模型和图像相同。保留脱敏版本凭据，抽查输入和日志。不同电脑耗时不可直接解释成算法差异，优先比较同题配对成本，注明硬件差异。无统一模型时由一人跑正式组，其余人用各自额度负责开发、测试或汇报。
