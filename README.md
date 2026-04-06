# BizSim — Business Decision Simulator

A full-stack AI-powered business intelligence tool using Flask + RandomForest ML.

## Setup

```bash
pip install -r requirements.txt
python train_model.py   # trains model (already done if model/model.pkl exists)
python app.py           # starts server on http://localhost:5000
```

## Features
- ML predictions (Random Forest, R²=0.977)
- 4 KPI metric cards (Sales, Revenue, Growth, Margin)
- Decision Score ring (0–100)
- Risk classification (Low / Medium / High)
- Chart.js visualizations (bar + line sensitivity curve)
- What-If scenario comparison
- Prediction history log
- Rule-based AI explanations
