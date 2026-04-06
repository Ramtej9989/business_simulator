from flask import Flask, render_template, request, jsonify
import pickle
import numpy as np
import pandas as pd
import json
import os
from datetime import datetime

app = Flask(__name__)

with open('business_simulator/model/model.pkl', 'rb') as f:
    data = pickle.load(f)   
    model = data['model']   
    features = data['features']

BASELINE = {
    'price': 150.0, 'discount': 10.0, 'profit_margin_target': 25.0,
    'marketing_spend': 5000.0, 'season': 2, 'competition_index': 1.0,
}
HISTORY_FILE = 'business_simulator/data/predictions_history.json'

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE) as f:
            return json.load(f)
    return []

def save_history(entry):
    history = load_history()
    history.insert(0, entry)
    history = history[:50]
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f)

def predict_sales(price, discount, profit_margin, marketing_spend, season=2, competition_index=1.0):
    feature_names = ['price', 'discount', 'marketing_spend','profit_margin_target', 'season', 'competition_index']
    df = pd.DataFrame([[price, discount, profit_margin, marketing_spend, season, competition_index]], columns=feature_names)
    return max(0, model.predict(df)[0])

def get_baseline_sales():
    return predict_sales(BASELINE['price'], BASELINE['discount'], BASELINE['profit_margin_target'],
                         BASELINE['marketing_spend'], BASELINE['season'], BASELINE['competition_index'])

def calculate_metrics(predicted_sales, price, discount, marketing_spend):
    effective_price = price * (1 - discount / 100)
    revenue = predicted_sales * effective_price
    baseline_sales = get_baseline_sales()
    baseline_revenue = baseline_sales * BASELINE['price'] * (1 - BASELINE['discount'] / 100)
    growth = ((predicted_sales - baseline_sales) / baseline_sales) * 100
    revenue_growth = ((revenue - baseline_revenue) / baseline_revenue) * 100
    cost_per_unit = effective_price * 0.4
    gross_profit = (effective_price - cost_per_unit) * predicted_sales - marketing_spend
    profit_margin = (gross_profit / revenue * 100) if revenue > 0 else 0
    roi = ((gross_profit - marketing_spend) / marketing_spend * 100) if marketing_spend > 0 else 0
    return {
        'predicted_sales': round(predicted_sales, 1), 'baseline_sales': round(baseline_sales, 1),
        'revenue': round(revenue, 2), 'baseline_revenue': round(baseline_revenue, 2),
        'growth_pct': round(growth, 2), 'revenue_growth_pct': round(revenue_growth, 2),
        'profit_margin': round(profit_margin, 2), 'gross_profit': round(gross_profit, 2),
        'roi': round(roi, 2), 'effective_price': round(effective_price, 2),
    }

def calculate_decision_score(metrics, discount, marketing_spend):
    score = 50
    g = metrics['growth_pct']
    score += 20 if g > 30 else 12 if g > 15 else 5 if g > 0 else -15
    pm = metrics['profit_margin']
    score += 20 if pm > 30 else 12 if pm > 20 else 5 if pm > 10 else -20 if pm < 0 else 0
    score += -15 if discount > 40 else -8 if discount > 25 else 5 if discount < 10 else 0
    roi = metrics['roi']
    score += 10 if roi > 200 else 5 if roi > 100 else -10 if roi < 0 else 0
    return max(0, min(100, score))

def generate_insights(metrics, price, discount, profit_margin, marketing_spend):
    risk_factors = []
    if discount > 35: risk_factors.append("High discount eroding margins")
    if metrics['profit_margin'] < 10: risk_factors.append("Low profit margin")
    if metrics['growth_pct'] < -10: risk_factors.append("Significant sales decline")
    if marketing_spend > 30000 and metrics['roi'] < 50: risk_factors.append("Poor marketing ROI")
    risk_level = "High" if len(risk_factors) >= 3 else "Medium" if len(risk_factors) >= 1 else "Low"
    risk_color = "danger" if risk_level == "High" else "warning" if risk_level == "Medium" else "success"

    insights = []
    if metrics['growth_pct'] > 20:
        insights.append({"icon": "📈", "text": f"Strong sales growth of {metrics['growth_pct']:.1f}% above baseline — momentum is building.", "type": "positive"})
    elif metrics['growth_pct'] > 0:
        insights.append({"icon": "📊", "text": f"Moderate growth of {metrics['growth_pct']:.1f}% — room for optimization exists.", "type": "neutral"})
    else:
        insights.append({"icon": "📉", "text": f"Sales projected {abs(metrics['growth_pct']):.1f}% below baseline — intervention needed.", "type": "negative"})

    if discount > 30:
        insights.append({"icon": "⚠️", "text": f"Discount at {discount}% aggressively eats into margins. Consider bundling instead.", "type": "negative"})
    elif discount < 5:
        insights.append({"icon": "💡", "text": "Low discount may limit volume. A strategic 10–15% offer could boost conversion.", "type": "neutral"})

    if marketing_spend > 20000:
        insights.append({"icon": "📣", "text": f"Heavy marketing investment of ${marketing_spend:,.0f}. ROI is {metrics['roi']:.1f}% — {'efficient' if metrics['roi'] > 150 else 'monitor closely'}.", "type": "positive" if metrics['roi'] > 150 else "neutral"})
    if metrics['profit_margin'] > 25:
        insights.append({"icon": "💰", "text": f"Healthy profit margin of {metrics['profit_margin']:.1f}%. This scenario supports sustainable growth.", "type": "positive"})
    elif metrics['profit_margin'] < 10:
        insights.append({"icon": "🔴", "text": f"Profit margin of {metrics['profit_margin']:.1f}% is critically low. Reassess cost structure.", "type": "negative"})

    recommendations = []
    if discount > 30 and metrics['profit_margin'] < 15:
        recommendations.append("Reduce discount to 15–20% and improve perceived value through bundling")
    if marketing_spend < 2000 and metrics['growth_pct'] < 10:
        recommendations.append("Increase marketing spend — current budget is under-leveraging growth potential")
    if price < 50:
        recommendations.append("Consider premium pricing to signal quality and improve margins")
    if metrics['roi'] < 50 and marketing_spend > 10000:
        recommendations.append("Reallocate marketing budget to higher-ROI channels")
    if not recommendations:
        recommendations.append("Current scenario looks balanced — test incremental price increases of 5–8%")

    return {'risk_level': risk_level, 'risk_color': risk_color, 'risk_factors': risk_factors, 'insights': insights, 'recommendations': recommendations}

def generate_trend_data(price, profit_margin, marketing_spend, season=2, competition_index=1.0):
    discounts = list(range(0, 55, 5))
    sales_values, revenue_values = [], []
    for d in discounts:
        s = predict_sales(price, d, profit_margin, marketing_spend, season, competition_index)
        eff = price * (1 - d / 100)
        sales_values.append(round(s, 1))
        revenue_values.append(round(s * eff, 2))
    return {'discounts': discounts, 'sales': sales_values, 'revenue': revenue_values}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/predict', methods=['POST'])
def predict():
    data = request.json
    try:
        price = float(data.get('price', 150))
        discount = float(data.get('discount', 10))
        profit_margin = float(data.get('profit_margin', 25))
        marketing_spend = float(data.get('marketing_spend', 5000))
        season = int(data.get('season', 2))
        competition_index = float(data.get('competition_index', 1.0))

        predicted_sales = predict_sales(price, discount, profit_margin, marketing_spend, season, competition_index)
        metrics = calculate_metrics(predicted_sales, price, discount, marketing_spend)
        decision_score = calculate_decision_score(metrics, discount, marketing_spend)
        insights_data = generate_insights(metrics, price, discount, profit_margin, marketing_spend)
        trend_data = generate_trend_data(price, profit_margin, marketing_spend, season, competition_index)

        result = {
            'success': True, 'metrics': metrics, 'decision_score': decision_score,
            'insights': insights_data, 'trend': trend_data,
            'inputs': {'price': price, 'discount': discount, 'profit_margin': profit_margin,
                       'marketing_spend': marketing_spend, 'season': season},
            'timestamp': datetime.now().isoformat()
        }
        save_history({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'inputs': result['inputs'],
            'metrics': {k: metrics[k] for k in ['predicted_sales', 'revenue', 'growth_pct', 'profit_margin']},
            'decision_score': decision_score, 'risk_level': insights_data['risk_level']
        })
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/compare', methods=['POST'])
def compare():
    scenarios = request.json.get('scenarios', [])
    results = []
    for i, sc in enumerate(scenarios[:4]):
        try:
            price = float(sc.get('price', 150))
            discount = float(sc.get('discount', 10))
            profit_margin = float(sc.get('profit_margin', 25))
            marketing_spend = float(sc.get('marketing_spend', 5000))
            season = int(sc.get('season', 2))
            competition_index = float(sc.get('competition_index', 1.0))
            predicted_sales = predict_sales(price, discount, profit_margin, marketing_spend, season, competition_index)
            metrics = calculate_metrics(predicted_sales, price, discount, marketing_spend)
            decision_score = calculate_decision_score(metrics, discount, marketing_spend)
            insights_data = generate_insights(metrics, price, discount, profit_margin, marketing_spend)
            results.append({'scenario': i+1, 'label': sc.get('label', f'Scenario {i+1}'),
                            'metrics': metrics, 'decision_score': decision_score,
                            'risk_level': insights_data['risk_level'], 'risk_color': insights_data['risk_color']})
        except Exception as e:
            results.append({'scenario': i+1, 'error': str(e)})
    return jsonify({'success': True, 'results': results})

@app.route('/api/history', methods=['GET'])
def history():
    return jsonify({'success': True, 'history': load_history()})

@app.route('/api/baseline', methods=['GET'])
def baseline():
    baseline_sales = get_baseline_sales()
    baseline_revenue = baseline_sales * BASELINE['price'] * (1 - BASELINE['discount'] / 100)
    return jsonify({'sales': round(baseline_sales, 1), 'revenue': round(baseline_revenue, 2), 'inputs': BASELINE})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
