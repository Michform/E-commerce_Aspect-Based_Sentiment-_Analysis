import pandas as pd
from pathlib import Path
from collections import Counter
import re

def analyze_temu_reviews(csv_file="temu_reviews.csv"):
    """
    Analyze scraped Temu reviews
    Perfect for understanding your dataset before LLM aspect extraction
    """
    
    if not Path(csv_file).exists():
        print(f"❌ File not found: {csv_file}")
        print("Run the scraper first!")
        return
    
    print("=" * 70)
    print("📊 TEMU REVIEWS DATA ANALYSIS")
    print("=" * 70)
    
    # Load data
    df = pd.read_csv(csv_file)
    print(f"\n📁 Loaded {len(df)} reviews from {csv_file}")
    
    # Basic stats
    print("\n" + "=" * 70)
    print("📈 BASIC STATISTICS")
    print("=" * 70)
    print(f"Total reviews: {len(df)}")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"Unique reviewers: {df['reviewer_name'].nunique()}")
    
    # Rating distribution
    print("\n" + "=" * 70)
    print("⭐ RATING DISTRIBUTION")
    print("=" * 70)
    rating_counts = df['rating'].value_counts().sort_index(ascending=False)
    for rating, count in rating_counts.items():
        percentage = (count / len(df)) * 100
        bar = "█" * int(percentage / 2)
        print(f"{rating}⭐: {count:>5} ({percentage:>5.1f}%) {bar}")
    
    print(f"\nAverage rating: {df['rating'].astype(float).mean():.2f}⭐")
    
    # Verified vs unverified
    print("\n" + "=" * 70)
    print("✓ VERIFIED PURCHASES")
    print("=" * 70)
    verified_count = df['verified'].sum()
    verified_pct = (verified_count / len(df)) * 100
    print(f"Verified: {verified_count} ({verified_pct:.1f}%)")
    print(f"Unverified: {len(df) - verified_count} ({100-verified_pct:.1f}%)")
    
    # Top reviewers
    print("\n" + "=" * 70)
    print("👤 TOP REVIEWERS")
    print("=" * 70)
    top_reviewers = df['reviewer_name'].value_counts().head(10)
    for idx, (name, count) in enumerate(top_reviewers.items(), 1):
        print(f"{idx}. {name}: {count} reviews")
    
    # Location distribution
    print("\n" + "=" * 70)
    print("🌍 TOP LOCATIONS")
    print("=" * 70)
    top_locations = df['reviewer_location'].value_counts().head(10)
    for idx, (location, count) in enumerate(top_locations.items(), 1):
        percentage = (count / len(df)) * 100
        print(f"{idx}. {location}: {count} ({percentage:.1f}%)")
    
    # Review length stats
    print("\n" + "=" * 70)
    print("📝 REVIEW TEXT LENGTH")
    print("=" * 70)
    df['text_length'] = df['text'].fillna('').str.len()
    df['word_count'] = df['text'].fillna('').str.split().str.len()
    
    print(f"Average characters: {df['text_length'].mean():.0f}")
    print(f"Average words: {df['word_count'].mean():.0f}")
    print(f"Shortest review: {df['text_length'].min():.0f} chars")
    print(f"Longest review: {df['text_length'].max():.0f} chars")
    
    # Common words in 1-star reviews (negative sentiment)
    print("\n" + "=" * 70)
    print("😡 COMMON WORDS IN 1-STAR REVIEWS (Negative Aspects)")
    print("=" * 70)
    
    negative_reviews = df[df['rating'] == '1']['text'].fillna('')
    negative_text = ' '.join(negative_reviews.values).lower()
    
    # Remove common stopwords
    stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                 'of', 'with', 'is', 'was', 'are', 'were', 'be', 'been', 'have', 'has',
                 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'my',
                 'i', 'you', 'they', 'them', 'this', 'that', 'from', 'as', 'it', 'not',
                 'so', 'if', 'than', 'then', 'there', 'their', 'what', 'when', 'where',
                 'who', 'which', 'why', 'how', 'all', 'each', 'every', 'both', 'few',
                 'more', 'most', 'some', 'such', 'no', 'nor', 'only', 'own', 'same',
                 'me', 'just', 'see', 'got', 'get', 'can'}
    
    words = re.findall(r'\b[a-z]+\b', negative_text)
    filtered_words = [w for w in words if w not in stopwords and len(w) > 3]
    word_freq = Counter(filtered_words).most_common(20)
    
    for idx, (word, count) in enumerate(word_freq, 1):
        print(f"{idx:2d}. {word:15s}: {count:>4d}")
    
    # Common words in 5-star reviews (positive sentiment)
    print("\n" + "=" * 70)
    print("😊 COMMON WORDS IN 5-STAR REVIEWS (Positive Aspects)")
    print("=" * 70)
    
    positive_reviews = df[df['rating'] == '5']['text'].fillna('')
    positive_text = ' '.join(positive_reviews.values).lower()
    
    words = re.findall(r'\b[a-z]+\b', positive_text)
    filtered_words = [w for w in words if w not in stopwords and len(w) > 3]
    word_freq = Counter(filtered_words).most_common(20)
    
    for idx, (word, count) in enumerate(word_freq, 1):
        print(f"{idx:2d}. {word:15s}: {count:>4d}")
    
    # Sample reviews by rating
    print("\n" + "=" * 70)
    print("📋 SAMPLE REVIEWS")
    print("=" * 70)
    
    for rating in ['1', '3', '5']:
        sample = df[df['rating'] == rating].head(1)
        if not sample.empty:
            row = sample.iloc[0]
            print(f"\n{rating}⭐ Sample:")
            print(f"Reviewer: {row['reviewer_name']} ({row['reviewer_location']})")
            print(f"Title: {row['title']}")
            print(f"Text: {row['text'][:200]}...")
    
    # Save summary
    print("\n" + "=" * 70)
    print("💾 SAVING SUMMARY")
    print("=" * 70)
    
    summary = {
        'total_reviews': len(df),
        'average_rating': df['rating'].astype(float).mean(),
        'verified_percentage': verified_pct,
        'avg_word_count': df['word_count'].mean(),
        'date_range': f"{df['date'].min()} to {df['date'].max()}"
    }
    
    summary_df = pd.DataFrame([summary])
    summary_df.to_csv('temu_reviews_summary.csv', index=False)
    print("✅ Summary saved to: temu_reviews_summary.csv")
    
    print("\n" + "=" * 70)
    print("🎯 NEXT STEPS FOR YOUR LLM PROJECT")
    print("=" * 70)
    print("1. You now have real Portuguese e-commerce data!")
    print("2. Focus on 1-star reviews for rich negative aspect extraction")
    print("3. Common negative aspects: delivery, quality, refund, customer service")
    print("4. Ready to build your Claude API aspect extraction pipeline!")
    print("=" * 70)


if __name__ == "__main__":
    analyze_temu_reviews()
