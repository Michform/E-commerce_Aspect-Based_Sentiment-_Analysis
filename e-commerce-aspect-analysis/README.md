# E-commerce Aspect-Based Sentiment Analysis
### Portuguese Reviews | Claude API + BERT | 46K Reviews

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **Production-grade NLP pipeline combining LLM bootstrapping with ML scaling to analyze e-commerce sentiment across 8 product aspects**

---

## 📊 Project Overview

Built a complete aspect-based sentiment analysis system for Portuguese e-commerce reviews that:
- 🎯 **Extracted 8 aspects** (delivery, quality, price, customer_service, packaging, accuracy, returns, app_website)
- 🤖 **Used Claude API** to label 10K reviews with high-quality aspect sentiments
- 🧠 **Trained BERT classifier** on Claude labels to scale to 46K reviews
- 💰 **Achieved 79% cost savings** ($6 vs $28) by using hybrid LLM+ML approach
- 📈 **Uncovered key insights**: Returns (86% negative) and app experience (88% negative) are critical pain points

**Key Innovation:** Bootstrap expensive LLM → train cheaper ML model → scale at fraction of cost

---

## 🎯 Business Impact

### **Main Finding:**
Temu's 1.8★ rating isn't due to product quality (59% positive mentions), but rather **broken post-purchase experience**:

| Aspect | Negative % | Business Action |
|--------|------------|-----------------|
| 🔴 **Returns** | 86% | Fix return process immediately |
| 🔴 **App/Website** | 88% | Overhaul digital UX |
| 🔴 **Customer Service** | 69% | Invest in support training |
| 🟢 **Quality** | 23% | Maintain current standards |
| 🟢 **Packaging** | 26% | Current approach working |

**ROI:** Fixing top 3 issues could improve rating from 1.8★ → 3.5★+

---

## 📁 Project Structure

```
e-commerce-aspect-analysis/
├── README.md                 # You are here
├── SETUP.md                  # Installation & setup guide
├── requirements.txt          # Python dependencies
├── .env.example             # API key template
├── .gitignore               # Git exclusions
│
├── data/                    # ⚠️ Not included (see Data section)
│   ├── raw/                 # Original scraped/downloaded data
│   ├── processed/           # Cleaned & merged datasets
│   └── outputs/             # Final analysis results
│
├── models/                  # ⚠️ Not included (425 MB)
│   └── bert_aspect_model/   # Trained BERT classifier
│       ├── config.json
│       ├── tokenizer.json
│       └── model.safetensors (download separately)
│
├── scripts/                 # Main pipeline scripts
│   ├── 00_web_scraper.py                # Scrape Temu reviews
│   ├── 01_data_prep_temu.py             # Clean Temu data
│   ├── 02_data_prep_olist.py            # Clean Olist data
│   ├── 03_merge_datasets.py             # Merge datasets
│   ├── 04_aspect_extraction_claude.py   # Claude API extraction
│   ├── 05_prepare_bert_training.py      # Prepare training data
│   ├── 06_train_bert_model.py           # Train BERT
│   ├── 07_bert_predictions.py           # BERT inference
│   ├── 08_convert_bert_format.py        # Format conversion
│   ├── 09_analyze_bert_results.py       # BERT analysis
│   ├── 10_final_merge_analysis.py       # Combine results
│   └── 11_recommendation_system.py      # Product recommender
│
└── outputs/
    └── visualizations/      # Analysis charts
        ├── final_combined_analysis.png
        └── ...
```

---

## 🚀 Quick Start

### **Prerequisites**
- Python 3.9+
- Anthropic API key ([get one here](https://console.anthropic.com/))
- 8GB+ RAM (for BERT training)

### **Installation**

```bash
# Clone the repository
git clone https://github.com/yourusername/e-commerce-aspect-analysis.git
cd e-commerce-aspect-analysis

# Install dependencies
pip install -r requirements.txt

# Set up API key
cp .env.example .env
# Edit .env and add your Anthropic API key
```

### **Get the Data**

⚠️ **Data files are NOT included in this repo** (too large for GitHub)

**Option 1: Use sample data** (recommended for testing)
```bash
# Download sample dataset (100 reviews)
# Coming soon
```

**Option 2: Full dataset** (for reproduction)
- Temu reviews: Scrape using `00_web_scraper.py`
- Olist dataset: [Download from Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

Place files in:
```
data/raw/trustpilot-reviews.csv
data/raw/olist_order_reviews_dataset.csv
```

### **Run the Pipeline**

```bash
# Step 1: Prepare data
python scripts/01_data_prep_temu.py
python scripts/02_data_prep_olist.py
python scripts/03_merge_datasets.py

# Step 2: Claude API extraction (~$6 for 10K reviews)
python scripts/04_aspect_extraction_claude.py

# Step 3: Train BERT model (1-2 hours on CPU)
python scripts/05_prepare_bert_training.py
python scripts/06_train_bert_model.py

# Step 4: Scale with BERT (process remaining 36K reviews)
python scripts/07_bert_predictions.py
python scripts/08_convert_bert_format.py

# Step 5: Final analysis
python scripts/10_final_merge_analysis.py
python scripts/11_recommendation_system.py
```

**Output:** 46K labeled reviews + visualizations + recommendation system

---

## 💡 Key Features

### **1. Hybrid LLM + ML Pipeline**
- Use Claude API for high-quality labels (9,999 reviews)
- Train BERT classifier on these labels
- Scale to 46K reviews at 79% cost savings

### **2. Multi-label Aspect Classification**
8 product aspects extracted:
- `delivery` - shipping speed, packaging condition
- `quality` - product durability, materials
- `price` - value for money
- `customer_service` - support responsiveness
- `packaging` - presentation, protection
- `accuracy` - matches description
- `returns` - refund process
- `app_website` - digital UX

### **3. Portuguese Language Focus**
- BERT model: `neuralmind/bert-base-portuguese-cased`
- Handles Brazilian Portuguese e-commerce vocabulary
- Works with mixed multilingual dataset

### **4. Recommendation System**
Match users to products based on aspect preferences:
```python
# Example: Find products with positive quality + fast delivery
preferences = {
    'quality': 'positive',
    'delivery': 'positive'
}
recommendations = recommend(preferences, top_n=5)
```

---

## 📊 Results

### **Dataset Statistics**
- **Total reviews:** 46,850
- **Sources:** Temu (3,193) + Olist Brazil (40,977)
- **Date range:** 2016-2026
- **Languages:** Portuguese (primary), English, Spanish

### **Model Performance**
| Model | Reviews | Cost | Quality |
|-------|---------|------|---------|
| Claude Haiku | 9,999 | $6.00 | High (ground truth) |
| BERT | 36,851 | $0.00 | Good (matches Claude patterns) |
| **Total** | **46,850** | **$6.00** | **79% savings vs all-Claude** |

### **Validation Results**
BERT successfully learned Claude's patterns:
- Returns: Both models agree ~80-86% negative
- App/Website: Both models agree ~80-88% negative
- Quality: Both models agree ~20-40% negative (mostly positive)

---

## 📈 Sample Insights

### **Aspect Sentiment Scores** (Combined 46K)
```
🟢 Quality:     +0.54  (77% positive, 23% negative)
🟢 Packaging:   +0.49  (74% positive, 26% negative)
🟡 Delivery:    +0.30  (65% positive, 35% negative)
🟡 Price:       -0.10  (45% positive, 55% negative)
🟡 Accuracy:    -0.14  (43% positive, 57% negative)
🔴 Customer_Service: -0.38  (31% positive, 69% negative)
🔴 Returns:     -0.73  (14% positive, 86% negative)
🔴 App/Website: -0.76  (12% positive, 88% negative)
```

### **Recommendation System Capacity**
- Quality-First Buyers: ~14,000 matching reviews
- Fast Delivery Seekers: ~21,000 matching reviews
- Value Shoppers: ~1,000 matching reviews
- Service-Sensitive: ~2,000 matching reviews

---

## 🛠️ Technical Details

### **Technologies Used**
- **LLM:** Anthropic Claude (Haiku 3.5)
- **ML Model:** BERT for Sequence Classification
- **Language:** Python 3.9+
- **Key Libraries:** transformers, torch, anthropic, pandas, matplotlib

### **Pipeline Architecture**
```
Raw Data → Clean → Merge → Claude API → BERT Training → BERT Inference → Analysis
  43K      43K      43K       10K           10K            37K           46K
```

### **Cost Breakdown**
- Claude API: $0.80/M input + $4.00/M output tokens
- 9,999 reviews × ~400 tokens = $6.00
- BERT inference: $0 (local)
- **Total project cost: $6.00**

---

## 🎓 For Recruiters & Portfolio Viewers

### **Skills Demonstrated**
✅ **NLP:** Aspect-based sentiment analysis, multi-label classification  
✅ **LLMs:** Claude API integration, prompt engineering  
✅ **ML:** BERT fine-tuning, model training & inference  
✅ **Data Engineering:** Multi-source data integration, ETL pipelines  
✅ **Cost Optimization:** Hybrid LLM+ML approach (79% savings)  
✅ **Portuguese NLP:** Specialized language model selection  
✅ **Business Analysis:** Actionable insights from unstructured data  
✅ **Visualization:** matplotlib, seaborn dashboards  

### **Interview Talking Points**
1. **Innovation:** "I used Claude API to create high-quality training data for BERT, achieving 79% cost savings compared to labeling all 46K reviews with the LLM."
2. **Business Value:** "The analysis revealed that Temu's poor rating isn't due to product quality (59% positive), but broken returns and app UX."
3. **Technical Depth:** "Multi-label BERT classification with 8 aspects, trained on 9,999 Claude-labeled examples, scaled to 46K reviews."
4. **Production-Ready:** "Complete reproducible pipeline with error handling, progress tracking, and resume capability."

---

## 📧 Contact

**Your Name**  
📧 atolagbeibukun001@gmail.com  
🔗 [LinkedIn](https://linkedin.com/in/yourprofile)  
🐙 [GitHub](https://github.com/yourusername)  

---

**⭐ If this project helped you, please star it on GitHub!**
