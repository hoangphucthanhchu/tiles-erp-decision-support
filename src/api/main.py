"""FastAPI: tra cứu quyết định theo mã SKU (dữ liệu demo từ examples/input_*.json)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.decision.decision_engine import decide_action, parse_sku_data

_REPO_ROOT = Path(__file__).resolve().parents[2]
_EXAMPLES_DIR = _REPO_ROOT / "examples"


def _load_sku_catalog() -> Dict[str, Dict[str, Any]]:
    catalog: Dict[str, Dict[str, Any]] = {}
    if not _EXAMPLES_DIR.is_dir():
        return catalog
    for path in sorted(_EXAMPLES_DIR.glob("input_*.json")):
        with path.open(encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict) and "sku_id" in raw:
            catalog[str(raw["sku_id"])] = raw
    return catalog


_SKU_CATALOG = _load_sku_catalog()

app = FastAPI(
    title="Decision support — SKU",
    description="API nhận mã SKU, trả về quyết định (demo từ thư mục examples).",
    version="0.1.0",
)


class SkuCodeRequest(BaseModel):
    sku_code: str = Field(..., description="Mã SKU (sku_id trong payload ERP)")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.get("/decision/{sku_code}")
def get_decision_by_path(sku_code: str) -> dict[str, Any]:
    raw = _SKU_CATALOG.get(sku_code)
    if raw is None:
        raise HTTPException(
            status_code=404,
            detail=f"Không tìm thấy SKU '{sku_code}'. Các mã có trong demo: {list(_SKU_CATALOG.keys())}",
        )
    data = parse_sku_data(raw)
    return decide_action(data)

@app.post("/decision")
def get_decision_by_body(body: SkuCodeRequest) -> dict[str, Any]:
    code = body.sku_code.strip()
    if not code:
        raise HTTPException(status_code=400, detail="sku_code không được để trống")
    raw = _SKU_CATALOG.get(code)
    if raw is None:
        raise HTTPException(
            status_code=404,
            detail=f"Không tìm thấy SKU '{code}'. Các mã có trong demo: {list(_SKU_CATALOG.keys())}",
        )
    data = parse_sku_data(raw)
    return decide_action(data)


@app.get("/skus")
def list_demo_skus() -> dict[str, list[str]]:
    return {"sku_codes": list(_SKU_CATALOG.keys())}
