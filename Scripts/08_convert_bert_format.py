import os
import pandas as pd
import json

print("="*60)
print("STEP 8: CONVERT BERT TO CLAUDE FORMAT")
print("="*60)

# ==================================================
# CONFIGURATION - RELATIVE PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")

INPUT_FILE = os.path.join(DATA_OUTPUTS, "all_reviews_aspects_structured.csv")
OUTPUT_FILE = os.path.join(DATA_OUTPUTS, "bert_36k_claude_format.csv")

# ==================================================
# 1. LOAD BERT PREDICTIONS
# ==================================================

print(f"\n📂 Loading: {INPUT_FILE}")
if not os.path.exists(INPUT_FILE):
    print(f"❌ File not found!")
    print(f"   Run '07_bert_predictions.py' first!")
    exit(1)

df = pd.read_csv(INPUT_FILE)
print(f"✅ Loaded {len(df):,} BERT predictions")

# ==================================================
# 2. CONFIGURATION
# ==================================================

# Threshold for aspect detection
THRESHOLD = 0.5

# Aspect columns from BERT model
ASPECT_COLUMNS = [
    'delivery', 'quality', 'price', 'customer_service',
    'packaging', 'accuracy', 'returns', 'app_website'
]

# Map rating to sentiment (same logic Claude used)
def rating_to_sentiment(rating):
    """Convert 1-5 star rating to sentiment label."""
    if rating <= 2:
        return 'negative'
    elif rating >= 4:
        return 'positive'
    else:
        return 'neutral'

print(f"\n⚙️  Configuration:")
print(f"   Detection threshold: {THRESHOLD}")
print(f"   Sentiment mapping: 1-2★=negative, 3★=neutral, 4-5★=positive")

# ==================================================
# 3. CONVERT TO CLAUDE FORMAT
# ==================================================

print(f"\n🔄 Converting predictions...")

results = []
no_aspects_count = 0

for idx, row in df.iterrows():
    # Get rating-based sentiment for this review
    overall_sentiment = rating_to_sentiment(row['rating'])
    
    # Extract aspects above threshold
    aspects = {}
    for aspect in ASPECT_COLUMNS:
        if row[aspect] > THRESHOLD:
            aspects[aspect] = overall_sentiment
    
    # Handle reviews with no detected aspects
    if not aspects:
        aspects = {'no_aspects': 'neutral'}
        no_aspects_count += 1
    
    # Create result matching Claude format
    result = {
        'reviewId': row['reviewId'],
        'source': 'bert_model',
        'language': row.get('language', 'unknown'),
        'rating': row['rating'],
        'sentiment': overall_sentiment,
        'text': row['text'][:200],
        'aspects': json.dumps(aspects, ensure_ascii=False)
    }
    
    # Add flattened aspect columns (like Claude output)
    for aspect, sent in aspects.items():
        result[f'aspect_{aspect}'] = sent
    
    results.append(result)
    
    # Progress indicator
    if (idx + 1) % 5000 == 0:
        print(f"   Processed {idx+1:,} / {len(df):,}")

print(f"✅ Converted {len(results):,} reviews")
print(f"   Reviews with no aspects: {no_aspects_count:,} ({no_aspects_count/len(results)*100:.1f}%)")

# ==================================================
# 4. CREATE DATAFRAME & ANALYZE
# ==================================================

df_claude_format = pd.DataFrame(results)

print(f"\n📊 ASPECT FREQUENCY:")

aspect_counts = {}
aspect_sentiment = {}

for aspects_str in df_claude_format['aspects']:
    aspects = json.loads(aspects_str)
    for aspect, sentiment in aspects.items():
        aspect_counts[aspect] = aspect_counts.get(aspect, 0) + 1
        if aspect not in aspect_sentiment:
            aspect_sentiment[aspect] = {'positive': 0, 'negative': 0, 'neutral': 0}
        if sentiment in aspect_sentiment[aspect]:
            aspect_sentiment[aspect][sentiment] += 1

sorted_aspects = sorted(aspect_counts.items(), key=lambda x: -x[1])

print(f"\n{'Aspect':<25} {'Count':>8} {'Positive':>10} {'Negative':>10} {'Neutral':>10}")
print("-"*75)

for aspect, count in sorted_aspects[:10]:
    if aspect == 'no_aspects':
        continue
    pct = count / len(df_claude_format) * 100
    pos = aspect_sentiment[aspect]['positive']
    neg = aspect_sentiment[aspect]['negative']
    neu = aspect_sentiment[aspect]['neutral']
    total = pos + neg + neu
    
    if total > 0:
        print(f"{aspect:<25} {count:>8,} ({pct:>4.1f}%)  "
              f"{pos:>4,} ({pos/total*100:>3.0f}%)  "
              f"{neg:>4,} ({neg/total*100:>3.0f}%)  "
              f"{neu:>4,} ({neu/total*100:>3.0f}%)")

# ==================================================
# 5. SAVE OUTPUT
# ==================================================

df_claude_format.to_csv(OUTPUT_FILE, index=False, encoding='utf-8')
print(f"\n✅ Saved to: {OUTPUT_FILE}")

# ==================================================
# 6. SUMMARY
# ==================================================

print("\n" + "="*60)
print("✅ STEP 8 COMPLETE — FORMAT CONVERSION DONE!")
print("="*60)
print(f"\nOutput: {OUTPUT_FILE}")
print(f"Format: Same as temu_aspects.csv from Claude API")
print(f"Ready for: Merging with Claude data")
print(f"\nColumns:")
print(f"  - reviewId, rating, sentiment, text, aspects (JSON)")
print(f"  - aspect_* columns for each detected aspect")
print(f"  - source = 'bert_model'")

print(f"\n🎯 This file can now be:")
print(f"   1. Merged with Claude API results (10_final_merge_analysis.py)")
print(f"   2. Used standalone for BERT-only analysis")
print(f"   3. Fed into recommendation system")

print(f"\nNext step: Final merge & analysis (10_final_merge_analysis.py)")
print("="*60)
