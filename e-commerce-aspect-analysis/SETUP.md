# Setup Guide
Complete installation and configuration instructions

---

## 📋 Prerequisites

### **Required**
- Python 3.9 or higher
- pip (Python package manager)
- Git
- 8GB+ RAM (for BERT training)
- 10GB+ free disk space

### **Recommended**
- Virtual environment tool (venv or conda)
- GPU (optional, speeds up BERT training 10x)

---

## ⚙️ Installation

### **Step 1: Clone the Repository**

```bash
git clone https://github.com/yourusername/e-commerce-aspect-analysis.git
cd e-commerce-aspect-analysis
```

### **Step 2: Create Virtual Environment**

**Option A: Using venv** (recommended)
```bash
python -m venv venv

# Activate on Windows:
venv\Scripts\activate

# Activate on Mac/Linux:
source venv/bin/activate
```

**Option B: Using conda**
```bash
conda create -n ecommerce python=3.9
conda activate ecommerce
```

### **Step 3: Install Dependencies**

```bash
pip install -r requirements.txt
```

This will install:
- pandas, numpy (data processing)
- transformers, torch (ML/NLP)
- anthropic (Claude API)
- matplotlib, seaborn (visualization)
- selenium (web scraping)

**Troubleshooting:**
- If torch installation fails, visit [pytorch.org](https://pytorch.org/get-started/locally/) for platform-specific instructions
- For M1/M2 Macs, use: `pip install torch==2.1.0`

### **Step 4: Set Up API Key**

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your favorite editor
nano .env  # or: code .env, vim .env, etc.
```

Add your Anthropic API key:
```
ANTHROPIC_API_KEY=sk-ant-api03-your-actual-key-here
```

**Get an API key:**
1. Go to [https://console.anthropic.com/](https://console.anthropic.com/)
2. Sign up or log in
3. Navigate to API Keys
4. Create new key
5. Copy and paste into `.env`

### **Step 5: Create Project Structure**

```bash
# Create necessary directories
mkdir -p data/raw data/processed data/outputs
mkdir -p models/bert_aspect_model
mkdir -p outputs/visualizations outputs/reports
mkdir -p scripts
```

---

## 📥 Getting the Data

### **Option 1: Sample Data** (Quick Start)

For testing the pipeline without full dataset:

```bash
# Download sample (100 reviews)
# Coming soon - contact repo owner
```

### **Option 2: Full Dataset** (Complete Reproduction)

#### **Temu Reviews** (3,193 reviews)

**Method A: Scrape yourself** (recommended)
```bash
python scripts/00_web_scraper.py
```
- Runtime: ~30 minutes for 3K reviews
- Output: `data/raw/temu_reviews.csv`

**Method B: Use pre-scraped data**
- Contact repo owner for access

#### **Olist Brazilian E-commerce** (40,977 reviews)

1. Go to [Kaggle Olist Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
2. Download `olist_order_reviews_dataset.csv`
3. Place in: `data/raw/olist_order_reviews_dataset.csv`

### **Option 3: Pre-processed Data** (Skip Steps 1-3)

If you want to skip data preparation and jump straight to Claude API / BERT:

Download preprocessed files:
- `unified_reviews_polarized.csv` → `data/processed/`
- Contact repo owner for access

---

## 🚀 Running the Pipeline

### **Complete Pipeline** (Start to Finish)

```bash
# 1. Data Preparation (15 minutes)
python scripts/01_data_prep_temu.py
python scripts/02_data_prep_olist.py
python scripts/03_merge_datasets.py

# 2. Claude API Extraction (30 minutes, costs ~$6)
python scripts/04_aspect_extraction_claude.py

# 3. BERT Training (1-2 hours on CPU, 10 min on GPU)
python scripts/05_prepare_bert_training.py
python scripts/06_train_bert_model.py

# 4. BERT Inference (20 minutes)
python scripts/07_bert_predictions.py
python scripts/08_convert_bert_format.py

# 5. Final Analysis (5 minutes)
python scripts/09_analyze_bert_results.py
python scripts/10_final_merge_analysis.py

# 6. Recommendation System (instant)
python scripts/11_recommendation_system.py
```

### **Partial Runs** (Skip Steps)

**Already have Claude labels?** Skip to BERT training:
```bash
python scripts/05_prepare_bert_training.py
python scripts/06_train_bert_model.py
python scripts/07_bert_predictions.py
```

**Already have BERT predictions?** Skip to analysis:
```bash
python scripts/08_convert_bert_format.py
python scripts/10_final_merge_analysis.py
```

---

## 🔧 Configuration

### **Adjust Claude API Settings**

Edit `scripts/04_aspect_extraction_claude.py`:

```python
# Reduce cost (process fewer reviews)
MAX_REVIEWS = 1000  # Instead of 10000

# Adjust rate limit (faster processing)
DELAY_SECONDS = 0.2  # Instead of 0.5
```

### **Adjust BERT Training**

Edit `scripts/06_train_bert_model.py`:

```python
# Faster training (less epochs)
num_train_epochs=1  # Instead of 3

# Smaller batches (for low RAM)
per_device_train_batch_size=4  # Instead of 8

# Use GPU (if available)
no_cuda=False  # Instead of True
```

---

## ✅ Verification

### **Test Installation**

```bash
# Test Python version
python --version  # Should be 3.9+

# Test imports
python -c "import pandas, torch, anthropic; print('✅ All imports successful')"

# Test API key
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('✅ API key loaded' if os.getenv('ANTHROPIC_API_KEY') else '❌ No API key')"
```

### **Test Pipeline**

Run with sample data (100 reviews):
```bash
# Create small test file
head -n 101 data/processed/unified_reviews_polarized.csv > test_100.csv

# Test Claude API (costs ~$0.10)
python scripts/04_aspect_extraction_claude.py --input test_100.csv --max-reviews 100
```

---

## 🐛 Troubleshooting

### **Issue: ModuleNotFoundError**

```bash
# Reinstall requirements
pip install -r requirements.txt --force-reinstall
```

### **Issue: CUDA out of memory**

Edit `scripts/06_train_bert_model.py`:
```python
per_device_train_batch_size=4  # Reduce from 8
no_cuda=True  # Force CPU training
```

### **Issue: API key not found**

```bash
# Check .env file exists
ls -la .env

# Check contents
cat .env

# Make sure it's loaded
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print(os.getenv('ANTHROPIC_API_KEY'))"
```

### **Issue: FileNotFoundError**

Make sure you're running scripts from the project root:
```bash
# Wrong (from scripts directory):
cd scripts/
python 01_data_prep_temu.py  # ❌ Will fail

# Correct (from project root):
cd e-commerce-aspect-analysis/
python scripts/01_data_prep_temu.py  # ✅ Will work
```

### **Issue: Selenium WebDriver errors**

```bash
# Update Chrome driver
pip install --upgrade webdriver-manager

# Or use Firefox instead (edit 00_web_scraper.py)
```

---

## 💾 Expected File Sizes

After running complete pipeline:

```
data/raw/
├── temu_reviews.csv                    ~2 MB
├── olist_order_reviews_dataset.csv     ~30 MB

data/processed/
├── temu_reviews_clean.csv              ~1.5 MB
├── olist_reviews_clean.csv             ~15 MB
├── unified_reviews_polarized.csv       ~10 MB

data/outputs/
├── temu_aspects.csv                    ~3 MB
├── bert_36k_claude_format.csv          ~15 MB
├── final_combined_46k.csv              ~18 MB

models/bert_aspect_model/
├── model.safetensors                   ~425 MB
├── config.json                         ~1 KB
├── tokenizer.json                      ~2 MB

outputs/visualizations/
├── *.png                               ~5 MB total
```

**Total:** ~520 MB

---

## 🎯 Next Steps

1. ✅ Complete installation
2. ✅ Get your data
3. ✅ Run the pipeline
4. 📊 Explore the results in `outputs/visualizations/`
5. 🎓 Read the analysis in `final_combined_analysis.png`
6. 💡 Build on top of this project!

---

## 📚 Additional Resources

- [Anthropic API Docs](https://docs.anthropic.com/)
- [HuggingFace Transformers](https://huggingface.co/docs/transformers/)
- [Pandas Documentation](https://pandas.pydata.org/docs/)
- [BERT Paper](https://arxiv.org/abs/1810.04805)

---

## 💬 Get Help

- **Issues:** Open a GitHub issue
- **Questions:** Discussion board
- **Email:** your.email@example.com

---

**✅ Setup complete! You're ready to go!**
