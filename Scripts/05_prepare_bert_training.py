import os
import pandas as pd
import json

print("="*60)
print("STEP 5: PREPARE BERT TRAINING DATA")
print("="*60)

# ==================================================
# CONFIGURATION - RELATIVE PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")

# Create directory if needed
os.makedirs(DATA_OUTPUTS, exist_ok=True)

INPUT_FILE = os.path.join(DATA_OUTPUTS, "temu_aspects.csv")
OUTPUT_FILE = os.path.join(DATA_OUTPUTS, "training_data.csv")

# ==================================================
# 1. LOAD CLAUDE API RESULTS
# ==================================================

print(f"\n📂 Loading: {INPUT_FILE}")
if not os.path.exists(INPUT_FILE):
    print(f"❌ File not found!")
    print(f"   Run '04_aspect_extraction_claude.py' first!")
    exit(1)

df = pd.read_csv(INPUT_FILE)
print(f"✅ Loaded {len(df):,} reviews with extracted aspects")

# ==================================================
# 2. DEFINE ASPECTS
# ==================================================

aspects = [
    "delivery",
    "quality",
    "price",
    "customer_service",
    "packaging",
    "accuracy",
    "returns",
    "app_website"
]

print(f"\n🎯 Target aspects ({len(aspects)}):")
print(f"   {', '.join(aspects)}")

# ==================================================
# 3. CREATE MULTI-LABEL TRAINING DATA
# ==================================================

print(f"\n🔄 Converting to multi-label format...")

def create_labels(row):
    """
    Convert aspect JSON to binary label vector.
    Example: {'delivery': 'negative', 'quality': 'positive'} 
    -> [1, 1, 0, 0, 0, 0, 0, 0] (delivery present, quality present, others absent)
    """
    try:
        aspect_dict = json.loads(row["aspects"])
    except:
        aspect_dict = {}
    
    labels = []
    for aspect in aspects:
        if aspect in aspect_dict:
            labels.append(1)  # aspect mentioned
        else:
            labels.append(0)  # aspect not mentioned
    
    return labels

df["labels"] = df.apply(create_labels, axis=1)

# Verify label distribution
print(f"\n📊 Label Distribution:")
label_counts = [0] * len(aspects)
for labels in df["labels"]:
    for i, val in enumerate(labels):
        label_counts[i] += val

for aspect, count in zip(aspects, label_counts):
    pct = count / len(df) * 100
    bar = '█' * int(pct / 5)
    print(f"   {aspect:20s} {count:>5,} ({pct:>5.1f}%)  {bar}")

# ==================================================
# 4. PREPARE TRAINING DATASET
# ==================================================

print(f"\n💾 Creating training dataset...")

# Keep only text and labels
df_train = df[["text", "labels"]].copy()

# Filter out reviews with no valid text
df_train = df_train[df_train['text'].notna() & (df_train['text'].str.len() > 10)]

print(f"✅ Training samples: {len(df_train):,}")

# ==================================================
# 5. SAVE
# ==================================================

df_train.to_csv(OUTPUT_FILE, index=False, encoding='utf-8')
print(f"✅ Saved: {OUTPUT_FILE}")

# ==================================================
# 6. SUMMARY
# ==================================================

print("\n" + "="*60)
print("TRAINING DATA SUMMARY")
print("="*60)
print(f"Total samples: {len(df_train):,}")
print(f"Input features: text (string)")
print(f"Output labels: {len(aspects)}-dimensional binary vector")
print(f"Format: Ready for BERT multi-label classification")

print("\n📊 Sample:")
sample = df_train.iloc[0]
print(f"Text: {sample['text'][:100]}...")
print(f"Labels: {sample['labels']}")
print(f"Aspects: {[aspects[i] for i, val in enumerate(sample['labels']) if val == 1]}")

print("\n" + "="*60)
print("✅ STEP 5 COMPLETE — Training data ready!")
print("="*60)
print("\nNext step: Train BERT model (06_train_bert_model.py)")
