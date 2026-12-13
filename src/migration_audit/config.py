"""Central configuration for the migration sampling audit.

All thresholds and tolerance rules live here so the audit is reproducible and
auditable. Values are fictional test-environment parameters.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AuditConfig:
    """Configuration for one sampling-audit run."""

    activity_sample_size: int = 30          # 30 场历史活动抽样
    interaction_sample_size: int = 100      # 100 条互动记录抽样
    sample_seed: int = 20241213             # 固定随机种子，保证抽样可复现
    time_tolerance_minutes: int = 30        # 时间比对容差（分钟）
    healthscore_delta_tolerance: float = 0.01  # 健康分绝对误差容差

    # 活动类型 -> 允许的中文/英文别名（迁移时可能发生口径漂移）
    activity_type_aliases: dict = field(
        default_factory=lambda: {
            "招商路演": {"招商路演", "路演", "investor_roadshow"},
            "产业沙龙": {"产业沙龙", "沙龙", "industry_salon"},
            "会员大会": {"会员大会", "大会", "member_assembly"},
            "资源对接会": {"资源对接会", "对接会", "resource_match"},
            "培训工作坊": {"培训工作坊", "工作坊", "training_workshop"},
            "企业走访": {"企业走访", "走访", "company_visit"},
        }
    )

    # 问题清单分级
    severity_order: tuple = ("P1", "P2", "P3")


DEFAULT_CONFIG = AuditConfig()
