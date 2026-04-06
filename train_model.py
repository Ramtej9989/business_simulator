import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, r2_score
import pickle
import os

np.random.seed(42)
n = 2000

price = np.random.uniform(10, 500, n)
discount = np.random.uniform(0, 40, n)
marketing_spend = np.random.uniform(500, 50000, n)
profit_margin_target = np.random.uniform(5, 60, n)
season = np.random.choice([1, 2, 3, 4], n)
competition_index = np.random.uniform(0.5, 2.0, n)

# Sales formula with realistic business logic
base_sales = (
    2000
    - 2.5 * price
    + 60 * discount
    + 0.08 * marketing_spend
    - 10 * profit_margin_target
    + 150 * (season == 4).astype(int)  # Q4 boost
    + 80 * (season == 2).astype(int)   # Q2 boost
    - 200 * competition_index
    + np.random.normal(0, 150, n)      # noise
)
sales = np.clip(base_sales, 10, 15000)

df = pd.DataFrame({
    'price': price,
    'discount': discount,
    'marketing_spend': marketing_spend,
    'profit_margin_target': profit_margin_target,
    'season': season,
    'competition_index': competition_index,
    'sales': sales
})

os.makedirs('data', exist_ok=True)
df.to_csv('data/sales_dataset.csv', index=False)
print(f"Dataset created: {len(df)} rows")

features = ['price', 'discount', 'marketing_spend', 'profit_margin_target', 'season', 'competition_index']
X = df[features]
y = df['sales']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = RandomForestRegressor(
    n_estimators=200,
    max_depth=12,
    min_samples_split=5,
    min_samples_leaf=2,
    random_state=42,
    n_jobs=-1
)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)
print(f"MAE: {mae:.2f} | R²: {r2:.4f}")

os.makedirs('model', exist_ok=True)
with open('model/model.pkl', 'wb') as f:
    pickle.dump({'model': model, 'features': features}, f)

print("Model saved to model/model.pkl")
print(f"Feature importances:")
for feat, imp in sorted(zip(features, model.feature_importances_), key=lambda x: -x[1]):
    print(f"  {feat}: {imp:.4f}")
