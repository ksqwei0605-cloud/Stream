# HANDOFF — 科研交接指南（2026-12-07 引导阶段检查点）

> ⚠️ **本文件已过期（最后更新 12-08 01:05，仍是 bootstrap 状态）。当前真实状态以以下文件为准**（都是最新的）：
> - `lab_state/IDEA_ITERATION_MATRIX.json` —— 14 个 Idea 的 V0-V5 迭代矩阵（真实进度）
> - `lab_state/LAB_STATUS.json` —— 全局阶段 + 发现 + 阻塞
> - `lab_state/DECISION_LOG.md` —— 全部决策（含 D009 纠偏、D010 torch 事故）
> - `lab_state/SUPERVISOR_FEEDBACK_STATUS.json` —— IRIG 监察状态
> - `reports/INTERIM_FINDINGS.md` —— 中期发现（V2 修订版）
>
> **当前真实状态速览（2026-12-09）**：
> - 已探索 8 个 Idea（H001/H002/H005/H006/H008/H010/H011/H015），均在 V0/V1 阶段，无 V0-V5 完成；H005/H006/H010 已由独立审稿人降级为「负方向迹象」。
> - 核心发现：帧选择维度「uniform 强」是 V0 窄结论（非闭合）；H015 量化免费（2.22x/4x）是唯一正结果。
> - 独立监察（IRIG，`supervision/`）+ 审稿人机制已真实运转（17 份报告回应、审稿人独立性坐实）。
> - 当前阻塞：I09（跨模态）卡 torch 版本（已降回 2.8.0，正在降 torchvision）；H008 V1 已出「目标定位零增量」。
> - **新会话恢复第一步**：读 `RESEARCH_PROTOCOL_V2.md` + 上面的 4 个当前状态文件，不要信本文件其余 bootstrap 内容。

> 给一个完全没看过历史对话的新 Chief Scientist：读完本文件 + 指向的局部文件，即可接管实验室。

## 一、实验室总体目标与授权边界

- 项目：M3-Agent（流式音视频长期记忆图 + 问答）。
- 核心科学问题：写入时看不到未来查询、存储受限的流式环境中，如何保留支持未来跨事件/跨实体/跨模态推理的证据？
- 授权：常规科研决策权已委托 Chief Scientist（详见 `LAB_CHARTER.md` §2）。不得擅自购买付费服务、泄露凭据、伪造结果、提前全量评测、在用户叫停后继续。
- 唯一审批节点：全部初始 Idea 探索完成后，再询问是否全量评测。

## 二、当前总体科研进度

- **阶段**：BOOTSTRAP（引导完成，尚未启动首个实验）。
- 14 个初始 Idea（I01–I14 → H001–H014）已注册，优先级已排（见 `lab_state/IDEA_REGISTRY.json` 与 `LAB_STATUS.json`）。
- 知识库已完整读取：`14_benchmark_idea_pool`（14 个 Idea + BENCHMARK_MAP/CORRECTIONS/MODEL_AND_API_PLAN）、`00_strategy`（PROJECT_CONTEXT/LOCAL_PROJECT_AUDIT）。
- 尚未跑任何实验。所有"预期结果"仍是假设。

## 三、Idea 状态表

| ID | 源 | 名称 | 优先级 | 状态 |
|---|---|---|---|---|
| H001 | I01 | 四信号视觉 Token 压缩 | P0(tier1) | DESIGNING |
| H010 | I10 | 最近目击核验旧状态 | P0(tier1) | UNSTARTED |
| H005 | I05 | 粗到细门控自适应深度 | P0(tier1) | UNSTARTED |
| H002 | I02 | 静态证据锚点 | P1 | UNSTARTED |
| H006 | I06 | 字幕-画面双通道定位 | P1 | UNSTARTED |
| H011 | I11 | 多轮指代与出处 | P1 | UNSTARTED |
| H012 | I12 | 主动提醒时机 | P1 | UNSTARTED |
| H003/H004/H007/H009/H013 | — | 其余 | P2 | UNSTARTED |
| H008/H014 | — | 目标裁剪/环境声 | P3(有条件) | UNSTARTED |

## 四、当前最重要的科研发现（来自审计，非本轮实验）

1. 记忆预算 99.3% 被 3072 维 float64 向量占据（49.18MB/49.54MB），"节点数/边数"不是有效容量指标。
2. 在线前缀按 `node_id` 截断（非因果），有未来信息泄漏 + 假性遗忘两个方向缺陷。
3. voice/img 节点无时间戳；实体等价硬并查集不可撤销。
4. 图 27/62 vs 字幕 43/62 不是压缩对照，是两套信息系统对照。

## 五、已否证方向

- 无（本轮尚未实验）。仅一条工程结论：换 hf-mirror 无法加速下载，瓶颈是服务器出口带宽 ~10MB/s（见 DECISION_LOG D002）。

## 六、活跃实验与恢复命令

- **远程实验（2026-12-07 夜启动，整夜跑）**：
  - tmux 会话 `h001v1`：H001 V1 帧级对比，dev 50 视频/250 题，5 策略(uniform/recent/diff/random/semantic)，**8B 主 reader**。
  - 检查：`tmux ls`；`tail -f /root/autodl-tmp/M3Agent-Research-Lab/runs/h001_v1_e003_dev50_8b.log`
  - 结果：`/root/autodl-tmp/M3Agent-Research-Lab/runs/h001_v1_e003_dev50_8b.json`（跑完有 `结果写入` 标记）。
- **远程**：模型下载脚本 `/root/autodl-tmp/models/download_models.sh` 继续顺序下载（35B-A3B 已完成，32B 下载中，30B/27B 排队）。检查：`du -sh /root/autodl-tmp/models/*`。

## 七、代码与 GitHub 状态

- 本地仓库：`D:\M3Agent-Research-Lab`，main 分支，已首次提交。
- GitHub：SSH 密钥（`~/.ssh/id_ed25519`）确认映射 `ksqwei0605-cloud`；**私有仓库尚未创建**（gh 未安装，缺 API token；git 传输层已可用）。
- 服务器：github.com/huggingface.co 直连被墙，代码同步用 scp/rsync。

## 八、待完成审查任务

- 无（Gate 1 假设审查需在实验开始前逐 Idea 做）。

## 九、尚未验证的科学假设

- H001：组合信号(变化+语义+覆盖)在同 token 预算下优于单信号（I01 §1）。
- H010：旧证据+最近可见证据 优于 旧证据+最新帧。
- H005：先摘要答+门控下钻 在固定预算下优于固定 k。

## 十、下一批任务与优先级

1. 【P0】构建公共实验框架 `core/`：统一 VLM 调用器(Qwen3-VL 4B/8B)、StreamingBench 前缀取帧数据加载器、MCQ 评估器、budget 记账。
2. 【P0】H001 首个 smoke run（StreamingBench Real-Time 视觉，20 视频，G=64，uniform/diff/semantic/dominance 四臂）。
3. 【P1】建立探索集/开发集/封存测试集划分 + data_manifest。
4. 【P1】创建 GitHub private 仓库（需安装 gh 或获取 token）。

## 十一、必须阅读的科研文件

- `LAB_CHARTER.md`（宪章）
- `lab_state/LAB_STATUS.json`、`RESOURCE_REGISTRY.json`、`IDEA_REGISTRY.json`、`TASK_QUEUE.json`
- 知识库：`D:\ObsidianNote\...\research\14_benchmark_idea_pool\`（README/BENCHMARK_MAP/CORRECTIONS/EXECUTION_GUIDE + 各 Ixx）
- 审计：`00_strategy\LOCAL_PROJECT_AUDIT.md`（十条硬事实，尤其第 9 条补充）

## 十二、新会话启动和恢复步骤

1. 读本文件 + `LAB_CHARTER.md` + `lab_state/LAB_STATUS.json`。
2. 连服务器：`ssh -p 27158 root@connect.weste.seetacloud.com`（本机 id_ed25519 已配免密）。
3. 查整夜实验是否完成：`tmux ls`；`tail /root/autodl-tmp/M3Agent-Research-Lab/runs/h001_v1_e003_dev50_8b.log`；结果在 `runs/h001_v1_e003_dev50_8b.json`。
4. 查模型下载：`du -sh /root/autodl-tmp/models/*`。
5. 收结果 → 配对统计（bootstrap CI）→ 判定帧级结论是否成立 → 决定 V2（patch 级诊断）。

## 十三、当前已知错误与注意事项

- 服务器 SSH 偶发 DNS 解析失败（`Could not resolve hostname`），重试即可。
- 服务器 `vllm` import 报错（未确认可用）；首选 transformers 直接加载。
- huggingface_hub 的 brotli 已升级到 1.2.1（否则 hf-mirror 下载崩溃）。
- 服务器带宽 ~10MB/s 封顶，大模型下载慢是常态。

## 十四、哪些工作绝对不需要重新进行

- 知识库与审计文档的读取（已完整沉淀到本目录的状态文件）。
- 服务器环境/数据/模型盘点（已写入 RESOURCE_REGISTRY.json）。
- 实验室目录结构、宪章、Agent 角色定义（已建好）。

## 十五、是否允许进入全量评测阶段

**否。** 全部初始 Idea 尚未探索完成，禁止全量评测与封存测试集访问。
