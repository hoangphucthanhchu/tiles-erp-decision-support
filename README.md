## **Building an AI Decision System on Top of ERP Data for Retail Distribution**

---

## Table of contents

- [1. Problem](#1-problem)
- [2. Goal](#2-goal)
- [3. System architecture](#3-system-architecture)
  - [3.1 Data platform (ERP integration)](#31-data-platform-erp-integration)
  - [3.2 Business ontology](#32-business-ontology)
  - [3.3 Derived metrics](#33-derived-metrics)
  - [3.4 Decision layer](#34-decision-layer)
  - [3.5 Decision output](#35-decision-output)
  - [3.6 Role of LLM](#36-role-of-llm)
  - [3.7 Reference implementation (this repository)](#37-reference-implementation-this-repository)
- [4. Key challenges](#4-key-challenges)
  - [Data inconsistency](#data-inconsistency)
  - [Trade-off between simplicity and accuracy](#trade-off-between-simplicity-and-accuracy)
  - [LLM reliability](#llm-reliability)
- [5. Tech stack](#5-tech-stack)
- [6. Results & impact](#6-results--impact)
- [7. Key insight](#7-key-insight)
- [8. Future work](#8-future-work)
- [9. Notes](#9-notes)
- [10. Author](#10-author)
- [11. License](#11-license)

---

## 1. Problem

In a tile distribution business (~20k SKUs), daily sales operations rely heavily on:

- Inventory availability
- Product pricing and margin
- Sales team intuition

This leads to common issues:

- Overstock (slow-moving SKUs not prioritized correctly)
- Stockout (high-demand items run out due to poor planning)
- Inconsistent decision-making across sales teams

While ERP systems provide data, they **do not provide decision support**.

---

## 2. Goal

Design a system that:

- Moves from **data retrieval → decision support**
- Recommends **which SKUs to prioritize**
- Ensures decisions respect **business constraints**
- Remains **controllable and reliable in production**

---

## 3. System Architecture

![System architecture: ERP → Ontology → Decision Engine → API → LLM](docs/system-architecture.svg)

### 3.1 Data Platform (ERP Integration)

The system integrates structured ERP data:

- Inventory (current, reserved, available)
- Pricing and margin
- Sales velocity (avg daily sales)
- Order flows

---

### 3.2 Business Ontology

To avoid relying on raw data or LLM guessing, key entities were formalized:

- SKU
- Inventory state
- Sales velocity
- Lead time
- Constraints (safety stock, margin threshold)

---

### 3.3 Derived Metrics

Key metrics were introduced for decision-making:

- **Days of Inventory (DOI)**  
= inventory / avg daily sales
- **Risk indicators**
  - DOI < lead time → risk of stockout
  - DOI >> threshold → overstock

---

### 3.4 Decision Layer

Instead of relying on LLM outputs, decisions are controlled via:

#### Scoring

- Inventory level
- Sales velocity
- Margin

#### Constraint-based logic

- Safety stock
- Minimum margin
- Inventory coverage vs lead time

---

### 3.5 Decision Output

The decision layer returns a single JSON-serializable object per SKU. Illustrative shape (see `decide_action` in the reference implementation):

```json
{
  "sku_id": "TILE-80x80-SLOW",
  "decision": {
    "action": "push_sale",
    "score": 0.43
  },
  "metrics": {
    "days_of_inventory": 80.0,
    "lead_time_days": 30,
    "risk": "overstock_risk"
  },
  "reasons": [
    "High inventory relative to demand"
  ],
  "recommendation": {
    "reorder": false,
    "suggested_order_quantity": 0
  }
}
```

Actions emitted by the ruleset include **`hold`** (constraints, low coverage vs lead time), **`push_sale`** (overstock risk: DOI above twice the lead time), and **`normal`** when inventory and demand are balanced.

---

### 3.6 Role of LLM

LLM is used for:

- Natural language interface  

- Explaining decisions  

LLM is **not used to make final decisions**, ensuring control and reliability.

---

### 3.7 Reference implementation (this repository)

The ontology and deterministic decision logic live in **`src/decision/decision_engine.py`**:

- **Dataclasses** — `Inventory`, `Sales`, `Pricing`, `Supply`, `Constraints`, `SKUData`
- **ERP JSON → ontology** — `parse_sku_data(dict)` maps a payload to `SKUData`; `load_sku_data(path)` reads UTF-8 JSON from disk and uses the same mapping
- **Decision** — `decide_action(sku_data)` returns the structured output described in §3.5

**Example fixtures** under `examples/`:

| File | Role |
|------|------|
| `input_hold.json` | Input SKU leading to **hold** / reorder (coverage below lead time) |
| `output_hold.json` | Expected-style output for that scenario (reference) |
| `input_push_sale.json` | Input SKU with **overstock** profile |
| `output_push_sale.json` | Matching **push_sale** output (reference) |
| `input_normal.json` | Input SKU with **balanced** coverage (between lead time and 2× lead time) |
| `output_normal.json` | Matching **normal** output (reference) |

**Run locally** (from the repository root):

```bash
python3 src/decision/decision_engine.py examples/input_hold.json
python3 src/decision/decision_engine.py examples/input_push_sale.json
python3 src/decision/decision_engine.py examples/input_normal.json
```

Without a path argument, the script runs a built-in sample and prints the result.

**Use as a library:**

```python
from src.decision.decision_engine import load_sku_data, decide_action

sku = load_sku_data("examples/input_hold.json")
result = decide_action(sku)
```

---

## 4. Key Challenges

### Data inconsistency

- ERP data is not always clean or synchronized  

→ Required validation and fallback mechanisms  

---

### Trade-off between simplicity and accuracy

- Complex optimization vs maintainable rule-based system  

→ Chose hybrid approach (scoring + constraints)  

---

### LLM reliability

- Hallucination in pricing / product info  

→ Decision logic moved out of LLM into deterministic layer  

---

## 5. Tech Stack

- Python, FastAPI
- SQL, Google BigQuery
- Apache Airflow (data pipelines)
- AWS Bedrock (LLM inference)
- LangGraph (agent orchestration)
- Langfuse, Prometheus, Grafana (observability)
- Docker

*This repository ships a minimal **Python** reference for the ontology, JSON ingestion, and rule-based engine (§3.7). The other items reflect the broader platform around it.*

---

## 6. Results & Impact

- Improved consistency in SKU prioritization  

- Reduced risk of stockout / overstock  

- Provided explainable decision outputs for sales teams  

- Enabled integration of AI into real operational workflows  

---

## 7. Key Insight

> The main challenge is not LLM reasoning, but modeling business correctly and controlling decisions under constraints.

---

## 8. Future Work

- Demand forecasting integration  

- Forward simulation (inventory over time)  

- More advanced optimization models

---

## 9. Notes

This project focuses on **real-world decision systems**, not demos.

---

## 10. Author

Chu Hoang Phuc Thanh  
AI Systems Engineer  
Mail: thanhchu.systems@gmail.com  
Linkedin: https://www.linkedin.com/in/hoangphucthanhchu/

---

## 11. License

This project is licensed under the MIT License.

