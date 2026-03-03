import os
import pandas as pd
import json
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

print("="*60)
print("STEP 10: FINAL ANALYSIS — CLAUDE + BERT (46K)")
print("="*60)

# ==================================================
# CONFIGURATION - RELATIVE PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")
OUTPUT_VIZ = os.path.join(PROJECT_ROOT, "outputs", "visualizations")

# Create directories
os.makedirs(OUTPUT_VIZ, exist_ok=True)

CLAUDE_FILE = os.path.join(DATA_OUTPUTS, "temu_aspects.csv")
BERT_FILE = os.path.join(DATA_OUTPUTS, "bert_36k_claude_format.csv")
OUTPUT_FILE = os.path.join(DATA_OUTPUTS, "final_combined_46k.csv")
VIZ_OUTPUT = os.path.join(OUTPUT_VIZ, "final_combined_analysis.png")

# ==================================================
# 1. LOAD BOTH DATASETS
# ==================================================

print("\n📂 Loading datasets...")

if not os.path.exists(CLAUDE_FILE):
    print(f"❌ Claude file not found: {CLAUDE_FILE}")
    print(f"   Run '04_aspect_extraction_claude.py' first!")
    exit(1)

if not os.path.exists(BERT_FILE):
    print(f"❌ BERT file not found: {BERT_FILE}")
    print(f"   Run '08_convert_bert_format.py' first!")
    exit(1)

claude_df = pd.read_csv(CLAUDE_FILE)
bert_df = pd.read_csv(BERT_FILE)

print(f"✅ Claude API: {len(claude_df):,} reviews")
print(f"✅ BERT Model: {len(bert_df):,} reviews")

# ==================================================
# 2. NORMALIZE COLUMNS & FIX SOURCE ATTRIBUTION
# ==================================================

print("\n🔧 Normalizing columns...")

# Ensure both have same core columns
core_columns = ['reviewId', 'rating', 'sentiment', 'text', 'aspects', 'source']

# CRITICAL: Explicitly set source for Claude data
# Claude CSV might have source='temu' or 'unknown', we need to mark it as 'claude_api'
print("   Setting Claude data source to 'claude_api'...")
claude_df['source'] = 'claude_api'

# BERT data should be 'bert_model'
if 'source' not in bert_df.columns or bert_df['source'].isna().all():
    bert_df['source'] = 'bert_model'
else:
    # Standardize BERT source names
    bert_df['source'] = bert_df['source'].replace({
        'bert_prediction': 'bert_model',
        'unknown': 'bert_model'
    })
    # Any remaining non-olist sources become bert_model
    bert_df.loc[~bert_df['source'].isin(['olist', 'olist_data']), 'source'] = 'bert_model'

# Standardize olist naming
bert_df['source'] = bert_df['source'].replace({'olist_data': 'olist'})

print(f"   Claude source set: {claude_df['source'].value_counts().to_dict()}")
print(f"   BERT sources: {bert_df['source'].value_counts().to_dict()}")

# Make sure text column exists
for df_temp in [claude_df, bert_df]:
    if 'text' not in df_temp.columns and 'reviewDescription' in df_temp.columns:
        df_temp['text'] = df_temp['reviewDescription']

# Select only columns that exist in both
claude_cols = set(claude_df.columns)
bert_cols = set(bert_df.columns)
common_cols = list(claude_cols & bert_cols)

# Make sure we have the essentials
essential = ['reviewId', 'rating', 'text', 'aspects', 'source']
for col in essential:
    if col not in common_cols and col in essential:
        common_cols.append(col)

print(f"✅ Using {len(common_cols)} common columns")

# ==================================================
# 3. SMART MERGE (PREFER CLAUDE OVER BERT)
# ==================================================

print("\n🔗 Merging datasets with smart overlap handling...")

# Strategy: Keep Claude labels when available, use BERT for rest
# Since Claude processed first ~10K reviews, BERT likely processed same ones

# Identify overlapping reviewIds
claude_ids = set(claude_df['reviewId'])
bert_ids = set(bert_df['reviewId'])
overlap_ids = claude_ids & bert_ids

print(f"   Claude reviews: {len(claude_ids):,}")
print(f"   BERT reviews: {len(bert_ids):,}")
print(f"   Overlap: {len(overlap_ids):,}")

# Keep all Claude reviews (they're higher quality)
df_claude_kept = claude_df[common_cols].copy()

# Keep only BERT reviews NOT in Claude dataset
df_bert_unique = bert_df[~bert_df['reviewId'].isin(overlap_ids)][common_cols].copy()

print(f"   Keeping from Claude: {len(df_claude_kept):,}")
print(f"   Keeping from BERT (unique): {len(df_bert_unique):,}")

# Merge
df_combined = pd.concat([
    df_claude_kept,
    df_bert_unique
], ignore_index=True)

# Final deduplication (just in case)
before = len(df_combined)
df_combined = df_combined.drop_duplicates(subset='reviewId', keep='first')
after = len(df_combined)

print(f"✅ Combined: {len(df_combined):,} reviews")
if before != after:
    print(f"   Removed {before-after:,} final duplicates")

# ==================================================
# 4. UNIFIED ASPECT ANALYSIS
# ==================================================

print("\n" + "="*60)
print("📊 UNIFIED ASPECT ANALYSIS (ALL 46K)")
print("="*60)

aspect_sentiment = {}
aspect_by_source = {'claude_api': {}, 'bert_model': {}}

for idx, row in df_combined.iterrows():
    try:
        aspects = json.loads(row['aspects'])
        source = row['source']
        
        for aspect, sentiment in aspects.items():
            # Overall
            if aspect not in aspect_sentiment:
                aspect_sentiment[aspect] = {'positive': 0, 'negative': 0, 'neutral': 0}
            if sentiment in aspect_sentiment[aspect]:
                aspect_sentiment[aspect][sentiment] += 1
            
            # By source
            if aspect not in aspect_by_source[source]:
                aspect_by_source[source][aspect] = {'positive': 0, 'negative': 0, 'neutral': 0}
            if sentiment in aspect_by_source[source][aspect]:
                aspect_by_source[source][aspect][sentiment] += 1
    except:
        continue

sorted_aspects = sorted(aspect_sentiment.items(), 
                       key=lambda x: sum(x[1].values()), 
                       reverse=True)

print(f"\n{'Aspect':<25} {'Total':>8} {'Positive':>10} {'Negative':>10} {'Neutral':>10}")
print("-"*75)

for aspect, counts in sorted_aspects[:10]:
    if aspect == 'no_aspects':
        continue
    total = sum(counts.values())
    pct = total / len(df_combined) * 100
    pos = counts['positive']
    neg = counts['negative']
    neu = counts['neutral']
    
    print(f"{aspect:<25} {total:>8,} ({pct:>4.1f}%)  "
          f"{pos:>4,} ({pos/total*100:>3.0f}%)  "
          f"{neg:>4,} ({neg/total*100:>3.0f}%)  "
          f"{neu:>4,} ({neu/total*100:>3.0f}%)")

# ==================================================
# 5. SOURCE COMPARISON
# ==================================================

print("\n" + "="*60)
print("🔍 CLAUDE vs BERT COMPARISON")
print("="*60)

print(f"\n{'Aspect':<20} {'Claude Neg%':>12} {'BERT Neg%':>12} {'Difference':>12}")
print("-"*60)

for aspect in ['delivery', 'quality', 'customer_service', 'accuracy', 'price', 'returns']:
    if aspect in aspect_by_source['claude_api'] and aspect in aspect_by_source['bert_model']:
        c_counts = aspect_by_source['claude_api'][aspect]
        b_counts = aspect_by_source['bert_model'][aspect]
        
        c_total = sum(c_counts.values())
        b_total = sum(b_counts.values())
        
        if c_total > 0 and b_total > 0:
            c_neg_pct = c_counts['negative'] / c_total * 100
            b_neg_pct = b_counts['negative'] / b_total * 100
            diff = b_neg_pct - c_neg_pct
            
            print(f"{aspect:<20} {c_neg_pct:>11.0f}% {b_neg_pct:>11.0f}% {diff:>+11.0f}%")

# ==================================================
# 6. ASPECT SCORES (COMBINED)
# ==================================================

print("\n" + "="*60)
print("🏆 FINAL ASPECT RANKINGS (46K REVIEWS)")
print("="*60)

aspect_scores = []
for aspect, counts in sorted_aspects:
    if aspect == 'no_aspects':
        continue
    total = sum(counts.values())
    if total < 100:
        continue
    
    score = (counts['positive'] - counts['negative']) / total
    aspect_scores.append({
        'aspect': aspect,
        'score': score,
        'count': total,
        'pos_pct': counts['positive'] / total * 100,
        'neg_pct': counts['negative'] / total * 100
    })

aspect_scores = sorted(aspect_scores, key=lambda x: x['score'], reverse=True)

print(f"\n{'Aspect':<20} {'Score':>8} {'Count':>10} {'Pos%':>8} {'Neg%':>8}")
print("-"*60)
for a in aspect_scores:
    emoji = '🟢' if a['score'] > 0.3 else '🟡' if a['score'] > -0.3 else '🔴'
    print(f"{emoji} {a['aspect']:<17} {a['score']:>7.2f} {a['count']:>10,}  "
          f"{a['pos_pct']:>6.0f}%  {a['neg_pct']:>6.0f}%")

# ==================================================
# 7. VISUALIZATIONS
# ==================================================

print("\n📊 Generating final visualizations...")

fig = plt.figure(figsize=(18, 12))
gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)

fig.suptitle('Complete Analysis: Claude API + BERT Model (46,850 Reviews)', 
             fontsize=16, fontweight='bold')

# Plot 1: Source breakdown
ax1 = fig.add_subplot(gs[0, 0])
source_counts = df_combined['source'].value_counts()
colors_src = ['#1976d2', '#388e3c']
bars = ax1.bar(source_counts.index, source_counts.values, color=colors_src)
ax1.set_title('Reviews by Source', fontweight='bold')
ax1.set_ylabel('Count')
for bar in bars:
    height = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width()/2, height,
             f'{int(height):,}', ha='center', va='bottom', fontweight='bold')

# Plot 2: Aspect sentiment scores
ax2 = fig.add_subplot(gs[0, 1:])
top8 = pd.DataFrame(aspect_scores).head(8)
colors = ['#388e3c' if x > 0.3 else '#fbc02d' if x > -0.3 else '#d32f2f' 
          for x in top8['score']]
bars = ax2.barh(top8['aspect'], top8['score'], color=colors)
ax2.axvline(x=0, color='black', linestyle='--', linewidth=1)
ax2.set_xlabel('Sentiment Score', fontweight='bold')
ax2.set_title('Top 8 Aspects by Sentiment (Combined)', fontweight='bold')
ax2.set_xlim(-1, 1)

# Plot 3: Mention frequency
ax3 = fig.add_subplot(gs[1, 0])
top_freq = pd.DataFrame(aspect_scores).nlargest(8, 'count')
ax3.barh(top_freq['aspect'], top_freq['count'], color='steelblue')
ax3.set_xlabel('Mentions', fontweight='bold')
ax3.set_title('Most Mentioned Aspects', fontweight='bold')

# Plot 4: Claude vs BERT comparison
ax4 = fig.add_subplot(gs[1, 1:])
comparison_data = []
for aspect in ['delivery', 'quality', 'customer_service', 'accuracy', 'price', 'returns']:
    if aspect in aspect_by_source['claude_api'] and aspect in aspect_by_source['bert_model']:
        c_counts = aspect_by_source['claude_api'][aspect]
        b_counts = aspect_by_source['bert_model'][aspect]
        c_total = sum(c_counts.values())
        b_total = sum(b_counts.values())
        if c_total > 0 and b_total > 0:
            comparison_data.append({
                'aspect': aspect,
                'claude': c_counts['negative'] / c_total * 100,
                'bert': b_counts['negative'] / b_total * 100
            })

if comparison_data:
    df_comp = pd.DataFrame(comparison_data)
    x = np.arange(len(df_comp))
    width = 0.35
    ax4.bar(x - width/2, df_comp['claude'], width, label='Claude API', color='#1976d2')
    ax4.bar(x + width/2, df_comp['bert'], width, label='BERT Model', color='#388e3c')
    ax4.set_ylabel('Negative %', fontweight='bold')
    ax4.set_title('Claude vs BERT: Negative Sentiment %', fontweight='bold')
    ax4.set_xticks(x)
    ax4.set_xticklabels(df_comp['aspect'], rotation=45, ha='right')
    ax4.legend()
else:
    # No comparison data - show message
    ax4.text(0.5, 0.5, 'No comparison data available\n(Possible overlap issue)', 
             ha='center', va='center', fontsize=12, color='gray')
    ax4.set_title('Claude vs BERT Comparison', fontweight='bold')
    ax4.axis('off')

# Plot 5: Sentiment distribution (stacked)
ax5 = fig.add_subplot(gs[2, :2])
top6_aspects = [a['aspect'] for a in aspect_scores[:6]]
sentiment_data = []
for aspect in top6_aspects:
    counts = aspect_sentiment[aspect]
    total = sum(counts.values())
    sentiment_data.append({
        'aspect': aspect,
        'negative': counts['negative'] / total * 100,
        'neutral': counts['neutral'] / total * 100,
        'positive': counts['positive'] / total * 100
    })

df_sent = pd.DataFrame(sentiment_data).set_index('aspect')
df_sent[['negative', 'neutral', 'positive']].plot(
    kind='barh', stacked=True, ax=ax5,
    color=['#d32f2f', '#fbc02d', '#388e3c']
)
ax5.set_xlabel('Percentage (%)', fontweight='bold')
ax5.set_title('Sentiment Distribution (Top 6 Aspects)', fontweight='bold')
ax5.legend(title='Sentiment', loc='center left', bbox_to_anchor=(1, 0.5))

# Plot 6: Rating distribution
ax6 = fig.add_subplot(gs[2, 2])
rating_counts = df_combined['rating'].value_counts().sort_index()
colors_rating = ['#d32f2f', '#ef6c00', '#fbc02d', '#388e3c', '#1565c0']
bars = ax6.bar(rating_counts.index, rating_counts.values, color=colors_rating)
ax6.set_xlabel('Star Rating', fontweight='bold')
ax6.set_ylabel('Count', fontweight='bold')
ax6.set_title('Overall Rating Distribution', fontweight='bold')
ax6.set_xticks([1,2,3,4,5])
for bar, val in zip(bars, rating_counts.values):
    ax6.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
             f'{val:,}', ha='center', va='bottom', fontsize=8, fontweight='bold')

plt.savefig(VIZ_OUTPUT, dpi=150, bbox_inches='tight')
plt.show()
print(f"✅ Saved: {VIZ_OUTPUT}")

# ==================================================
# 8. SAVE COMBINED DATASET
# ==================================================

df_combined.to_csv(OUTPUT_FILE, index=False, encoding='utf-8')
print(f"💾 Saved: {OUTPUT_FILE} ({len(df_combined):,} reviews)")

# ==================================================
# 9. FINAL BUSINESS INSIGHTS
# ==================================================

print("\n" + "="*60)
print("📈 FINAL BUSINESS INSIGHTS")
print("="*60)

best_3 = aspect_scores[:3]
worst_3 = aspect_scores[-3:]

print("\n✅ TOP STRENGTHS (What customers love):")
for i, a in enumerate(best_3, 1):
    print(f"   {i}. {a['aspect'].upper()}")
    print(f"      Score: {a['score']:+.2f} | {a['pos_pct']:.0f}% positive mentions")
    print(f"      Found in {a['count']:,} reviews")

print("\n❌ CRITICAL WEAKNESSES (Fix these first):")
for i, a in enumerate(worst_3, 1):
    print(f"   {i}. {a['aspect'].upper()}")
    print(f"      Score: {a['score']:+.2f} | {a['neg_pct']:.0f}% negative mentions")
    print(f"      Found in {a['count']:,} reviews")

# ==================================================
# 10. PROJECT COMPLETE
# ==================================================

print("\n" + "="*60)
print("🎉 PROJECT COMPLETE!")
print("="*60)

# Get actual counts by source
source_counts = df_combined['source'].value_counts()
claude_count = source_counts.get('claude_api', 0)
bert_count = source_counts.get('bert_model', 0)
other_counts = {k: v for k, v in source_counts.items() if k not in ['claude_api', 'bert_model']}

print(f"""
FINAL DATASET:
- Total reviews: {len(df_combined):,}
- Claude API: {claude_count:,} (high-quality labels)
- BERT Model: {bert_count:,} (scaled predictions)
- Other sources: {dict(other_counts) if other_counts else 'None'}

FILES CREATED:
✅ {OUTPUT_FILE}
✅ {VIZ_OUTPUT}

READY FOR:
- Recommendation system (11_recommendation_system.py)
- Portfolio presentation
- GitHub documentation
- Interview demonstrations

🚀 You've built a production-grade NLP system!
""")
print("="*60)
