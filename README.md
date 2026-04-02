## **Building an AI Decision System on Top of ERP Data for Retail Distribution**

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

```
ERP Data (Inventory, Pricing, Orders)
        ↓
Business Ontology (SKU, Inventory State, Sales Velocity, Constraints)
        ↓
Decision Engine (Scoring + Rules + Constraints)
        ↓
API Layer (FastAPI)
        ↓
LLM Layer (Explanation / Natural Language Interface)
```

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

The system produces structured outputs:

```
{
  "sku": "A",
  "action": "push_sale",
  "reason": [
    "High inventory",
    "Good sales velocity",
    "Margin above threshold"
  ]
}
```

---

### 3.6 Role of LLM

LLM is used for:

- Natural language interface  

- Explaining decisions  

LLM is **not used to make final decisions**, ensuring control and reliability.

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

