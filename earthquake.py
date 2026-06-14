# ─── EARTHQUAKE SEVERITY CLASSIFIER ───────────────────────────────────────────
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import os
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from xgboost import XGBClassifier

# ─── 1. LOAD DATA ──────────────────────────────────────────────────────────────
print("=" * 50)
print("STEP 1: Loading Data...")
df = pd.read_csv('earthquake_cleaned.csv')
print(f"✅ Loaded {len(df)} rows")
print(f"Columns: {list(df.columns)}")

# ─── 2. CHECK MISSING VALUES ───────────────────────────────────────────────────
print("\nSTEP 2: Checking Missing Values...")
print(df.isnull().sum())
df = df.fillna(df.median(numeric_only=True))
print("✅ Missing values handled")

# ─── 3. FEATURES AND TARGET ────────────────────────────────────────────────────
print("\nSTEP 3: Defining Features and Target...")
FEATURES = ['latitude', 'longitude', 'depth', 'mag', 'gap', 'month', 'hour']
TARGET = 'severity'

X = df[FEATURES]
y = df[TARGET]

# Convert labels to 0-based (2→0, 3→1, 4→2)
y = y - 2
print(f"✅ Features: {FEATURES}")
print(f"✅ Classes after mapping: {sorted(y.unique())} (0=Medium, 1=High, 2=Critical)")

# ─── 4. SPLIT DATA ─────────────────────────────────────────────────────────────
print("\nSTEP 4: Splitting Data...")
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y
)
print(f"✅ Train: {len(X_train)} rows")
print(f"✅ Test:  {len(X_test)} rows")

# ─── 5. SCALE FEATURES ─────────────────────────────────────────────────────────
print("\nSTEP 5: Scaling Features...")
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled  = scaler.transform(X_test)
print("✅ Features scaled")

# ─── 6. CLASS WEIGHTS ──────────────────────────────────────────────────────────
print("\nSTEP 6: Calculating Class Weights...")
class_counts = y_train.value_counts().sort_index()
total = len(y_train)
class_weights = {cls: total / (len(class_counts) * count)
                 for cls, count in class_counts.items()}
print(f"✅ Class weights: {class_weights}")
sample_weights = y_train.map(class_weights).values

# ─── 7. TRAIN MODEL ────────────────────────────────────────────────────────────
print("\nSTEP 7: Training XGBoost Model...")
print("⏳ This will take 10-15 minutes...")

model = XGBClassifier(
    n_estimators=200,
    max_depth=6,
    learning_rate=0.1,
    subsample=0.8,
    colsample_bytree=0.8,
    use_label_encoder=False,
    eval_metric='mlogloss',
    random_state=42,
    device='cuda',         # Uses your RTX 2050
    tree_method='hist'
)

model.fit(
    X_train_scaled, y_train,
    sample_weight=sample_weights,
    eval_set=[(X_test_scaled, y_test)],
    verbose=50
)
print("✅ Training complete!")

# ─── 8. EVALUATE ───────────────────────────────────────────────────────────────
print("\nSTEP 8: Evaluating Model...")
y_pred = model.predict(X_test_scaled)

accuracy = accuracy_score(y_test, y_pred)
print(f"\n{'='*50}")
print(f"✅ ACCURACY: {accuracy*100:.2f}%")
print(f"{'='*50}")
print("\nClassification Report:")
print(classification_report(y_test, y_pred,
      target_names=['Medium', 'High', 'Critical']))

# ─── 9. CONFUSION MATRIX ───────────────────────────────────────────────────────
print("\nSTEP 9: Saving Confusion Matrix...")
os.makedirs('models/saved', exist_ok=True)
cm = confusion_matrix(y_test, y_pred)
plt.figure(figsize=(8, 6))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=['Medium', 'High', 'Critical'],
            yticklabels=['Medium', 'High', 'Critical'])
plt.title('Earthquake Severity - Confusion Matrix')
plt.ylabel('Actual')
plt.xlabel('Predicted')
plt.tight_layout()
plt.savefig('models/saved/earthquake_confusion_matrix.png')
print("✅ Confusion matrix saved")

# ─── 10. FEATURE IMPORTANCE ────────────────────────────────────────────────────
print("\nSTEP 10: Saving Feature Importance...")
feat_imp = pd.Series(model.feature_importances_, index=FEATURES)
feat_imp.sort_values().plot(kind='barh', figsize=(8, 5), color='steelblue')
plt.title('Feature Importance — Earthquake Model')
plt.tight_layout()
plt.savefig('models/saved/earthquake_feature_importance.png')
print("✅ Feature importance saved")

# ─── 11. SAVE MODEL ────────────────────────────────────────────────────────────
print("\nSTEP 11: Saving Model and Scaler...")
joblib.dump(model,  'models/saved/earthquake_model.pkl')
joblib.dump(scaler, 'models/saved/earthquake_scaler.pkl')
print("✅ earthquake_model.pkl saved")
print("✅ earthquake_scaler.pkl saved")

print("\n" + "="*50)
print("🎉 EARTHQUAKE MODEL TRAINING COMPLETE!")
print("="*50)