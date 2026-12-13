# 历史数据迁移抽样核对工具（活动与互动记录）

本仓库是 ClawHunt 工单 3247（【S4-UAT-024】会员空间平台 · 历史数据迁移抽样核对：活动与互动记录）的交付物。
它在一套**完全虚构的脱敏测试数据**上，对「迁移前源库」与「迁移后目标库」的活动记录、互动记录做抽样比对，
并检查迁移后的会员健康分是否确实使用了这些历史互动记录，最终产出核对记录（CSV / Markdown）与分级问题清单。

> 全部数据均为程序生成的虚构数据（企业名形如「星澜科技（虚构001）」、联系人形如「虚构联系人-001」），不含任何真实企业或个人身份信息。

## 一、依赖与运行环境

| 项 | 说明 |
| --- | --- |
| 运行时 | Python 3.11+（已在 3.11.9 验证） |
| 第三方运行时依赖 | 无，核对逻辑仅用标准库（json / csv / datetime / random / argparse） |
| 测试依赖 | pytest 8.x（已在 8.3.4 验证） |
| 数据库 | 不依赖；数据以 JSON 快照提供，便于脱敏与复现（对应真实部署中从 PostgreSQL 导出的核对快照） |

安装（仅测试需要）：

```text
python -m pip install -r requirements.txt
```

## 二、目录结构

```text
repo/
  README.md
  requirements.txt
  pytest.ini
  src/
    main.py                     # 命令行入口：python -m src.main ...
    migration_audit/
      config.py                 # 抽样数量、时间容差、活动类型别名等配置
      loader.py                 # 数据加载与必需字段校验
      sampling.py               # 固定种子确定性抽样
      diff.py                   # 字段级比对原语与分级
      activity_audit.py         # 活动核对（报名/签到/类型/时间）
      interaction_audit.py      # 互动核对（企业/联系人/类型/时间/记录人）
      healthscore_stub.py       # S2-IMP 健康分接口桩（含/不含历史互动重算）
      healthscore_audit.py      # 健康分是否使用历史互动的检查
      issues.py                 # 问题清单聚合与分级
      report.py                 # CSV 与 Markdown 证据输出
      pipeline.py               # 端到端管线
      cli.py                    # 参数解析
  scripts/
    generate_fixtures.py        # 生成虚构源数据 + 迁移后数据（故意埋点）
  data/
    source/                     # 迁移前源数据（activities_source.json / interactions_source.json）
    migrated/                   # 迁移后数据（activities_migrated.json / interactions_migrated.json / health_scores.json）
  tests/                        # pytest 用例（含反向对照）
  docs/evidence/                # 运行日志与核对证据（CSV / Markdown / JSON / log）
```

## 三、运行与测试

生成虚构数据（可复现，同一种子输出一致）：

```text
python scripts/generate_fixtures.py
```

执行抽样核对（写出证据到 docs/evidence）：

```text
set PYTHONPATH=src
python -m src.main --source-dir data/source --migrated-dir data/migrated --out-dir docs/evidence
```

预期输出（实测）：

```text
=== 抽样核对完成 ===
活动：抽样 30，一致 25，差异 4，缺失 1
互动：抽样 100，一致 94，差异 5，缺失 1
健康分：受检企业 83，确认使用历史互动 70
问题清单：共 24 条 (P1=18, P2=5, P3=1)
```

运行测试：

```text
python -m pytest -q
```

预期输出（实测）：`45 passed`，退出码 0。

## 四、核对口径说明

- **抽样**：固定种子 `20241213`，按活动/互动主键排序后用随机数发生器抽取，保证同一数据每次抽样结果一致，可复现。
- **活动核对字段**：报名数（registered_count）、签到数（checked_in_count）、活动类型（activity_type，允许别名口径）、活动时间（start_time，容差 30 分钟）。
- **互动核对字段**：企业（company_name）、联系人（contact_name）、互动类型（interaction_type）、时间（occurred_at，容差 30 分钟）、记录人（recorder）。
- **分级**：P1 阻断（数据错误 / 整条缺失），P2 严重（字段或口径偏差、超容差时间漂移），P3 提示（容差内时间偏差、需跟踪的口径疑点）。

## 五、与其它工单的对接点（接口桩 / mock 说明）

本单依赖 **S2-IMP（历史数据清洗与导入）**。由于该工单尚未联调，本仓库用接口桩先行：

- `src/migration_audit/healthscore_stub.py` 是会员健康分计算器的**桩实现**，接口为
  `compute_health_score(interactions, include_history: bool) -> float`，口径为
  `score = clamp(BASE + Σ weight(interaction_type), 0, 100)`，`BASE=60.0`，各互动类型权重见该文件 `TYPE_WEIGHTS`。
- 该桩用于**独立重算**「含历史互动」与「不含历史互动」两种口径，从而判断迁移后的健康分是否用了历史互动；
  真实 S2-IMP 服务可用后，只需把 `compute_health_score` 换成调用真实服务的薄客户端，核对层签名不变。
- 数据导入接口（S2-IMP 产出）在本仓库以 `data/migrated/*.json` 快照形式模拟；真实联调时替换为从目标库导出的同结构快照即可。

## 六、业务表字段约定

活动与互动记录均带统一业务字段：`id`（本工具用 `activity_id` / `interaction_id` 表示）、`org_id`、`site_id`、`created_at`、`created_by`、`updated_at`、`deleted_at`（软删除，当前数据均为空）。金额类字段本单不涉及，故未出现分数存储。

## 七、证据文件（docs/evidence）

| 文件 | 内容 |
| --- | --- |
| `activities_check.csv` | 30 场抽查活动的逐条比对表（源值 / 迁移值 / 状态 / 最高级别） |
| `interactions_check.csv` | 100 条抽查互动的逐条比对表 |
| `audit_report.md` | 核对报告 + 健康分结论 + 分级问题清单 |
| `audit_result.json` | 机器可读的完整核对结果 |
| `pytest.log` | 测试运行日志（45 passed） |
| `run_audit.log` | 核对运行日志 |
| `clean_run.log` | 干净副本从头复跑日志（pip / 生成 / 核对 / 测试，全部退出码 0） |
| `ac-states.log` | 固定字段机读证据日志（需求点 / 检查项 / 期望值 / 实测值 / 证据文件） |