import os
import pandas as pd
import anthropic
import json
import time
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ==================================================
# CONFIGURATION - RELATIVE PATHS & ENV
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_PROCESSED = os.path.join(PROJECT_ROOT, "data", "processed")
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")

# Create directories
os.makedirs(DATA_OUTPUTS, exist_ok=True)

# Get API key from environment
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
if not ANTHROPIC_API_KEY:
    print("❌ ERROR: ANTHROPIC_API_KEY not found!")
    print("   Please set it in .env file or environment variables")
    exit(1)

INPUT_FILE = os.path.join(DATA_PROCESSED, "unified_reviews_polarized.csv")
OUTPUT_FILE = os.path.join(DATA_OUTPUTS, "temu_aspects.csv")
PROGRESS_FILE = os.path.join(DATA_OUTPUTS, "temu_aspects_progress.json")

MAX_REVIEWS = 10000
DELAY_SECONDS = 0.5

# ==================================================
# PROMPTS
# ==================================================

SYSTEM_PROMPT = """You are an expert e-commerce analyst specializing in 
aspect-based sentiment analysis. Extract specific aspects mentioned in reviews 
along with their sentiment.

ASPECTS TO LOOK FOR:
- delivery, quality, price, customer_service, packaging, accuracy, returns, app_website

RULES:
1. Only extract aspects EXPLICITLY mentioned
2. Sentiment must be: positive, negative, or neutral
3. Return ONLY valid JSON, nothing else
4. If no aspects found, return {"no_aspects": "neutral"}
5. Keep aspect names in English"""

def get_aspect_prompt(review_text, rating):
    return f"""Analyze this review (rating: {rating}/5 stars).
Extract aspects and sentiment.

REVIEW:
{review_text}

Return ONLY a JSON object like:
{{"delivery": "negative", "quality": "positive"}}"""

# ==================================================
# HELPER FUNCTIONS
# ==================================================

def extract_aspects(client, text, rating, review_id):
    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": get_aspect_prompt(text, rating)}]
        )
        
        raw = response.content[0].text.strip()
        
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        
        aspects = json.loads(raw)
        return aspects, None
        
    except json.JSONDecodeError as e:
        return None, f"JSON parse error: {str(e)}"
    except Exception as e:
        return None, f"API error: {str(e)}"

def save_progress(results, last_idx):
    progress = {
        "last_processed_idx": last_idx,
        "total_processed": len(results),
        "saved_at": datetime.now().isoformat()
    }
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f)

def load_progress():
    if Path(PROGRESS_FILE).exists():
        with open(PROGRESS_FILE, 'r') as f:
            return json.load(f)
    return None

# ==================================================
# MAIN EXTRACTION
# ==================================================

def run_aspect_extraction():
    print("="*60)
    print("STEP 4 — CLAUDE API ASPECT EXTRACTION")
    print("="*60)
    
    # Load data
    print(f"\n📂 Loading: {INPUT_FILE}")
    if not os.path.exists(INPUT_FILE):
        print(f"❌ File not found!")
        print(f"   Run scripts 01-03 first to create this file")
        exit(1)
    
    df = pd.read_csv(INPUT_FILE)
    print(f"✅ Loaded {len(df):,} reviews")
    
    df = df.head(MAX_REVIEWS).copy()
    print(f"🎯 Processing first {len(df):,} reviews")
    
    # Check progress
    progress = load_progress()
    start_idx = 0
    results = []
    
    if progress:
        print(f"\n⚡ Found previous progress!")
        print(f"   Last processed: row {progress['last_processed_idx']}")
        print(f"   Auto-resuming...")
        start_idx = progress['last_processed_idx'] + 1
        if Path(OUTPUT_FILE).exists():
            existing = pd.read_csv(OUTPUT_FILE)
            results = existing.to_dict('records')
            print(f"✅ Resumed from row {start_idx}")
    
    # Initialize Claude
    print(f"\n🤖 Connecting to Claude API...")
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    print("✅ Connected!")
    
    print(f"\n🚀 Starting extraction...")
    print(f"   Reviews to process: {len(df) - start_idx}")
    print("-"*60)
    
    errors = 0
    start_time = time.time()
    
    for idx in range(start_idx, len(df)):
        row = df.iloc[idx]
        
        review_id = row.get('reviewId', f'row_{idx}')
        text = str(row.get('text', ''))[:1000]
        rating = row.get('rating', 0)
        language = row.get('language', 'unknown')
        source = row.get('source', 'unknown')
        sentiment = row.get('sentiment', 'unknown')
        
        aspects, error = extract_aspects(client, text, rating, review_id)
        
        if aspects:
            result = {
                'reviewId': review_id,
                'source': source,
                'language': language,
                'rating': rating,
                'sentiment': sentiment,
                'text': text[:200],
                'aspects': json.dumps(aspects, ensure_ascii=False),
            }
            
            for aspect, sent in aspects.items():
                result[f'aspect_{aspect}'] = sent
            
            results.append(result)
            
            if (idx + 1) % 10 == 0:
                elapsed = time.time() - start_time
                rate = (idx - start_idx + 1) / elapsed
                remaining = (len(df) - idx - 1) / rate if rate > 0 else 0
                print(f"  [{idx+1:>4}/{len(df)}] ⏱️ {elapsed:.0f}s | "
                      f"~{remaining:.0f}s left | ✅ {len(results)} | ❌ {errors}")
        else:
            errors += 1
            print(f"  [{idx+1:>4}] ❌ Error: {str(error)[:60]}")
        
        if (idx + 1) % 25 == 0:
            save_progress(results, idx)
            pd.DataFrame(results).to_csv(OUTPUT_FILE, index=False, encoding='utf-8')
            print(f"  💾 Progress saved")
        
        time.sleep(DELAY_SECONDS)
    
    # Final save
    df_results = pd.DataFrame(results)
    df_results.to_csv(OUTPUT_FILE, index=False, encoding='utf-8')
    
    if Path(PROGRESS_FILE).exists():
        Path(PROGRESS_FILE).unlink()
    
    # Summary
    elapsed_total = time.time() - start_time
    print("\n" + "="*60)
    print("✅ ASPECT EXTRACTION COMPLETE!")
    print("="*60)
    print(f"Reviews processed: {len(df) - start_idx}")
    print(f"Successful: {len(results)}")
    print(f"Errors: {errors}")
    print(f"Time: {elapsed_total/60:.1f} min")
    print(f"Output: {OUTPUT_FILE}")
    
    if len(results) > 0:
        # Aspect frequency
        print("\n📊 ASPECT FREQUENCY:")
        aspect_counts = {}
        for r in results:
            aspects = json.loads(r['aspects'])
            for aspect in aspects.keys():
                aspect_counts[aspect] = aspect_counts.get(aspect, 0) + 1
        
        for aspect, count in sorted(aspect_counts.items(), key=lambda x: -x[1]):
            pct = count / len(results) * 100
            bar = '█' * int(pct / 5)
            print(f"  {aspect:20s}  {count:>4}  ({pct:>5.1f}%)  {bar}")
        
        # Sentiment per aspect
        print("\n📊 SENTIMENT PER ASPECT:")
        aspect_sentiment = {}
        for r in results:
            aspects = json.loads(r['aspects'])
            for aspect, sent in aspects.items():
                if isinstance(sent, dict):
                    continue
                if aspect not in aspect_sentiment:
                    aspect_sentiment[aspect] = {'positive': 0, 'negative': 0, 'neutral': 0}
                if sent in aspect_sentiment[aspect]:
                    aspect_sentiment[aspect][sent] += 1
        
        print(f"  {'Aspect':<25} {'Positive':>10} {'Negative':>10} {'Neutral':>10}")
        print(f"  {'-'*60}")
        for aspect, counts in sorted(aspect_sentiment.items(), 
                                     key=lambda x: -sum(x[1].values()))[:10]:
            total = sum(counts.values())
            if total < 5:
                continue
            print(f"  {aspect:<25} "
                  f"{counts['positive']:>4} ({counts['positive']/total*100:.0f}%)  "
                  f"{counts['negative']:>4} ({counts['negative']/total*100:.0f}%)  "
                  f"{counts['neutral']:>4} ({counts['neutral']/total*100:.0f}%)")
    
    print("\n🚀 Ready for next step: BERT training!")
    print("="*60)

if __name__ == "__main__":
    run_aspect_extraction()
