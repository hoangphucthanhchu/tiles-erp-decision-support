"""
Mini demo: deterministic scoring + constraint layer for SKU prioritization.
Aligns with README §3.3–3.4 (DOI, safety stock, margin, lead time).
Run: python demo/scoring_constraints.py
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class SKUInput:
    sku_id: str
    available_units: float
    avg_daily_sales: float
    margin_pct: float
    lead_time_days: float
    safety_stock_units: float
    min_margin_pct: float


@dataclass(frozen=True)
class Decision:
    sku: str
    action: Literal["push_sale", "hold", "protect_stock", "blocked"]
    score: float
    reason: list[str]


def doi(available: float, avg_daily_sales: float) -> float:
    if avg_daily_sales <= 0:
        return float("inf")
    return available / avg_daily_sales


def constraint_violations(s: SKUInput) -> list[str]:
    reasons: list[str] = []
    if s.available_units < s.safety_stock_units:
        reasons.append(f"Below safety stock ({s.available_units:.0f} < {s.safety_stock_units:.0f})")
    if s.margin_pct < s.min_margin_pct:
        reasons.append(f"Margin {s.margin_pct:.1f}% below minimum {s.min_margin_pct:.1f}%")
    d = doi(s.available_units, s.avg_daily_sales)
    if d < s.lead_time_days:
        reasons.append(f"DOI {d:.1f}d < lead time {s.lead_time_days:.0f}d (stockout risk)")
    return reasons


def score_sku(s: SKUInput) -> tuple[float, list[str]]:
    """
    Simple weighted score in [0, 100]: higher = stronger candidate to push.
    Uses coarse normalization for demo only.
    """
    notes: list[str] = []
    # Inventory pressure: more days on hand → more push (cap influence)
    d = doi(s.available_units, s.avg_daily_sales)
    inv_component = min(d / 60.0, 1.0) * 40.0  # 60 DOI → full inventory weight
    notes.append(f"DOI={d:.1f}d → inventory signal {inv_component:.1f}/40")

    # Velocity: higher daily sales → stronger signal
    vel = min(s.avg_daily_sales / 10.0, 1.0) * 35.0
    notes.append(f"velocity signal {vel:.1f}/35")

    # Margin headroom above minimum
    headroom = max(0.0, s.margin_pct - s.min_margin_pct)
    margin_component = min(headroom / 15.0, 1.0) * 25.0
    notes.append(f"margin headroom signal {margin_component:.1f}/25")

    total = inv_component + vel + margin_component
    return round(total, 2), notes


def decide(s: SKUInput) -> Decision:
    violations = constraint_violations(s)
    if any("Margin" in v for v in violations):
        return Decision(
            sku=s.sku_id,
            action="blocked",
            score=0.0,
            reason=violations,
        )

    sc, score_notes = score_sku(s)

    if violations:
        # Hard operational constraints still apply even if score is high
        if any("safety stock" in v.lower() for v in violations) or any(
            "stockout" in v.lower() for v in violations
        ):
            return Decision(
                sku=s.sku_id,
                action="protect_stock",
                score=sc,
                reason=violations + score_notes,
            )

    if sc >= 55:
        return Decision(
            sku=s.sku_id,
            action="push_sale",
            score=sc,
            reason=["High composite score"] + score_notes,
        )
    return Decision(
        sku=s.sku_id,
        action="hold",
        score=sc,
        reason=["Score below push threshold"] + score_notes,
    )


def main() -> None:
    examples = [
        SKUInput(
            sku_id="TILE-A",
            available_units=800,
            avg_daily_sales=12,
            margin_pct=22.0,
            lead_time_days=14,
            safety_stock_units=100,
            min_margin_pct=15.0,
        ),
        SKUInput(
            sku_id="TILE-B",
            available_units=40,
            avg_daily_sales=8,
            margin_pct=18.0,
            lead_time_days=14,
            safety_stock_units=100,
            min_margin_pct=15.0,
        ),
        SKUInput(
            sku_id="TILE-C",
            available_units=500,
            avg_daily_sales=5,
            margin_pct=12.0,
            lead_time_days=10,
            safety_stock_units=80,
            min_margin_pct=15.0,
        ),
    ]

    for s in examples:
        out = decide(s)
        print(f"\n{out.sku} | action={out.action} | score={out.score}")
        for r in out.reason:
            print(f"  - {r}")


if __name__ == "__main__":
    main()
