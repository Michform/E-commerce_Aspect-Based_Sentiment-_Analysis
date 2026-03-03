import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import json

print("="*60)
print("STEP 1: TEMU DATA PREPARATION")
print("="*60)

# ==================================================
# CONFIGURATION - RELATIVE PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_RAW = os.path.join(PROJECT_ROOT, "data", "raw")
DATA_PROCESSED = os.path.join(PROJECT_ROOT, "data", "processed")
OUTPUT_VIZ = os.path.join(PROJECT_ROOT, "outputs", "visualizations")

# Create directories if they don't exist
os.makedirs(DATA_PROCESSED, exist_ok=True)
os.makedirs(OUTPUT_VIZ, exist_ok=True)

# ==================================================
# 1. LOAD TEMU FILES
# ==================================================

print("\n📂 Loading Temu files...")

Review1 = pd.read_csv(os.path.join(DATA_RAW, "trustpilot-reviews.csv"))
Review2 = pd.read_csv(os.path.join(DATA_RAW, "trustpilot-reviews1.csv"))

with open(os.path.join(DATA_RAW, "trustpilot-reviews3.json"), "r", encoding="utf-8") as f:
    data = json.load(f)
Review_json = pd.DataFrame(data)

print(f"  File 1: {len(Review1):,} reviews")
print(f"  File 2: {len(Review2):,} reviews")
print(f"  File 3: {len(Review_json):,} reviews")

# ==================================================
# 2. MERGE & DEDUPLICATE
# ==================================================

df_all = pd.concat([Review1, Review2, Review_json], ignore_index=True)

before = len(df_all)
df_all = df_all.drop_duplicates(subset='reviewId')
after = len(df_all)

print(f"\n🔗 Combined: {before:,} → {after:,} after deduplication")
print(f"   Duplicates removed: {before - after:,}")

# ==================================================
# 3. CLEAN & NORMALIZE
# ==================================================

print("\n🧹 Cleaning data...")

# Rename columns
df_all = df_all.rename(columns={
    'reviewDescription': 'text',
    'reviewRatingScore': 'rating',
    'reviewTitle': 'title',
    'reviewDate': 'date',
    'reviewer': 'reviewer_name',
    'reviewersCountry': 'country',
    'reviewLanguage': 'language',
    'isReviewVerified': 'verified',
    'reviewCompanyResponse': 'company_response',
})

# Parse dates
df_all['date'] = pd.to_datetime(df_all['date'], utc=True, errors='coerce')
df_all['year'] = df_all['date'].dt.year
df_all['month'] = df_all['date'].dt.month
df_all['month_name'] = df_all['date'].dt.strftime('%b %Y')

# Text features
df_all['text_length'] = df_all['text'].fillna('').str.len()
df_all['word_count'] = df_all['text'].fillna('').str.split().str.len()

# Company response
df_all['has_response'] = df_all['company_response'].notna() & \
                         (df_all['company_response'].str.strip() != '')

# Sentiment
df_all['sentiment'] = df_all['rating'].map({
    1: 'negative', 2: 'negative',
    3: 'neutral',
    4: 'positive', 5: 'positive'
})

# Filter usable reviews
df_clean = df_all[df_all['text'].notna() & (df_all['text_length'] > 20)].copy()

print(f"✅ After cleaning: {len(df_clean):,} reviews with usable text")

# ==================================================
# 4. EXPLORATORY ANALYSIS
# ==================================================

print("\n📊 Generating visualizations...")

fig, axes = plt.subplots(2, 3, figsize=(18, 10))
fig.suptitle('Temu Trustpilot Reviews — Exploratory Analysis', 
             fontsize=16, fontweight='bold', y=1.01)

# Plot 1: Rating distribution
ax1 = axes[0, 0]
colors = ['#d32f2f', '#ef6c00', '#fbc02d', '#388e3c', '#1565c0']
rating_counts = df_clean['rating'].value_counts().sort_index()
bars = ax1.bar(rating_counts.index, rating_counts.values, color=colors)
ax1.set_title('Rating Distribution', fontweight='bold')
ax1.set_xlabel('Star Rating')
ax1.set_ylabel('Number of Reviews')
for bar, val in zip(bars, rating_counts.values):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
             str(val), ha='center', va='bottom', fontweight='bold')

# Plot 2: Sentiment
ax2 = axes[0, 1]
sentiment_counts = df_clean['sentiment'].value_counts()
colors_s = ['#d32f2f', '#fbc02d', '#388e3c']
ax2.pie(sentiment_counts.values, labels=sentiment_counts.index,
        autopct='%1.1f%%', colors=colors_s, startangle=90)
ax2.set_title('Sentiment Distribution', fontweight='bold')

# Plot 3: Languages
ax3 = axes[0, 2]
top_langs = df_clean['language'].value_counts().head(8)
ax3.barh(top_langs.index[::-1], top_langs.values[::-1], color='steelblue')
ax3.set_title('Reviews by Language', fontweight='bold')
ax3.set_xlabel('Number of Reviews')

# Plot 4: Over time
ax4 = axes[1, 0]
monthly = df_clean.groupby(df_clean['date'].dt.to_period('M')).size()
monthly.index = monthly.index.astype(str)
ax4.plot(monthly.index, monthly.values, marker='o', color='steelblue', linewidth=2)
ax4.fill_between(range(len(monthly)), monthly.values, alpha=0.3, color='steelblue')
ax4.set_xticks(range(len(monthly)))
ax4.set_xticklabels(monthly.index, rotation=45, ha='right', fontsize=8)
ax4.set_title('Reviews Over Time', fontweight='bold')
ax4.set_ylabel('Number of Reviews')

# Plot 5: By country
ax5 = axes[1, 1]
top_countries = df_clean['country'].value_counts().head(8).index
country_ratings = df_clean[df_clean['country'].isin(top_countries)] \
                    .groupby('country')['rating'].mean().sort_values()
colors_c = ['#d32f2f' if r < 2.5 else '#fbc02d' if r < 3.5 else '#388e3c' 
            for r in country_ratings.values]
ax5.barh(country_ratings.index, country_ratings.values, color=colors_c)
ax5.axvline(x=df_clean['rating'].mean(), color='black', linestyle='--', 
            alpha=0.5, label=f'Overall avg: {df_clean["rating"].mean():.1f}')
ax5.set_title('Avg Rating by Country', fontweight='bold')
ax5.set_xlabel('Average Rating')
ax5.legend()

# Plot 6: Length by rating
ax6 = axes[1, 2]
df_clean.boxplot(column='word_count', by='rating', ax=ax6, 
                 patch_artist=True,
                 boxprops=dict(facecolor='steelblue', alpha=0.5))
ax6.set_title('Review Length by Rating', fontweight='bold')
ax6.set_xlabel('Star Rating')
ax6.set_ylabel('Word Count')
plt.sca(ax6)
plt.title('Review Length by Rating')

plt.tight_layout()
viz_path = os.path.join(OUTPUT_VIZ, 'temu_eda.png')
plt.savefig(viz_path, dpi=150, bbox_inches='tight')
plt.show()
print(f"✅ Saved: {viz_path}")

# ==================================================
# 5. SAVE CLEAN DATA
# ==================================================

cols_to_keep = [
    'reviewId', 'text', 'title', 'rating', 'sentiment',
    'date', 'year', 'month', 'month_name',
    'reviewer_name', 'country', 'language',
    'verified', 'has_response', 'company_response',
    'text_length', 'word_count'
]

df_final = df_clean[cols_to_keep].copy()
output_path = os.path.join(DATA_PROCESSED, "temu_reviews_clean.csv")
df_final.to_csv(output_path, index=False, encoding='utf-8')

print(f"\n✅ Saved: {output_path}")
print(f"   Rows: {len(df_final):,}")
print(f"   Columns: {len(df_final.columns)}")

print("\n" + "="*60)
print("✅ STEP 1 COMPLETE — Temu data ready!")
print("="*60)
