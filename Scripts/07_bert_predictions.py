import os
import pandas as pd
import torch
import json
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from tqdm import tqdm

print("="*60)
print("STEP 7: BERT PREDICTIONS ON ALL REVIEWS")
print("="*60)

# ==================================================
# CONFIGURATION - RELATIVE PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
MODEL_DIR = os.path.join(PROJECT_ROOT, "models", "bert_aspect_model")
DATA_PROCESSED = os.path.join(PROJECT_ROOT, "data", "processed")
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")

# Create output directory
os.makedirs(DATA_OUTPUTS, exist_ok=True)

MODEL_PATH = MODEL_DIR
INPUT_FILE = os.path.join(DATA_PROCESSED, "unified_reviews_polarized.csv")
OUTPUT_FILE = os.path.join(DATA_OUTPUTS, "all_reviews_aspects_structured.csv")

# ==================================================
# 1. LOAD MODEL
# ==================================================

print(f"\n🤖 Loading trained model...")
print(f"   Model path: {MODEL_PATH}")

if not os.path.exists(MODEL_PATH):
    print(f"❌ Model not found!")
    print(f"   Run '06_train_bert_model.py' first!")
    exit(1)

tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)
model.eval()

print(f"✅ Model loaded successfully")
print(f"   Device: {device}")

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

print(f"\n🎯 Detecting {len(aspects)} aspects:")
print(f"   {', '.join(aspects)}")

# ==================================================
# 3. ASPECT EXTRACTION FUNCTION
# ==================================================

def extract_aspects(text):
    """
    Extract aspects from review text using trained BERT model.
    Returns: dict with aspect names as keys and confidence scores as values.
    """
    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=256
    )
    
    inputs = {k: v.to(device) for k, v in inputs.items()}
    
    with torch.no_grad():
        outputs = model(**inputs)
    
    probs = torch.sigmoid(outputs.logits)[0]
    
    result = {}
    for i, aspect in enumerate(aspects):
        confidence = float(probs[i])
        if confidence > 0.5:  # threshold for aspect detection
            result[aspect] = confidence
    
    return result

# ==================================================
# 4. LOAD REVIEWS
# ==================================================

print(f"\n📂 Loading reviews...")
print(f"   Input: {INPUT_FILE}")

if not os.path.exists(INPUT_FILE):
    print(f"❌ File not found!")
    print(f"   Run scripts 01-03 first!")
    exit(1)

df = pd.read_csv(INPUT_FILE)
print(f"✅ Loaded {len(df):,} reviews")

# ==================================================
# 5. PROCESS ALL REVIEWS
# ==================================================

print(f"\n🚀 Processing reviews...")
print(f"⏰ Estimated time: ~{len(df)/100:.0f} minutes")
print("-"*60)

results = []

for idx, row in tqdm(df.iterrows(), total=len(df), desc="Processing"):
    text = str(row["text"])
    
    # Skip empty texts
    if len(text) < 10:
        continue
    
    aspects_found = extract_aspects(text)
    
    result = {
        "reviewId": row.get("reviewId", idx),
        "text": text[:500],  # Keep first 500 chars
        "rating": row.get("rating", None),
        "sentiment": row.get("sentiment", "unknown"),
        "source": row.get("source", "unknown"),
        "language": row.get("language", "unknown")
    }
    
    # Add aspect columns (for easy filtering)
    for aspect in aspects:
        result[aspect] = aspects_found.get(aspect, 0.0)
    
    # Also keep as JSON for compatibility
    result["aspects_json"] = json.dumps(aspects_found)
    
    results.append(result)

print(f"\n✅ Processed {len(results):,} reviews")

# ==================================================
# 6. SAVE RESULTS
# ==================================================

print(f"\n💾 Saving results...")

df_out = pd.DataFrame(results)
df_out.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

print(f"✅ Saved: {OUTPUT_FILE}")

# ==================================================
# 7. ANALYSIS
# ==================================================

print("\n" + "="*60)
print("📊 RESULTS SUMMARY")
print("="*60)

print(f"\nTotal reviews processed: {len(df_out):,}")

# Count aspects above threshold
aspect_counts = {}
for aspect in aspects:
    count = (df_out[aspect] > 0.5).sum()
    aspect_counts[aspect] = count

print(f"\n🎯 Aspect Detection Frequency:")
sorted_aspects = sorted(aspect_counts.items(), key=lambda x: -x[1])
for aspect, count in sorted_aspects:
    pct = count / len(df_out) * 100
    bar = '█' * int(pct / 5)
    print(f"   {aspect:20s} {count:>6,} ({pct:>5.1f}%)  {bar}")

# Avg aspects per review
total_aspects = sum(aspect_counts.values())
avg_aspects = total_aspects / len(df_out)
print(f"\n📊 Statistics:")
print(f"   Total aspect mentions: {total_aspects:,}")
print(f"   Avg aspects/review: {avg_aspects:.2f}")
print(f"   Reviews with 0 aspects: {(df_out[aspects].sum(axis=1) == 0).sum():,}")
print(f"   Reviews with 3+ aspects: {(df_out[aspects].gt(0.5).sum(axis=1) >= 3).sum():,}")

# ==================================================
# 8. SAMPLE OUTPUT
# ==================================================

print(f"\n📋 Sample predictions:")
sample = df_out.head(3)
for idx, row in sample.iterrows():
    detected = [asp for asp in aspects if row[asp] > 0.5]
    print(f"\n[{idx+1}] {row['rating']}★")
    print(f"    Text: {row['text'][:100]}...")
    print(f"    Detected: {', '.join(detected) if detected else 'none'}")

print("\n" + "="*60)
print("✅ STEP 7 COMPLETE — BERT predictions done!")
print("="*60)
print(f"\nNext step: Convert to Claude format (08_convert_bert_format.py)")
