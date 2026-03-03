import os
import pandas as pd

print("="*60)
print("STEP 3: MERGE TEMU + OLIST")
print("="*60)

# ==================================================
# CONFIGURATION - RELATIVE PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_PROCESSED = os.path.join(PROJECT_ROOT, "data", "processed")

# Create directory if needed
os.makedirs(DATA_PROCESSED, exist_ok=True)

# ==================================================
# 1. LOAD CLEAN DATASETS
# ==================================================

print("\n📂 Loading clean data...")

temu_file = os.path.join(DATA_PROCESSED, "temu_reviews_clean.csv")
olist_file = os.path.join(DATA_PROCESSED, "olist_reviews_clean.csv")

# Check files exist
if not os.path.exists(temu_file):
    print(f"❌ File not found: {temu_file}")
    print(f"   Run '01_data_prep_temu.py' first!")
    exit(1)

if not os.path.exists(olist_file):
    print(f"❌ File not found: {olist_file}")
    print(f"   Run '02_data_prep_olist.py' first!")
    exit(1)

temu = pd.read_csv(temu_file)
olist = pd.read_csv(olist_file)

print(f"✅ Temu:  {len(temu):,} reviews")
print(f"✅ Olist: {len(olist):,} reviews")

# ==================================================
# 2. ALIGN SCHEMAS
# ==================================================

print("\n🔧 Aligning schemas...")

# Add missing columns to Temu
if 'orderId' not in temu.columns:
    temu['orderId'] = None
if 'source' not in temu.columns:
    temu['source'] = 'temu'

# Add missing columns to Olist
if 'verified' not in olist.columns:
    olist['verified'] = False
if 'has_response' not in olist.columns:
    olist['has_response'] = False
if 'company_response' not in olist.columns:
    olist['company_response'] = None
if 'reviewer_name' not in olist.columns:
    olist['reviewer_name'] = None

# Common columns
common_cols = [
    'reviewId', 'text', 'title', 'rating', 'sentiment',
    'date', 'year', 'month', 'month_name',
    'source', 'language', 'country',
    'text_length', 'word_count'
]

# Ensure all common columns exist
for col in common_cols:
    if col not in temu.columns:
        temu[col] = None
    if col not in olist.columns:
        olist[col] = None

print(f"✅ Aligned to {len(common_cols)} common columns")

# ==================================================
# 3. MERGE
# ==================================================

print("\n🔗 Merging...")

df_merged = pd.concat([
    temu[common_cols],
    olist[common_cols]
], ignore_index=True)

df_merged['date'] = pd.to_datetime(df_merged['date'], errors='coerce')

# Deduplicate
before = len(df_merged)
df_merged = df_merged.drop_duplicates(subset='reviewId', keep='first')
after = len(df_merged)

print(f"✅ Merged: {len(df_merged):,} reviews")
if before != after:
    print(f"   Removed {before-after:,} duplicates")

# ==================================================
# 4. OVERVIEW
# ==================================================

print("\n" + "="*60)
print("UNIFIED DATASET OVERVIEW")
print("="*60)
print(f"Total reviews:  {len(df_merged):,}")
print(f"Date range:     {df_merged['date'].min().date()} → {df_merged['date'].max().date()}")
print(f"Avg rating:     {df_merged['rating'].mean():.2f}★")

print("\n📊 By Source:")
for source, count in df_merged['source'].value_counts().items():
    pct = count / len(df_merged) * 100
    print(f"   {source:10s} {count:>6,}  ({pct:>5.1f}%)")

print("\n🌍 By Language:")
for lang, count in df_merged['language'].value_counts().head(5).items():
    pct = count / len(df_merged) * 100
    print(f"   {lang:5s} {count:>6,}  ({pct:>5.1f}%)")

print("\n⭐ Ratings:")
for r, count in df_merged['rating'].value_counts().sort_index().items():
    pct = count / len(df_merged) * 100
    bar = '█' * int(pct / 2)
    print(f"   {r}★  {count:>6,}  ({pct:>5.1f}%)  {bar}")

# ==================================================
# 5. SAVE OUTPUTS
# ==================================================

print("\n💾 Saving files...")

# Full dataset
full_path = os.path.join(DATA_PROCESSED, "unified_reviews.csv")
df_merged.to_csv(full_path, index=False, encoding='utf-8')
print(f"✅ unified_reviews.csv ({len(df_merged):,} rows)")

# Portuguese only
df_pt = df_merged[df_merged['language'] == 'pt']
pt_path = os.path.join(DATA_PROCESSED, "unified_reviews_portuguese.csv")
df_pt.to_csv(pt_path, index=False, encoding='utf-8')
print(f"✅ unified_reviews_portuguese.csv ({len(df_pt):,} rows)")

# Polarized (no neutral)
df_polarized = df_merged[df_merged['sentiment'].isin(['negative', 'positive'])]
polarized_path = os.path.join(DATA_PROCESSED, "unified_reviews_polarized.csv")
df_polarized.to_csv(polarized_path, index=False, encoding='utf-8')
print(f"✅ unified_reviews_polarized.csv ({len(df_polarized):,} rows)")

print("\n" + "="*60)
print("✅ STEP 3 COMPLETE — Data merged!")
print("="*60)
print("\nReady for Claude API aspect extraction!")
