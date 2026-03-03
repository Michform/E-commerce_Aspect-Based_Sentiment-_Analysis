import os
import pandas as pd
import numpy as np
import json
from collections import Counter

print("="*70)
print("ENHANCED RECOMMENDATION SYSTEM (46K Reviews)")
print("Multi-Mode: Aspect-Based + Product-Based Search")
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

# ==================================================
# 2. FIX SOURCE ATTRIBUTION
# ==================================================

print(f"\n🔧 Fixing source attribution...")

# Ensure source column exists
if 'source' not in df.columns:
    df['source'] = 'unknown'

# Fix NaN and unknown sources
df['source'] = df['source'].fillna('unknown')

# Try to infer source from other columns if 'unknown'
def infer_source(row):
    """Infer source from available data"""
    if row['source'] != 'unknown':
        return row['source']
    
    # Check if from Olist (has orderId)
    if pd.notna(row.get('orderId')) or row.get('country') == 'BR':
        return 'olist'
    
    # Check if from Temu (has verified field or specific countries)
    if 'verified' in df.columns and pd.notna(row.get('verified')):
        return 'temu'
    
    # Check for aspect_* columns (indicates Claude or BERT processing)
    aspect_cols = [col for col in df.columns if col.startswith('aspect_')]
    if aspect_cols:
        # If has many aspect columns, likely from processing
        return 'bert_model'
    
    return 'unknown'

# Apply inference
unknown_before = (df['source'] == 'unknown').sum()
df['source'] = df.apply(infer_source, axis=1)
unknown_after = (df['source'] == 'unknown').sum()

print(f"✅ Source attribution improved:")
print(f"   Unknown before: {unknown_before:,}")
print(f"   Unknown after: {unknown_after:,}")
print(f"   Fixed: {unknown_before - unknown_after:,}")

# Standardize source names
df['source'] = df['source'].replace({
    'bert_prediction': 'bert_model',
    'olist_data': 'olist',
    'temu_data': 'temu'
})

# Parse aspects
df['aspects_dict'] = df['aspects'].apply(lambda x: json.loads(x) if pd.notna(x) else {})

# ==================================================
# 3. EXTRACT PRODUCT INFO
# ==================================================

print(f"\n🏷️  Extracting product information...")

# Add product identifiers if available
if 'title' in df.columns:
    df['product'] = df['title'].fillna('')
else:
    df['product'] = ''

# Extract brands/products from text (simple keyword extraction)
def extract_product_keywords(text):
    """Extract potential product names from review text"""
    if pd.isna(text) or len(str(text)) < 10:
        return []
    
    text = str(text).lower()
    # Common product keywords
    keywords = []
    
    # Extract capitalized words (potential brands/products)
    import re
    words = re.findall(r'\b[A-Z][a-z]+\b', str(text))
    keywords.extend(words[:3])  # Top 3
    
    return keywords

# Add product keywords
df['product_keywords'] = df['text'].apply(extract_product_keywords)

print(f"✅ Product info extracted")
print(f"   Reviews with titles: {df['product'].str.len().gt(0).sum():,}")

# ==================================================
# 4. ASPECT OVERVIEW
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
for aspect, count in sorted_aspects[:10]:  # Top 10 only
    pct = count / len(df) * 100
    print(f"{aspect:<20} {count:>10,}  {pct:>10.1f}%")

# ==================================================
# 5. ASPECT-BASED RECOMMENDATION (Original)
# ==================================================

def recommend_by_aspects(preferences, top_n=10, min_rating=None, max_rating=None, source_filter=None):
    """
    Find reviews matching aspect preferences.
    
    Parameters:
    -----------
    preferences : dict
        Aspect-sentiment pairs, e.g., {'quality': 'positive', 'delivery': 'positive'}
    top_n : int
        Number of recommendations to return
    min_rating : int, optional
        Minimum star rating (1-5)
    max_rating : int, optional
        Maximum star rating (1-5)
    source_filter : str, optional
        Filter by source ('claude_api', 'bert_model', 'olist', 'temu', or None for all)
    
    Returns:
    --------
    list of dict : Matching reviews with metadata
    """
    
    # Smart rating defaults based on sentiment
    # If searching for negative aspects, default to low ratings
    if min_rating is None and max_rating is None:
        has_negative = any(sent == 'negative' for sent in preferences.values())
        has_positive = any(sent == 'positive' for sent in preferences.values())
        
        if has_negative and not has_positive:
            # All negative aspects → expect low ratings
            max_rating = 3  # Cap at 3 stars
            print(f"   💡 Searching negative aspects → filtering for ratings ≤3★")
        elif has_positive and not has_negative:
            # All positive aspects → expect high ratings
            min_rating = 4  # At least 4 stars
            print(f"   💡 Searching positive aspects → filtering for ratings ≥4★")
    
    matches = []
    
    for idx, row in df.iterrows():
        aspects = row['aspects_dict']
        
        # Check source filter
        if source_filter and row.get('source') != source_filter:
            continue
        
        # Check rating filters
        rating = row.get('rating', 0)
        if min_rating and rating < min_rating:
            continue
        if max_rating and rating > max_rating:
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
                'product': row.get('product', ''),
                'sentiment': row.get('sentiment', 'unknown'),
                'match_score': match_score,
                'text': row.get('text', ''),  # Full text, not truncated
                'text_preview': row.get('text', '')[:300],  # Preview for display
                'all_aspects': aspects
            })
    
    # Sort by rating and match score
    # For negative searches, show lowest ratings first
    has_negative = any(sent == 'negative' for sent in preferences.values())
    matches = sorted(matches, key=lambda x: (x['match_score'], x['rating']), 
                    reverse=not has_negative)  # Reverse for positive, ascending for negative
    
    return matches[:top_n]

# ==================================================
# 6. PRODUCT-BASED SEARCH (NEW!)
# ==================================================

def search_by_product(product_name, top_n=10):
    """
    Search reviews by product name.
    
    Parameters:
    -----------
    product_name : str
        Product name or keyword to search
    top_n : int
        Number of reviews to return
    
    Returns:
    --------
    dict with:
        - reviews: list of matching reviews
        - stats: aggregate statistics
        - aspects: aspect breakdown
    """
    
    product_name = product_name.lower()
    matches = []
    
    for idx, row in df.iterrows():
        # Search in title, text, and product keywords
        title = str(row.get('product', '')).lower()
        text = str(row.get('text', '')).lower()
        keywords = row.get('product_keywords', [])
        
        if (product_name in title or 
            product_name in text or 
            any(product_name in str(k).lower() for k in keywords)):
            
            matches.append({
                'reviewId': row.get('reviewId', idx),
                'rating': row.get('rating', 0),
                'source': row.get('source', 'unknown'),
                'sentiment': row.get('sentiment', 'unknown'),
                'text': row.get('text', '')[:300],
                'aspects': row['aspects_dict'],
                'date': row.get('date', '')
            })
    
    if not matches:
        return {'reviews': [], 'stats': {}, 'aspects': {}}
    
    # Calculate statistics
    ratings = [m['rating'] for m in matches if m['rating'] > 0]
    
    stats = {
        'total_reviews': len(matches),
        'avg_rating': np.mean(ratings) if ratings else 0,
        'rating_distribution': Counter([m['rating'] for m in matches]),
        'sentiment_distribution': Counter([m['sentiment'] for m in matches]),
        'sources': Counter([m['source'] for m in matches])
    }
    
    # Aspect breakdown
    aspect_sentiment = {}
    for m in matches:
        for aspect, sentiment in m['aspects'].items():
            if aspect != 'no_aspects':
                if aspect not in aspect_sentiment:
                    aspect_sentiment[aspect] = {'positive': 0, 'negative': 0, 'neutral': 0}
                if sentiment in aspect_sentiment[aspect]:
                    aspect_sentiment[aspect][sentiment] += 1
    
    # Sort matches by rating
    matches_sorted = sorted(matches, key=lambda x: x['rating'], reverse=True)
    
    return {
        'reviews': matches_sorted[:top_n],
        'stats': stats,
        'aspects': aspect_sentiment
    }

# ==================================================
# 7. DEMO: ASPECT-BASED SEARCH
# ==================================================

print("\n" + "="*70)
print("🎯 MODE 1: ASPECT-BASED RECOMMENDATIONS")
print("="*70)

print("\nExample: Quality-Focused Buyer")
print("Preferences: quality=positive, packaging=positive")

aspect_recs = recommend_by_aspects(
    preferences={'quality': 'positive', 'packaging': 'positive'},
    top_n=3
)

if aspect_recs:
    print(f"✅ Found {len(aspect_recs)} matches\n")
    for i, rec in enumerate(aspect_recs, 1):
        print(f"[{i}] {rec['rating']}★ | Source: {rec['source']}")
        text = rec.get('text_preview', rec.get('text', ''))[:150]
        print(f"    {text}...")
        print(f"    Aspects: {rec['all_aspects']}\n")
else:
    print("❌ No matches found")

# ==================================================
# 8. DEMO: PRODUCT-BASED SEARCH (NEW!)
# ==================================================

print("\n" + "="*70)
print("🏷️  MODE 2: PRODUCT-BASED SEARCH (NEW!)")
print("="*70)

# Try searching for common product keywords
test_keywords = ['dress', 'phone', 'shoes', 'watch', 'bag']
found_product = None

for keyword in test_keywords:
    results = search_by_product(keyword, top_n=5)
    if results['stats'].get('total_reviews', 0) > 0:
        found_product = keyword
        break

if found_product:
    print(f"\nSearching for: '{found_product}'")
    results = search_by_product(found_product, top_n=5)
    
    stats = results['stats']
    aspects = results['aspects']
    reviews = results['reviews']
    
    print(f"\n📊 PRODUCT STATISTICS:")
    print(f"   Total reviews: {stats['total_reviews']}")
    print(f"   Average rating: {stats['avg_rating']:.2f}★")
    print(f"   Sentiment: {dict(stats['sentiment_distribution'])}")
    
    if aspects:
        print(f"\n🎯 ASPECT BREAKDOWN:")
        sorted_asp = sorted(aspects.items(), key=lambda x: sum(x[1].values()), reverse=True)
        for aspect, counts in sorted_asp[:5]:
            total = sum(counts.values())
            pos_pct = counts['positive'] / total * 100
            neg_pct = counts['negative'] / total * 100
            print(f"   {aspect:20s} Pos:{pos_pct:>4.0f}%  Neg:{neg_pct:>4.0f}%")
    
    print(f"\n📝 TOP 3 REVIEWS:")
    for i, review in enumerate(reviews[:3], 1):
        print(f"\n[{i}] {review['rating']}★ — {review['text'][:100]}...")
else:
    print("\n⚠️  No common products found in sample data")
    print("   Try searching with your actual product names!")

# ==================================================
# 9. INTERACTIVE MODE (ENHANCED)
# ==================================================

print("\n" + "="*70)
print("🎮 INTERACTIVE SEARCH MODE")
print("="*70)
print("\nChoose search mode:")
print("  1. Aspect-based (e.g., quality:positive, delivery:positive)")
print("  2. Product-based (e.g., search for 'laptop' or 'shoes')")
print("\nYour choice (1/2) or 'skip': ", end='')

try:
    choice = input().strip()
    
    if choice == '1':
        print("\nEnter aspects and sentiments (comma-separated)")
        print("Format: aspect1:sentiment1, aspect2:sentiment2")
        print("Example: quality:positive, delivery:positive")
        print("\nAvailable aspects:")
        print("  ", ", ".join(sorted(list(aspect_counts.keys())[:10])))
        print("\nYour input: ", end='')
        
        user_input = input().strip()
        
        custom_prefs = {}
        for pair in user_input.split(','):
            if ':' in pair:
                aspect, sentiment = pair.split(':')
                custom_prefs[aspect.strip()] = sentiment.strip()
        
        if custom_prefs:
            print(f"\nSearching for: {custom_prefs}")
            custom_recs = recommend_by_aspects(custom_prefs, top_n=5)
            
            if custom_recs:
                print(f"\n✅ Found {len(custom_recs)} matches:\n")
                for i, rec in enumerate(custom_recs, 1):
                    rating = rec['rating']
                    source = rec['source']
                    text = rec.get('text_preview', rec.get('text', ''))[:200]
                    aspects = rec['all_aspects']
                    print(f"[{i}] {rating}★ | {source}")
                    print(f"    {text}...")
                    print(f"    Aspects: {aspects}\n")
            else:
                print("\n❌ No matches found. Try different aspects or sentiments.")
    
    elif choice == '2':
        print("\nEnter product name to search:")
        print("Examples: 'laptop', 'shoes', 'dress', 'phone case'")
        print("\nYour input: ", end='')
        
        product_query = input().strip()
        
        if product_query:
            print(f"\nSearching for: '{product_query}'")
            results = search_by_product(product_query, top_n=10)
            
            if results['stats'].get('total_reviews', 0) > 0:
                stats = results['stats']
                print(f"\n✅ Found {stats['total_reviews']} reviews")
                print(f"   Avg rating: {stats['avg_rating']:.2f}★")
                
                print(f"\n📝 Sample reviews:")
                for i, review in enumerate(results['reviews'][:5], 1):
                    print(f"[{i}] {review['rating']}★ — {review['text'][:80]}...")
            else:
                print(f"\n❌ No reviews found for '{product_query}'")
                print("   Try a different product name or keyword")

except (KeyboardInterrupt, EOFError):
    print("\n\nSkipping interactive mode.")

# ==================================================
# 10. SUMMARY
# ==================================================

print("\n" + "="*70)
print("✅ ENHANCED RECOMMENDATION SYSTEM READY!")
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

🎯 Search Modes Available:
   1. Aspect-Based: Find reviews by desired aspects
   2. Product-Based: Find reviews by product name (NEW!)

💡 Usage Examples:

# Aspect-based search:
results = recommend_by_aspects(
    preferences={{'quality': 'positive', 'delivery': 'positive'}},
    top_n=10,
    min_rating=4
)

# Product-based search:
results = search_by_product('laptop', top_n=10)
# Returns: reviews, stats, aspect breakdown

🚀 Perfect for:
   - E-commerce platforms
   - Product recommendation engines
   - Customer feedback analysis
   - Quality monitoring dashboards
""")
print("="*70)
