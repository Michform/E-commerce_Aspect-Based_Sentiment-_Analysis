import os
import pandas as pd
import numpy as np
import json

print("="*70)
print("UNIFIED RECOMMENDATION SYSTEM (46K Reviews)")
print("="*70)

# ==================================================
# CONFIGURATION - RELATIVE PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "outputs", "reports")

# Try to load combined dataset first, fall back to BERT if not available
INPUT_FILE = os.path.join(DATA_OUTPUTS, "final_combined_46k.csv")
FALLBACK_FILE = os.path.join(DATA_OUTPUTS, "bert_36k_claude_format.csv")

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==================================================
# 1. LOAD COMBINED DATASET
# ==================================================

print(f"\n📂 Loading combined dataset...")

# Try to load final combined file first
if os.path.exists(INPUT_FILE):
    df = pd.read_csv(INPUT_FILE)
    print(f"✅ Loaded {len(df):,} reviews from final_combined_46k.csv")
elif os.path.exists(FALLBACK_FILE):
    print(f"⚠️  final_combined_46k.csv not found, using BERT data only")
    df = pd.read_csv(FALLBACK_FILE)
    print(f"✅ Loaded {len(df):,} reviews from bert_36k_claude_format.csv")
else:
    print(f"❌ ERROR: No data files found!")
    print(f"   Expected: {INPUT_FILE}")
    print(f"   Or: {FALLBACK_FILE}")
    print(f"\n   Please run these scripts first:")
    print(f"   1. 10_final_merge_analysis.py (for full 46K dataset)")
    print(f"   2. Or: 08_convert_bert_format.py (for BERT 36K only)")
    exit(1)

# Ensure source column exists and is clean
if 'source' not in df.columns:
    df['source'] = 'unknown'
else:
    # Fill any NaN values
    df['source'] = df['source'].fillna('unknown')
    # Standardize source names
    df['source'] = df['source'].replace({
        'bert_prediction': 'bert_model',
        'olist': 'olist_data',
        'temu': 'temu_data'
    })

# Parse aspects
df['aspects_dict'] = df['aspects'].apply(lambda x: json.loads(x) if pd.notna(x) else {})

# ==================================================
# 2. ASPECT OVERVIEW
# ==================================================

print("\n" + "="*70)
print("📊 ASPECT COVERAGE")
print("="*70)

# Count aspect mentions
aspect_counts = {}
for aspects in df['aspects_dict']:
    for aspect in aspects.keys():
        if aspect != 'no_aspects':
            aspect_counts[aspect] = aspect_counts.get(aspect, 0) + 1

sorted_aspects = sorted(aspect_counts.items(), key=lambda x: -x[1])

print(f"\n{'Aspect':<20} {'Reviews':>10} {'Coverage %':>12}")
print("-"*45)
for aspect, count in sorted_aspects:
    pct = count / len(df) * 100
    print(f"{aspect:<20} {count:>10,}  {pct:>10.1f}%")

# ==================================================
# 3. RECOMMENDATION ENGINE
# ==================================================

def recommend_by_preferences(preferences, top_n=10, min_rating=None, source_filter=None):
    """
    Find reviews matching user preferences.
    
    Parameters:
    -----------
    preferences : dict
        Aspect-sentiment pairs, e.g., {'quality': 'positive', 'delivery': 'positive'}
    top_n : int
        Number of recommendations to return
    min_rating : int, optional
        Minimum star rating (1-5)
    source_filter : str, optional
        Filter by source ('claude_api', 'bert_model', or None for both)
    
    Returns:
    --------
    list of dict : Matching reviews with metadata
    """
    
    matches = []
    
    for idx, row in df.iterrows():
        aspects = row['aspects_dict']
        
        # Check source filter
        if source_filter and row.get('source') != source_filter:
            continue
        
        # Check rating filter
        if min_rating and row.get('rating', 0) < min_rating:
            continue
        
        # Check if ALL preferences are met
        match = True
        match_score = 0
        
        for pref_aspect, pref_sentiment in preferences.items():
            if pref_aspect in aspects:
                if aspects[pref_aspect] == pref_sentiment:
                    match_score += 1
                else:
                    match = False
                    break
            else:
                match = False
                break
        
        if match:
            matches.append({
                'reviewId': row.get('reviewId', idx),
                'rating': row.get('rating', 0),
                'source': row.get('source', 'unknown'),
                'sentiment': row.get('sentiment', 'unknown'),
                'match_score': match_score,
                'text': row.get('text', '')[:200],
                'all_aspects': aspects
            })
    
    # Sort by rating and match score
    matches = sorted(matches, key=lambda x: (x['match_score'], x['rating']), reverse=True)
    
    return matches[:top_n]

# ==================================================
# 4. DEMO USER PROFILES
# ==================================================

print("\n" + "="*70)
print("🎯 RECOMMENDATION ENGINE DEMO")
print("="*70)

user_profiles = [
    {
        'name': 'Quality-Focused Buyer',
        'preferences': {'quality': 'positive', 'packaging': 'positive'},
        'min_rating': 4
    },
    {
        'name': 'Fast Delivery Seeker',
        'preferences': {'delivery': 'positive'},
        'min_rating': 4
    },
    {
        'name': 'Value Shopper',
        'preferences': {'price': 'positive', 'quality': 'positive'},
        'min_rating': 3
    },
    {
        'name': 'Service-Sensitive Customer',
        'preferences': {'customer_service': 'positive'},
        'min_rating': 4
    },
    {
        'name': 'Accuracy Matters',
        'preferences': {'accuracy': 'positive', 'quality': 'positive'},
        'min_rating': 4
    }
]

all_results = {}

for profile in user_profiles:
    print(f"\n{'='*70}")
    print(f"👤 {profile['name'].upper()}")
    print(f"{'='*70}")
    
    prefs = profile['preferences']
    min_rating = profile.get('min_rating')
    
    print(f"Preferences: {', '.join([f'{k}={v}' for k, v in prefs.items()])}")
    if min_rating:
        print(f"Minimum rating: {min_rating}★")
    
    recommendations = recommend_by_preferences(
        preferences=prefs,
        top_n=5,
        min_rating=min_rating
    )
    
    all_results[profile['name']] = recommendations
    
    if recommendations:
        print(f"\n✅ Found {len(recommendations)} matching reviews")
        print(f"\nTop 3 Recommendations:")
        print("-"*70)
        
        for i, rec in enumerate(recommendations[:3], 1):
            print(f"\n[{i}] Rating: {rec['rating']}★ | Source: {rec['source']}")
            print(f"    Aspects: {json.dumps(rec['all_aspects'], ensure_ascii=False)}")
            print(f"    Preview: {rec['text'][:120]}...")
    else:
        print(f"\n❌ No exact matches found")
        print(f"   Try relaxing filters or checking different aspects")

# ==================================================
# 5. ANTI-RECOMMENDATION (WHAT TO AVOID)
# ==================================================

print("\n" + "="*70)
print("⚠️  WHAT TO AVOID — WORST PATTERNS")
print("="*70)

problematic_reviews = []

for idx, row in df.iterrows():
    aspects = row['aspects_dict']
    negative_count = sum(1 for sent in aspects.values() if sent == 'negative')
    
    if negative_count >= 3:  # 3+ negative aspects
        problematic_reviews.append({
            'reviewId': row.get('reviewId', idx),
            'rating': row.get('rating', 0),
            'negative_count': negative_count,
            'aspects': aspects,
            'text': row.get('text', '')[:200]
        })

problematic_reviews = sorted(problematic_reviews, 
                             key=lambda x: x['negative_count'], 
                             reverse=True)

print(f"\nFound {len(problematic_reviews):,} reviews with 3+ negative aspects")
print(f"\nTop 5 Most Problematic Patterns:")
print("-"*70)

for i, prob in enumerate(problematic_reviews[:5], 1):
    neg_aspects = [k for k, v in prob['aspects'].items() if v == 'negative']
    print(f"\n[{i}] {prob['rating']}★ — {prob['negative_count']} negative aspects")
    print(f"    Issues: {', '.join(neg_aspects)}")
    print(f"    Text: {prob['text'][:100]}...")

# ==================================================
# 6. CAPACITY ANALYSIS
# ==================================================

print("\n" + "="*70)
print("📊 RECOMMENDATION SYSTEM CAPACITY")
print("="*70)

capacity_profiles = [
    ('Quality-First (quality+)', {'quality': 'positive'}),
    ('Fast Delivery (delivery+)', {'delivery': 'positive'}),
    ('Value (price+ & quality+)', {'price': 'positive', 'quality': 'positive'}),
    ('Service (customer_service+)', {'customer_service': 'positive'}),
    ('Accuracy (accuracy+)', {'accuracy': 'positive'}),
]

print(f"\n{'User Segment':<35} {'Available Reviews':>20} {'% of Total':>12}")
print("-"*70)

for name, prefs in capacity_profiles:
    matches = recommend_by_preferences(prefs, top_n=999999)  # Get all matches
    count = len(matches)
    pct = count / len(df) * 100
    print(f"{name:<35} {count:>20,}  {pct:>10.1f}%")

# ==================================================
# 7. SAVE RECOMMENDATIONS REPORT
# ==================================================

print("\n" + "="*70)
print("💾 SAVING RECOMMENDATIONS REPORT")
print("="*70)

report_file = os.path.join(OUTPUT_DIR, "recommendation_report.md")

with open(report_file, 'w', encoding='utf-8') as f:
    f.write("# Recommendation System Report\n\n")
    f.write(f"**Dataset:** {len(df):,} reviews\n\n")
    
    f.write("## User Profile Recommendations\n\n")
    
    for profile in user_profiles:
        name = profile['name']
        recs = all_results.get(name, [])
        
        f.write(f"### {name}\n\n")
        f.write(f"**Preferences:** {profile['preferences']}\n\n")
        
        if recs:
            f.write(f"**Found:** {len(recs)} matching reviews\n\n")
            f.write("**Top 3:**\n\n")
            for i, rec in enumerate(recs[:3], 1):
                f.write(f"{i}. {rec['rating']}★ — {rec['text'][:80]}...\n")
        else:
            f.write("*No matches found*\n")
        
        f.write("\n---\n\n")

print(f"✅ Report saved: {report_file}")

# ==================================================
# 8. INTERACTIVE MODE (OPTIONAL)
# ==================================================

print("\n" + "="*70)
print("🎮 INTERACTIVE RECOMMENDATION MODE")
print("="*70)
print("\nWant to try custom recommendations? (y/n): ", end='')

try:
    choice = input().strip().lower()
    
    if choice == 'y':
        print("\nEnter aspects and sentiments (comma-separated)")
        print("Format: aspect1:sentiment1, aspect2:sentiment2")
        print("Example: quality:positive, delivery:positive")
        print("\nAvailable aspects:")
        print("  ", ", ".join(sorted(aspect_counts.keys())))
        print("\nYour input: ", end='')
        
        user_input = input().strip()
        
        # Parse input
        custom_prefs = {}
        for pair in user_input.split(','):
            if ':' in pair:
                aspect, sentiment = pair.split(':')
                custom_prefs[aspect.strip()] = sentiment.strip()
        
        if custom_prefs:
            print(f"\nSearching for: {custom_prefs}")
            custom_recs = recommend_by_preferences(custom_prefs, top_n=5)
            
            if custom_recs:
                print(f"\n✅ Found {len(custom_recs)} matches:\n")
                for i, rec in enumerate(custom_recs, 1):
                    rating = rec['rating']
                    text = rec['text'][:100]
                    print(f"[{i}] {rating}★ — {text}...")
            else:
                print("\n❌ No matches found. Try different aspects or sentiments.")
        else:
            print("\n❌ Invalid input format. Use: aspect:sentiment, aspect:sentiment")
        
except (KeyboardInterrupt, EOFError):
    print("\n\nSkipping interactive mode.")

# ==================================================
# 9. SUMMARY
# ==================================================

print("\n" + "="*70)
print("✅ RECOMMENDATION SYSTEM READY!")
print("="*70)

# Determine which dataset is loaded
dataset_name = "final_combined_46k.csv" if os.path.exists(INPUT_FILE) else "bert_36k_claude_format.csv"
source_breakdown = df['source'].value_counts().to_dict()

print(f"""
📊 System Capacity:
   Dataset: {dataset_name}
   Total reviews: {len(df):,}
   Sources: {dict(source_breakdown)}
   Unique aspects: {len(aspect_counts)}
   Coverage: {sum(aspect_counts.values()) / len(df):.1f} aspects/review avg

📝 Files created:
   ✅ {report_file}

🎯 Next Steps:
   1. Integrate into web app
   2. Add collaborative filtering
   3. Build real-time API
   4. Deploy as microservice

💡 Usage in Your Code:
   from scripts.recommendation_system import recommend_by_preferences
   
   results = recommend_by_preferences(
       preferences={{'quality': 'positive', 'delivery': 'positive'}},
       top_n=10,
       min_rating=4
   )
""")
print("="*70)
