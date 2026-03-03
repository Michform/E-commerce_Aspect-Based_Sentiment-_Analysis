import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

print("="*60)
print("STEP 2: OLIST DATA PREPARATION")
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
# 1. LOAD OLIST DATA
# ==================================================

input_file = os.path.join(DATA_RAW, "olist_order_reviews_dataset.csv")

print(f"\n📂 Loading: {input_file}")
if not os.path.exists(input_file):
    print(f"❌ File not found!")
    print(f"   Please download from Kaggle:")
    print(f"   https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce")
    print(f"   And place in: {DATA_RAW}/")
    exit(1)

df = pd.read_csv(input_file)
print(f"✅ Loaded {len(df):,} reviews")

# ==================================================
# 2. CLEAN & PREPARE
# ==================================================

print("\n🧹 Cleaning data...")

# Parse dates
df['review_creation_date'] = pd.to_datetime(df['review_creation_date'])
df['review_answer_timestamp'] = pd.to_datetime(df['review_answer_timestamp'])

# Time features
df['year'] = df['review_creation_date'].dt.year
df['month'] = df['review_creation_date'].dt.month
df['month_name'] = df['review_creation_date'].dt.strftime('%b %Y')
df['response_time_hours'] = (df['review_answer_timestamp'] - 
                              df['review_creation_date']).dt.total_seconds() / 3600

# Text features
df['has_text'] = df['review_comment_message'].notna()
df['has_title'] = df['review_comment_title'].notna()
df['text_length'] = df['review_comment_message'].fillna('').str.len()
df['word_count'] = df['review_comment_message'].fillna('').str.split().str.len()

# Sentiment
df['sentiment'] = df['review_score'].map({
    1: 'negative', 2: 'negative',
    3: 'neutral',
    4: 'positive', 5: 'positive'
})

# Filter with text
df_with_text = df[df['has_text'] & (df['text_length'] > 10)].copy()

print(f"✅ Reviews with usable text: {len(df_with_text):,} ({len(df_with_text)/len(df)*100:.1f}%)")

# ==================================================
# 3. OVERVIEW STATS
# ==================================================

print("\n📊 Overview:")
print(f"  Date range: {df['review_creation_date'].min().date()} → {df['review_creation_date'].max().date()}")
print(f"  Avg rating: {df['review_score'].mean():.2f}★")
print(f"  Avg text length: {df_with_text['text_length'].mean():.0f} chars")
print(f"  Avg word count: {df_with_text['word_count'].mean():.0f} words")

# ==================================================
# 4. EXPLORATORY VISUALIZATIONS
# ==================================================

print("\n📊 Generating visualizations...")

fig, axes = plt.subplots(2, 3, figsize=(18, 10))
fig.suptitle('Olist Brazilian E-commerce — Exploratory Analysis', 
             fontsize=16, fontweight='bold', y=1.01)

# Plot 1: Rating distribution
ax1 = axes[0, 0]
colors = ['#d32f2f', '#ef6c00', '#fbc02d', '#388e3c', '#1565c0']
rating_counts = df['review_score'].value_counts().sort_index()
bars = ax1.bar(rating_counts.index, rating_counts.values, color=colors)
ax1.set_title('Rating Distribution', fontweight='bold')
ax1.set_xlabel('Star Rating')
ax1.set_ylabel('Number of Reviews')
for bar, val in zip(bars, rating_counts.values):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 500,
             f'{val:,}', ha='center', va='bottom', fontweight='bold', fontsize=9)

# Plot 2: Sentiment
ax2 = axes[0, 1]
sentiment_counts = df['sentiment'].value_counts().reindex(['negative', 'neutral', 'positive'])
colors_s = ['#d32f2f', '#fbc02d', '#388e3c']
ax2.pie(sentiment_counts.values, labels=sentiment_counts.index,
        autopct='%1.1f%%', colors=colors_s, startangle=90)
ax2.set_title('Sentiment Distribution', fontweight='bold')

# Plot 3: Text vs No Text
ax3 = axes[0, 2]
text_counts = df['has_text'].value_counts()
bars = ax3.bar(['With Text', 'No Text'], 
               [text_counts.get(True, 0), text_counts.get(False, 0)], 
               color=['#388e3c', '#bdbdbd'])
ax3.set_title('Reviews With/Without Text', fontweight='bold')
ax3.set_ylabel('Count')

# Plot 4: Over time
ax4 = axes[1, 0]
monthly = df.groupby(df['review_creation_date'].dt.to_period('M')).size()
monthly.index = monthly.index.astype(str)
ax4.plot(monthly.index, monthly.values, marker='o', color='steelblue', linewidth=2)
ax4.fill_between(range(len(monthly)), monthly.values, alpha=0.3, color='steelblue')
ax4.set_xticks(range(0, len(monthly), 3))
ax4.set_xticklabels(monthly.index[::3], rotation=45, ha='right', fontsize=8)
ax4.set_title('Reviews Over Time', fontweight='bold')
ax4.set_ylabel('Count')
ax4.grid(axis='y', alpha=0.3)

# Plot 5: By year
ax5 = axes[1, 1]
yearly_avg = df.groupby('year')['review_score'].mean()
colors_y = ['#388e3c' if r >= 4 else '#fbc02d' if r >= 3 else '#d32f2f' 
            for r in yearly_avg.values]
bars = ax5.bar(yearly_avg.index.astype(str), yearly_avg.values, color=colors_y)
ax5.axhline(y=df['review_score'].mean(), color='black', linestyle='--', 
            alpha=0.5, label=f'Overall: {df["review_score"].mean():.2f}')
ax5.set_title('Avg Rating by Year', fontweight='bold')
ax5.set_ylim(0, 5.5)
ax5.legend()

# Plot 6: Length by rating
ax6 = axes[1, 2]
df_with_text[df_with_text['word_count'] <= 100].boxplot(
    column='word_count', by='review_score', ax=ax6,
    patch_artist=True, boxprops=dict(facecolor='steelblue', alpha=0.5))
ax6.set_title('Review Length by Rating', fontweight='bold')
ax6.set_xlabel('Star Rating')
ax6.set_ylabel('Word Count')
plt.sca(ax6)
plt.title('Review Length by Rating')

plt.tight_layout()
viz_path = os.path.join(OUTPUT_VIZ, 'olist_eda.png')
plt.savefig(viz_path, dpi=150, bbox_inches='tight')
plt.show()
print(f"✅ Saved: {viz_path}")

# ==================================================
# 5. SAVE CLEAN DATA
# ==================================================

df_clean = df_with_text.copy()
df_clean = df_clean.rename(columns={
    'review_comment_message': 'text',
    'review_comment_title': 'title',
    'review_score': 'rating',
    'review_creation_date': 'date',
    'review_id': 'reviewId',
    'order_id': 'orderId'
})

df_clean['source'] = 'olist'
df_clean['language'] = 'pt'
df_clean['country'] = 'BR'

cols_to_keep = [
    'reviewId', 'orderId', 'text', 'title', 'rating', 'sentiment',
    'date', 'year', 'month', 'month_name',
    'source', 'language', 'country',
    'text_length', 'word_count'
]

df_final = df_clean[cols_to_keep].copy()
output_path = os.path.join(DATA_PROCESSED, "olist_reviews_clean.csv")
df_final.to_csv(output_path, index=False, encoding='utf-8')

print(f"\n✅ Saved: {output_path}")
print(f"   Rows: {len(df_final):,}")

print("\n" + "="*60)
print("✅ STEP 2 COMPLETE — Olist data ready!")
print("="*60)
