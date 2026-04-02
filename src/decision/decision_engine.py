import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Union


# =========================
# Data Models (Ontology)
# =========================

@dataclass
class Inventory:
    current_stock: float
    reserved_stock: float
    available_stock: float


@dataclass
class Sales:
    avg_daily_sales: float
    trend: str  # e.g., "up", "down", "stable"


@dataclass
class Pricing:
    cost_price: float
    selling_price: float
    margin: float


@dataclass
class Supply:
    lead_time_days: int


@dataclass
class Constraints:
    safety_stock: float
    min_margin: float


@dataclass
class SKUData:
    sku_id: str
    inventory: Inventory
    sales: Sales
    pricing: Pricing
    supply: Supply
    constraints: Constraints


# =========================
# JSON → Ontology
# =========================

def parse_sku_data(raw: Dict[str, Any]) -> SKUData:
    """Map ERP-style JSON payload to SKUData (same shape as examples/*.json)."""
    return SKUData(
        sku_id=raw["sku_id"],
        inventory=Inventory(**raw["inventory"]),
        sales=Sales(**raw["sales"]),
        pricing=Pricing(**raw["pricing"]),
        supply=Supply(**raw["supply"]),
        constraints=Constraints(**raw["constraints"]),
    )


def load_sku_data(path: Union[str, Path]) -> SKUData:
    """Load JSON from disk and parse into SKUData."""
    p = Path(path)
    with p.open(encoding="utf-8") as f:
        raw = json.load(f)
    if not isinstance(raw, dict):
        raise TypeError("JSON root must be an object")
    return parse_sku_data(raw)


# =========================
# Utility Functions
# =========================

def normalize(value: float, max_value: float) -> float:
    if max_value == 0:
        return 0.0
    return min(value / max_value, 1.0)


# =========================
# Derived Metrics
# =========================

def compute_days_of_inventory(data: SKUData) -> float:
    if data.sales.avg_daily_sales == 0:
        return float("inf")
    return data.inventory.current_stock / data.sales.avg_daily_sales


def compute_risk(doi: float, lead_time: int) -> str:
    if doi < lead_time:
        return "stockout_risk"
    elif doi > lead_time * 2:
        return "overstock_risk"
    return "normal"


# =========================
# Scoring
# =========================

def compute_score(data: SKUData) -> float:
    inventory_score = normalize(data.inventory.available_stock, 1000)
    sales_score = normalize(data.sales.avg_daily_sales, 100)
    margin_score = normalize(data.pricing.margin, 1)

    score = (
        0.4 * inventory_score +
        0.3 * sales_score +
        0.3 * margin_score
    )
    return round(score, 2)


# =========================
# Decision Logic
# =========================

def decide_action(data: SKUData) -> Dict[str, Any]:
    doi = compute_days_of_inventory(data)
    risk = compute_risk(doi, data.supply.lead_time_days)
    score = compute_score(data)

    reasons = []
    action = "normal"
    reorder = False
    suggested_order_quantity = 0

    # Constraint checks
    if data.inventory.available_stock < data.constraints.safety_stock:
        action = "hold"
        reasons.append("Below safety stock threshold")

    if data.pricing.margin < data.constraints.min_margin:
        action = "hold"
        reasons.append("Margin below minimum threshold")

    # Planning logic
    if doi < data.supply.lead_time_days:
        action = "hold"
        reorder = True
        suggested_order_quantity = int(data.sales.avg_daily_sales * data.supply.lead_time_days)
        reasons.append("Inventory coverage lower than lead time")

    elif risk == "overstock_risk":
        action = "push_sale"
        reasons.append("High inventory relative to demand")

    else:
        reasons.append("Balanced inventory and demand")

    return {
        "sku_id": data.sku_id,
        "decision": {
            "action": action,
            "score": score
        },
        "metrics": {
            "days_of_inventory": round(doi, 2),
            "lead_time_days": data.supply.lead_time_days,
            "risk": risk
        },
        "reasons": reasons,
        "recommendation": {
            "reorder": reorder,
            "suggested_order_quantity": suggested_order_quantity
        }
    }


# =========================
# Example Runner
# =========================

if __name__ == "__main__":
    import argparse
    import pprint

    parser = argparse.ArgumentParser(description="Run decision engine on SKU JSON.")
    parser.add_argument(
        "input_json",
        nargs="?",
        default=None,
        help="Path to input JSON (e.g. examples/input_hold.json)",
    )
    args = parser.parse_args()

    if args.input_json:
        sample = load_sku_data(args.input_json)
    else:
        sample = SKUData(
            sku_id="TILE-60x60-A1",
            inventory=Inventory(current_stock=500, reserved_stock=50, available_stock=450),
            sales=Sales(avg_daily_sales=20, trend="stable"),
            pricing=Pricing(cost_price=120000, selling_price=160000, margin=0.25),
            supply=Supply(lead_time_days=30),
            constraints=Constraints(safety_stock=100, min_margin=0.15),
        )

    result = decide_action(sample)
    pprint.pprint(result)