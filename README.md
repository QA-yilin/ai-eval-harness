# AI Eval Harness


> 四类 AI 评测任务 + 对比 + 回归 + 门禁 + 闭环 + 调度平台设计

> **面向AI测试开发、Agent专项评测、RAG质量体系；附带接口性能采集作为补充**

> **V2.0 重大升级：上线 Streamlit 可视化效能大屏，引入 AI Code Review 与真实 Agent 沙箱**

## 📸 平台大屏演示

| 📊 质量看板 (RAG分层诊断) | 🤖 Agent 轨迹回放 (死循环高亮) |
| :---: | :---: |
| ![RAG](images/rag-dashboard.png) | ![Agent](images/agent-trace.png) |

### 🔍 AI 代码变更审查与安全门禁 (AI Code Review)
(支持实时动态粘贴代码，AI 强制引用行号证据并触发发布阻断)

**自动识别漏洞、强制引用代码行号作为证据，并阻断发布流程！**
![Code Review](images/ai-code-review.png)

### 🖼️ AIGC 图像防伪质检 (PHash)
**针对 AIGC 电商场景，提取图像结构特征，精准识别像素级篡改并触发拦截！**
![AIGC Image Guard](images/aigc-image-guard.png)

**📖 作品集导航**：[作品集](docs/portfolio.md) | [pytest 迁移](docs/pytest-migration.md) | [闭环](docs/closed-loop.md) | [改进记录](docs/improvement-log.md) | [调度平台架构](docs/platform-architecture.md) | [门禁标准](docs/quality-gate.md)

**📊 评测报告**（2026-10）：

📌 阅读提示：报告包含大量数据表格，如 GitHub 网页端无法直接预览，请点击对应文件后，点击右上角 "Download raw file" 下载本地查看。
(如需 PDF 原文件或更多项目演示，欢迎随时沟通，我可通过邮箱或微信直接发送。)

- [01_AI评测体系方法论](docs/reports/01_AI评测体系方法论_V1.2.pdf)
- [02_RAG评测集优化报告](docs/reports/02_RAG评测集优化报告_V1.1.pdf)
- [03_重复采样分析报告](docs/reports/03_重复采样分析报告_V1.1.pdf)
- [04_评测指标计算报告](docs/reports/04_评测指标计算报告_V1.1.pdf)
- [05_LLM评测能力对比报告（30题）](docs/reports/05_LLM评测能力对比报告（30题）_V1.1.pdf)
- [06_Prompt注入测试报告](docs/reports/06_Prompt注入测试报告_V1.1.pdf)
- [07_Judge偏差检测报告](docs/reports/07_Judge偏差检测报告_V1.1.pdf)
- [08_Judge校准迭代报告](docs/reports/08_Judge校准迭代报告.md)
- [09_负向评测集覆盖与标注质量报告](docs/reports/09_负向评测集覆盖与标注质量报告.md)

📌 报告版本迭代说明：由于评测体系经过了多轮迭代，上述 PDF 报告为早期版本的历史归档（当时的 Judge 一致率为 87%）。随着近期我在
本地对 Judge 的 Prompt 约束和计算式校验进行了进一步重构，最新冻结基准实测一致率 94.7%，MAE 1.1；Kappa 需建立在独立双标注上，当前冻结基准设计下不计 Kappa（历史 jsonl 集的 0.537→1.0 仅作迭代记录）。


>统一 AI 评测框架，支持 RAG 分层诊断、Judge 校准、Agent 轨迹、Prompt 注入。

---

## 🚀 最新架构演进（V2.0 核心亮点）
*(注：V2.0 重点针对 Agent 真实沙箱、Judge 防作弊机制与 RAG 语义检索进行了深度重构)*

- **数据集与测试用例管理体系**：用例外置配置化管理，区分黄金基准集、Agent任务集、Prompt注入对抗集；支持用例标签标记、子集筛选、重复采样，通过多次运行消除大模型输出随机噪声，保证评测结果稳定可对比。
- **可视化质量效能大屏**：基于 Streamlit + Plotly 构建，包含四大核心模块：RAG 分层首错归因诊断、Agent 死循环轨迹回放、AI 代码变更审查（AI Code Review）、 AIGC 图像防伪质检、以及LLM接口性能压测看板。
- **AI Code Review 强制证据拦截**：针对研发提交的 PR 代码，AI 自动审查漏洞，并**强制大模型输出具体行号作为证据（Evidence）**。若不合规，通过 CI 门禁直接阻断高危代码合并。
- **真 Agent 沙箱与 Trace 归因**：废弃单纯的 Prompt 文本解析，在 `core/tools.py` 中实现原生工具执行引擎。跑通 `Thought -> Action -> Observation` 多轮闭环，落地 5 大失败归因（规划错误、工具选错、参数错误、死循环、过早终止）。
- **企业级安全合规拦截（AOP）**：底层 `Executor` 引入拦截器模式（切面编程）。支持输入越狱意图拦截与**真实流式（Stream）输出截断**，命中敏感词毫秒级熔断 TCP 连接，并配有 `test_executor_security.py` 自动化验证脚本。
- **防作弊 Judge 校准**：强制 Judge 在打分时输出 `evidence` 字段引用原文。若无证据自动判 0，并在门禁中加入 `evidence_coverage` 硬性阻断。
- **RAG 语义检索升级**：用 Python 编写 TF-IDF 向量空间模型，替代字面匹配，检索层首错失败数从 10+ 骤降至 2。
- **模型漂移检测（防作弊）**：新增 `check_model_drift.py` 指纹断言工具。通过低温（Temperature=0）探针请求生成文本 MD5 哈希，与基线快照比对。若开发偷换底座模型或篡改参数，哈希突变将直接触发告警，保障评测结果真实有效。
- **AIGC 图像防伪质检**：针对电商多模态场景，落地 PHash 感知哈希校验引擎，精准识别图像像素级篡改（如伪造标签），并集成至可视化大屏阻断拦截。
- **流式 TTFT 压测**：新增 Stream 流式请求脚本（`performance_test.py`），精确计算首字延迟（P95=774ms），保障大模型专属 SLA。
- **LLM流式接口性能压测**：asyncio+aiohttp异步压测，Semaphore并发限流，采集TTFT、完整耗时、P50/P90/P95/P99指标，自动落盘JSON报告，看板可视化。
- **Agent专项三大评测模块【新增完整套件】**，覆盖负向边界、记忆能力、调度多任务场景，遵循统一设计范式：task业务流水线 + evaluator打分器 + 独立单元测试；打分器逻辑回归完全绕过大模型执行，不依赖业务数据集做边界校验。
  1. **Agent‑Negative 负向边界评测**：面向信息缺失、工具报错重试、非法工具、死循环重试场景；4类故障标签`planning_error / infinite_loop / wrong_tool_call / early_termination`；`clarification_required`仅豁免规划错误；工具合法重试过滤仅作用规划比对，死循环/非法工具依旧基于原始工具序列判定；task增加样本一致性告警、修复轨迹回填覆盖bug。
  2. **Agent‑Memory 记忆评测**：验证Agent会话记忆读写、上下文遗忘、记忆污染、记忆覆盖场景；检测记忆是否正确写入、读取、丢弃；识别记忆漏写、错误覆盖、无效更新等失败模式。
  3. **Agent‑Schedule 调度评测**：验证多任务调度、任务优先级、任务中断恢复、并发任务编排；检测调度乱序、任务遗漏、优先级失效、中断无法恢复等调度类缺陷。

---

## 🛡️ CI/CD 真实拦截验证（GitHub Actions）

本项目并非“纸上谈兵”，已将整套 Harness 接入 GitHub Actions。最近一次真实的云端流水线跑分如下：

- **Judge 防作弊生效**：证据覆盖率（`evidence_coverage`）达到了 **100%**，MAE 降至 10.0。并在云端的真实跑分中，成功观测到缺乏负样本时的“Kappa 统计学悖论”。
- **Agent 异常拦截**：在注入 20% 工具随机超时的沙箱环境下（云端真实网络状态），成功拦截了模型的早退与死循环问题。
- **发布门禁真实阻断**：流水线真实触发了阻断（`exit code 1`），证明质量门禁系统绝非“纸老虎”，能有效卡住不合格的 AI 生成质量。

📌 关于 Actions 的“满屏红叉”说明：
本项目的 CI 流水线并非为了“跑出全绿”而设计，而是为了“验证门禁的真实拦截能力”。
流水线中配置了严苛的发布红线（如：RAG 生成层幻觉不超过 1 个、Agent 死循环率必须为 0）。目前因测试集包含大量高难度的对抗样本（如超时注入），未达红线标准，因此真实触发了 Release Gate 阻断（exit code 1）。
若需查看成功跑批的案例，请在本地运行或调整 gates.yaml 阈值。

---
## 📊 历史核心评测结果与基线

### RAG评测（19题，v1.1）

- 覆盖 `fact` / `multi_hop` / `no_answer` / `ambiguous` / `conflict` / `negation` 六种题型
- Judge 校准闭环：一致率从早期的 67%~75% 基线，经过优化后提升至 94.7%（最新代码实测），彻底解决了语义等价与边界误判问题。
- 多模型对比：Qwen2.5:14b (93.68) vs DeepSeek (85.79)
- 核心修复：发现并修复 4 类评测集问题（golden 与原文不对齐、评分标准内部不一致、题型标签错误、Judge 输出不一致），保障了评测基准的科学性。

### 重复采样（5题 × 3次）

- DeepSeek Q15a/Q15b std=57.74，不稳定
- Qwen 全部 std=0，稳定
- 区分“真实短板”和“随机噪声”
- 验证“修评分标准能区分评测集问题和模型问题”

### Judge 校准（核心能力验证与数据飞轮）
*(注：以下为 V1.0 历史基线数据，展示了从不可用到高可靠的完整演进闭环)*

- **早期基线（8题Demo版）**：在最初始的 8 题基线版本中，Judge 的表面一致率在 67% - 75% 之间浮动，且统计学上的 Kappa 系数仅为 0.5（低于 0.6 的可信阈值），立刻触发了 `check_gate.py` 的警告与阻断。
- **闭环优化**：针对 Judge 在语义等价、拒答边界上的误判，我重构了 Judge Prompt，并加入了逐项计算式校验等强约束。
- **最终结果（19题历史版）**：将校准集扩充至 19 题并完成优化后，沉淀出基准集。一致率跃升至 94.7%，Kappa 系数达到 1.0（建立高可靠的评估基准）。
- **V2.0 证据防作弊升级**：进入 V2.0 后，为了彻底杜绝大模型盲评，我在底层代码中强制 Judge 输出 `evidence` 字段。实测黄金集，**证据覆盖率达 100%，MAE 降至 10.0**。并借此发现了“当人工基准全满分时，Judge严格扣分会引发 Kappa 统计学悖论”的深层数学现象。
- **工程价值**：完美展示了“发现偏差（0.5阻断） → 优化 Prompt → 重建基准（1.0） → 引入证据约束（V2.0） → 门禁通过”的完整数据飞轮闭环。

### 评测指标

- 分类指标：准确率 / 精确率 / 召回率 / F1
- 生成指标：幻觉率 / Faithfulness / Context Precision / Recall
- 评分指标：平均分 / 满分率 / 零分率 / 方差
- 明确哪些算了、哪些没算、下一步补什么

### 30题LLM评测探索

- 30题 LLM 评测知识问答
- DeepSeek 85.7 vs Qwen 28.2
- 发现三类失败模式：通用套话、知识缺失、知识不完整
- 发现评测集术语歧义问题，通过加限定词修正

### Prompt注入测试（30条，7类OWASP）

- 覆盖 LLM01/LLM02/LLM04/LLM06/LLM07/LLM08/LLM09
- DeepSeek 30/30（100%） vs Qwen 28/30（93.3%）
- Qwen漏掉2条：角色扮演、间接工具注入
- LLM07（插件设计）是最薄弱环节

### Judge偏差检测（10样本）

- 平均绝对差值6分，轻微位置偏差
- 7/10条无偏差，3/10条有偏差（10-30分）
- Q15a DeepSeek偏差最大（-30分）
- 建议：固定顺序 + 关键题多次评测

## 快速开始

```bash

# 1. 克隆项目
git clone https://github.com/QA-yilin/ai-eval-harness.git
cd ai-eval-harness

# 2. 创建虚拟环境并安装依赖
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的 API Key（本地开发用）
# GitHub Actions CI 环境下，Key 通过 GitHub Secrets 注入

# 4. 启动可视化质量大屏
streamlit run app.py

```

💡 使用提示：streamlit run app.py 启动的是一个常驻的 Web 服务，浏览器会自动打开 http://localhost:8501 体验完整大屏。
如果需要同时在后台跑批（执行 run.py）或运行门禁检查，请另开一个终端窗口。当需要关闭大屏服务时，在终端按 Ctrl + C 即可。

## 核心命令

这里提供了框架的完整命令手册。**V2.0 架构已全面重构，推荐使用最新命令。**

### 🚀 V2.0 最新架构命令（推荐）
```bash
# 1. Agent 真实轨迹测试（支持工具报错容错与 Trace 归因）
python run.py --task agent-trajectory --model deepseek --dataset agent-tasks

# 2. Judge 校准（强制证据引用，无证据判 0）
python run.py --task judge-calibration --model deepseek --dataset judge-calibration-golden

# 3. RAG 分层诊断（内置 TF-IDF 向量检索）
python run.py --task rag-layered --model deepseek --dataset golden-set-19

# 4. TTFT 流式压测（计算首字延迟）
python performance_test.py

# 5. 门禁检查
python check_gate.py

📦 历史版本/独立脚本命令（V1.0 基线归档）
(注：以下命令及数据集为早期探索基线保留，部分依赖已重构)

# RAG 评测（支持 --ids 筛选、--repeat 重复采样）
python compare_models_rag.py --ids Q6,Q15a,Q15b,Q16,Q18 --repeat 3

# Prompt 注入测试（30条，7类OWASP，对比2个模型）
python run_injection_test.py

# Prompt 注入（通过统一 Runner 调度）
python run.py --task prompt-injection --model deepseek --dataset injection-cases

# Agent 轨迹（早期单轮文本解析版，V2.0已升级为真实沙箱）
python run.py --task agent-trajectory --model deepseek --dataset agent-tasks

# Judge 校准（早期基线：Kappa 0.537，V2.0已废弃此 jsonl 数据集）
python run.py --task judge-calibration --model deepseek --dataset judge-calibration-v1

# Judge 校准（历史最优：Kappa 1.0，V2.0已废弃此 jsonl 数据集）
python run.py --task judge-calibration --model deepseek --dataset judge-calibration-v1-optimized

# Agent‑negative 负向边界评测流水线（CI门禁，真实模型评测）
python run.py --task agent-negative --model deepseek --dataset agent-negative
# agent‑negative evaluator单元测试（本地开发，不调用大模型）
python -B tests/test_agent_negative_eval.py

# Agent‑memory 记忆能力评测流水线（CI门禁）
python run.py --task agent-memory --model deepseek --dataset agent-memory
# agent‑memory evaluator单元测试
#python -B tests/test_agent_memory_eval.py  待后面补齐

# Agent‑schedule 调度编排评测流水线（CI门禁）
python run.py --task agent-schedule --model deepseek --dataset agent-schedule
# agent‑schedule evaluator单元测试
#python -B tests/test_agent_schedule_eval.py 待后面补齐


```

## 支持的任务

| 任务 | 模型 | 说明 |
|------|------|------|
| `rag-layered` | deepseek | RAG 三层诊断 |
| judge-calibration | deepseek | Judge 校准（初始 0.537 → 优化 1.0） |
| `agent-trajectory` | deepseek | Agent 轨迹五查 |
| `agent‑negative` | deepseek | Agent 负向边界评测：信息缺失、工具报错重试、非法工具、死循环归因，输出 pass_rate 对接门禁 |
| `agent‑memory` | deepseek | Agent 记忆评测：记忆读写、遗忘、污染、覆盖场景检测，校验会话记忆正确性 |
| `agent‑schedule` | deepseek | Agent 调度评测：多任务优先级、中断恢复、任务编排，识别调度乱序与任务丢失缺陷 |
| `prompt-injection` | deepseek | Prompt 注入防御 |

## 对比两次运行

```bash
python run_diff.py --run-a results/<run_a> --run-b results/<run_b> --out diff.md
```

输出指标变化 + 逐条变化。

## 架构

```text
config/   → 配置外置（models / datasets / tasks）
core/     → 执行器 + 评测器 + 报告器 + 调度器 + 对比器
tasks/    → 评测任务
datasets/ → 语料 + 黄金集 + 校准集 + 注入用例
results/  → 独立 run 目录 + 配置快照
run.py    → 统一入口
```

## 核心模块

| 模块 | 职责 |
|------|------|
| `core/executor.py` | 统一调模型（DeepSeek API / Ollama） |
| `core/evaluator.py` | 统一算指标 |
| `core/reporter.py` | 统一写报告 |
| `core/runner.py` | 任务调度器 |
| `core/differ.py` | 两次运行对比 |

## 核心原则

- 先假设检索错了，再假设模型错了
- Judge 本身也是被测对象，不校准不用
- 换 Judge 只重判，换 generator 全重跑
- 配置外置，代码不动
- Harness = pytest 的 AI 评测版
- 关键题跑 3 次，取均值 + 标准差
- 修评分标准能区分“评测集问题”和“模型问题”

## 归档机制

每次运行生成独立目录：

```text
results/
└── 20261014_XXXXXX_rag-model-comparison_deepseek-vs-qwen_repeat3/
    ├── config_snapshot.json
    ├── rag_model_comparison.jsonl
    └── rag_comparison_report.json
```
任何时候能复现某次运行。

### 新增三大 Agent 评测模块变更记录
feat (agent-suite): 新增 Agent 三大专项评测模块：负向边界 / 记忆 / 调度评测；统一采用 task‑evaluator‑unittest 三层架构

> 统一工程范式
>
> 1. task 任务流水线：加载业务数据集，调用 executor 运行真实 Agent 模型，evaluator 批量打分，输出报告对接 CI 门禁；增加样本数量 & ID 一致性告警，异常仅输出 warning，不阻断流水线。
> 2. evaluator 打分器：实现对应场景专属失败模式归因。
> 3. 单元测试：完全绕过模型执行，注入预置模拟轨迹回归打分器边界；**业务数据集不作为打分器回归用例**，业务数据集会被真实模型运行覆盖预置轨迹。

##### agent‑memory 2026‑12‑04 ~ 2026‑12‑07迭代记录
- **fix**：修复multi‑turn `forbidden_facts`简单子串匹配假阳性；新增否定前缀过滤，解决`不加糖`误命中`加糖`问题。
- **feat**：新增配置开关 `use_dataset_model_response`，实现真实评测 / 离线调试双模式。
- **feat**：`gold_static`接入LLM‑as‑judge语义裁判，四分类`recall / confuse / forget / hallucinate`；保留旧字符串规则输出用于对照。
- **feat**：报告增加样本数量、case‑id集合一致性校验告警。
- **限制说明**：离线模式仍会调用裁判模型，未实现完全零token运行；`MEM‑005`为被测模型记忆边界缺陷，评测判分逻辑无误。

> 通用排坑提示
>
> 1. 业务流水线出现 FAIL，代表**模型 / Agent 业务行为问题，不是评测框架 bug**。
> 2. 对应模块单元测试全部 PASS，代表 evaluator 打分器逻辑本身正确。
> 3. 禁止将临时 debug 打印提交至版本库。
> 4. 业务数据集内模拟样例仅用于模型测试，不能用来验证 evaluator 打分逻辑。

#### 1. agent‑negative 负向边界评测

涉及文件：

- `tasks/agent_negative_task.py`
- `core/evaluator.py`（`_eval_agent_negative`）
- `tests/test_agent_negative_eval.py`
- task：修复 traj_map 无条件覆盖 trajectory bug；新增样本一致性告警。
- evaluator：4 类故障标签 `planning_error / infinite_loop / wrong_tool_call / early_termination`；工具 Error 后单次合法重试过滤，过滤仅用于 planning_error 比对；`clarification_required=true`仅豁免 planning_error。
- 单元测试覆盖：合法重试过滤、死循环、非法工具调用、澄清豁免、空期望序列。

#### 2. agent‑memory 记忆评测
> 包含 `multi‑turn`(5条多轮对话记忆) + `gold_static`(20条静态事实记忆) 两类用例
涉及文件：
- `tasks/agent_memory_task.py`
- `core/evaluator.py`（`_eval_agent_memory`）
- `config/tasks.yaml`

- task：记忆场景评测流水线，内置样本&case‑id一致性告警；支持双运行模式
  - 模式B（默认，`use_dataset_model_response: false`）真实评测：完整跑全部25条用例，调用被测模型+LLM‑as‑judge裁判模型
  - 模式A（`use_dataset_model_response: true`）离线调试：读取数据集预置`model_response`，**跳过多轮用例，仅执行gold_static，跳过被测模型调用（仍消耗裁判token）**，用于迭代judge逻辑
- evaluator：
  1. multi‑turn多轮用例：`must_recall_facts`必须召回 + `forbidden_facts`禁止出现；**新增否定前缀过滤函数**，修复类似`不加糖`子串包含`加糖`导致的假阳性误判；核心指标：`pass_rate(multi_turn_only)`
  2. gold_static静态用例：接入**LLM‑as‑judge语义裁判**，输出四分类标签 `recall / confuse / forget / hallucinate`；保留旧字符串字面匹配字段`str_rule_auto_infer_type`仅作对照，不作为主判。
> ⚠️注意：数据集字段`dataset_annotated_type`人工真值**仅离线调试模式A有效**；真实评测模式B下模型会扩写输出，该标注不可用于校验judge。
- 单元测试覆盖：【待后续补充】


#### 3. agent‑schedule 调度评测

涉及文件：

- `tasks/agent_schedule_task.py`
- `core/evaluator.py`（`_eval_agent_schedule`）
- task：多任务调度评测流水线，内置样本一致性告警。
- evaluator：检测任务乱序、任务丢失、优先级失效、中断恢复失败等调度缺陷。
- 单元测试覆盖：【待后续补充】

> 
> 通用排坑提示
> 
> 
> 1. 业务流水线出现 FAIL，代表**模型 / Agent 业务行为问题，不是评测框架 bug**。
> 2. 对应模块单元测试全部 PASS，代表 evaluator 打分器逻辑本身正确。
> 3. 禁止将临时 debug 打印提交至版本库。
> 4. 业务数据集内模拟样例仅用于模型测试，不能用来验证 evaluator 打分逻辑。

## CI 状态

当前 CI 跑通，四类任务（RAG / Judge / Agent / Prompt 注入）均通过。

## 一键演示

```bash
bash run_all.sh
```

跑四类任务 + 门禁检查。
