import os
import pandas as pd
import numpy as np
import json
import matplotlib.pyplot as plt
import seaborn as sns

print("="*60)
print("STEP 9: ANALYZE BERT RESULTS (36K)")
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

INPUT_FILE = os.path.join(DATA_OUTPUTS, "bert_36k_claude_format.csv")
VIZ_OUTPUT = os.path.join(OUTPUT_VIZ, "bert_36k_analysis.png")

# ==================================================
# 1. LOAD BERT PREDICTIONS
# ==================================================

print(f"\n📂 Loading: {INPUT_FILE}")
if not os.path.exists(INPUT_FILE):
    print(f"❌ File not found!")
    print(f"   Run '08_convert_bert_format.py' first!")
    exit(1)

df = pd.read_csv(INPUT_FILE)
print(f"✅ Loaded {len(df):,} BERT predictions")

# ==================================================
# 2. ASPECT ANALYSIS
# ==================================================

print("\n" + "="*60)
print("📊 ASPECT FREQUENCY & SENTIMENT")
print("="*60)

aspect_sentiment = {}
for aspects_str in df['aspects']:
    try:
        aspects = json.loads(aspects_str)
        for aspect, sentiment in aspects.items():
            if aspect not in aspect_sentiment:
                aspect_sentiment[aspect] = {'positive': 0, 'negative': 0, 'neutral': 0}
            if sentiment in aspect_sentiment[aspect]:
                aspect_sentiment[aspect][sentiment] += 1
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
    pct = total / len(df) * 100
    pos = counts['positive']
    neg = counts['negative']
    neu = counts['neutral']
    
    print(f"{aspect:<25} {total:>8,} ({pct:>4.1f}%)  "
          f"{pos:>4,} ({pos/total*100:>3.0f}%)  "
          f"{neg:>4,} ({neg/total*100:>3.0f}%)  "
          f"{neu:>4,} ({neu/total*100:>3.0f}%)")

# ==================================================
# 3. ASPECT SCORES
# ==================================================

print("\n" + "="*60)
print("🏆 ASPECT RANKINGS")
print("="*60)

aspect_scores = []
for aspect, counts in sorted_aspects:
    if aspect == 'no_aspects':
        continue
    total = sum(counts.values())
    if total < 50:  # min 50 mentions
        continue
    
    score = (counts['positive'] - counts['negative']) / total
    aspect_scores.append({
        'aspect': aspect,
        'avg_sentiment': score,
        'mention_count': total,
        'pos_pct': counts['positive'] / total * 100,
        'neg_pct': counts['negative'] / total * 100
    })

aspect_scores = sorted(aspect_scores, key=lambda x: x['avg_sentiment'], reverse=True)

print(f"\n{'Aspect':<20} {'Score':>8} {'Mentions':>10} {'Pos%':>8} {'Neg%':>8}")
print("-"*65)
for a in aspect_scores:
    emoji = '🟢' if a['avg_sentiment'] > 0.3 else '🟡' if a['avg_sentiment'] > -0.3 else '🔴'
    print(f"{emoji} {a['aspect']:<17} {a['avg_sentiment']:>7.2f} {a['mention_count']:>10,}  "
          f"{a['pos_pct']:>6.0f}%  {a['neg_pct']:>6.0f}%")

# ==================================================
# 4. VISUALIZATIONS
# ==================================================

print("\n📊 Generating visualizations...")

fig, axes = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle('BERT Model (36K Reviews) — Aspect Analysis', 
             fontsize=16, fontweight='bold')

# Plot 1: Aspect sentiment scores
ax1 = axes[0, 0]
top_aspects = pd.DataFrame(aspect_scores).head(8)
colors = ['#388e3c' if x > 0.3 else '#fbc02d' if x > -0.3 else '#d32f2f' 
          for x in top_aspects['avg_sentiment']]
bars = ax1.barh(top_aspects['aspect'], top_aspects['avg_sentiment'], color=colors)
ax1.axvline(x=0, color='black', linestyle='--', linewidth=1)
ax1.set_xlabel('Sentiment Score', fontweight='bold')
ax1.set_title('Top 8 Aspects by Sentiment', fontweight='bold')
ax1.set_xlim(-1, 1)

# Plot 2: Mention frequency
ax2 = axes[0, 1]
top_freq = pd.DataFrame(aspect_scores).nlargest(8, 'mention_count')
ax2.barh(top_freq['aspect'], top_freq['mention_count'], color='steelblue')
ax2.set_xlabel('Number of Mentions', fontweight='bold')
ax2.set_title('Most Mentioned Aspects', fontweight='bold')

# Plot 3: Sentiment distribution stacked bar
ax3 = axes[1, 0]
top6 = [a['aspect'] for a in aspect_scores[:6]]
sentiment_data = []
for aspect in top6:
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
    kind='barh', stacked=True, ax=ax3,
    color=['#d32f2f', '#fbc02d', '#388e3c']
)
ax3.set_xlabel('Percentage (%)', fontweight='bold')
ax3.set_title('Sentiment Distribution (Top 6)', fontweight='bold')
ax3.legend(title='Sentiment')

# Plot 4: Rating distribution
ax4 = axes[1, 1]
rating_counts = df['rating'].value_counts().sort_index()
colors_rating = ['#d32f2f', '#ef6c00', '#fbc02d', '#388e3c', '#1565c0']
bars = ax4.bar(rating_counts.index, rating_counts.values, color=colors_rating)
ax4.set_xlabel('Star Rating', fontweight='bold')
ax4.set_ylabel('Number of Reviews', fontweight='bold')
ax4.set_title('Overall Rating Distribution', fontweight='bold')
ax4.set_xticks([1,2,3,4,5])

plt.tight_layout()
plt.savefig(VIZ_OUTPUT, dpi=150, bbox_inches='tight')
plt.show()
print(f"✅ Saved: {VIZ_OUTPUT}")

# ==================================================
# 5. RECOMMENDATION ENGINE DEMO
# ==================================================

print("\n" + "="*60)
print("🎯 RECOMMENDATION SYSTEM DEMO (BERT 36K)")
print("="*60)

def recommend_by_preferences(df, preferences, top_n=3):
    matches = []
    for idx, row in df.iterrows():
        try:
            aspects = json.loads(row['aspects'])
            match = all(aspects.get(k) == v for k, v in preferences.items())
            if match:
                matches.append({
                    'reviewId': row['reviewId'],
                    'rating': row['rating'],
                    'aspects': aspects,
                    'text': row['text']
                })
        except:
            continue
    return sorted(matches, key=lambda x: x['rating'], reverse=True)[:top_n]

profiles = [
    {'name': 'Quality Seeker', 'prefs': {'quality': 'positive'}},
    {'name': 'Fast Delivery', 'prefs': {'delivery': 'positive'}},
    {'name': 'Value Buyer', 'prefs': {'price': 'positive', 'quality': 'positive'}}
]

for profile in profiles:
    print(f"\n👤 {profile['name']}")
    print(f"   Wants: {profile['prefs']}")
    recs = recommend_by_preferences(df, profile['prefs'], 3)
    if recs:
        print(f"   ✅ Found {len(recs)} matches")
        for i, rec in enumerate(recs, 1):
            print(f"   [{i}] {rec['rating']}★ — {rec['text'][:80]}...")
    else:
        print(f"   ❌ No matches")

# ==================================================
# 6. BUSINESS INSIGHTS
# ==================================================

print("\n" + "="*60)
print("📈 BUSINESS INSIGHTS (BERT 36K)")
print("="*60)

best_3 = aspect_scores[:3]
worst_3 = aspect_scores[-3:]

print("\n✅ STRENGTHS:")
for a in best_3:
    print(f"   • {a['aspect']}: {a['avg_sentiment']:.2f} score, {a['pos_pct']:.0f}% positive")

print("\n❌ WEAKNESSES:")
for a in worst_3:
    print(f"   • {a['aspect']}: {a['avg_sentiment']:.2f} score, {a['neg_pct']:.0f}% negative")

print("\n" + "="*60)
print("✅ STEP 9 COMPLETE — BERT ANALYSIS DONE!")
print("="*60)
print(f"\nFiles created:")
print(f"  ✅ {VIZ_OUTPUT}")
print(f"\nNext step: Final merge with Claude data (10_final_merge_analysis.py)")
