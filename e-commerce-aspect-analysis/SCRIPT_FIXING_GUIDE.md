# Script Fixing Guide
How to update all scripts to use relative paths

---

## ✅ What I've Fixed For You

I've created fixed versions of these key scripts:

1. ✅ `01_data_prep_temu_FIXED.py` - Relative paths
2. ✅ `04_aspect_extraction_claude_FIXED.py` - Relative paths + environment variables
3. ✅ `11_recommendation_system.py` - NEW unified recommendation system

---

## 📝 Pattern to Follow

### **OLD WAY (Hardcoded):**
```python
df = pd.read_csv("C:/Users/Atola/Downloads/temu_aspects.csv")
```

### **NEW WAY (Relative):**
```python
import os

# At the top of your script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")

# Then use it
df = pd.read_csv(os.path.join(DATA_OUTPUTS, "temu_aspects.csv"))
```

---

## 🗂️ Directory Structure Reference

```python
# Standard paths for all scripts
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# Data directories
DATA_RAW = os.path.join(PROJECT_ROOT, "data", "raw")
DATA_PROCESSED = os.path.join(PROJECT_ROOT, "data", "processed")
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")

# Model directory
MODEL_DIR = os.path.join(PROJECT_ROOT, "models", "bert_aspect_model")

# Output directories
OUTPUT_VIZ = os.path.join(PROJECT_ROOT, "outputs", "visualizations")
OUTPUT_REPORTS = os.path.join(PROJECT_ROOT, "outputs", "reports")
```

---

## 📋 Scripts to Fix

### **02_data_prep_olist.py**

**Find:**
```python
df = pd.read_csv("C:/Users/Atola/Downloads/brazil_data/olist_order_reviews_dataset.csv")
```

**Replace with:**
```python
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_RAW = os.path.join(PROJECT_ROOT, "data", "raw")
DATA_PROCESSED = os.path.join(PROJECT_ROOT, "data", "processed")
OUTPUT_VIZ = os.path.join(PROJECT_ROOT, "outputs", "visualizations")

os.makedirs(DATA_PROCESSED, exist_ok=True)
os.makedirs(OUTPUT_VIZ, exist_ok=True)

df = pd.read_csv(os.path.join(DATA_RAW, "olist_order_reviews_dataset.csv"))
```

**Find:**
```python
plt.savefig('C:/Users/Atola/Downloads/olist_eda.png', ...)
```

**Replace with:**
```python
plt.savefig(os.path.join(OUTPUT_VIZ, 'olist_eda.png'), ...)
```

**Find:**
```python
df_final.to_csv("C:/Users/Atola/Downloads/olist_reviews_clean.csv", ...)
```

**Replace with:**
```python
df_final.to_csv(os.path.join(DATA_PROCESSED, "olist_reviews_clean.csv"), ...)
```

---

### **03_merge_datasets.py**

**Find:**
```python
temu = pd.read_csv("C:/Users/Atola/Downloads/temu_reviews_clean.csv")
olist = pd.read_csv("C:/Users/Atola/Downloads/olist_reviews_clean.csv")
```

**Replace with:**
```python
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_PROCESSED = os.path.join(PROJECT_ROOT, "data", "processed")

os.makedirs(DATA_PROCESSED, exist_ok=True)

temu = pd.read_csv(os.path.join(DATA_PROCESSED, "temu_reviews_clean.csv"))
olist = pd.read_csv(os.path.join(DATA_PROCESSED, "olist_reviews_clean.csv"))
```

**Find all output paths like:**
```python
df_merged.to_csv("C:/Users/Atola/Downloads/unified_reviews.csv", ...)
```

**Replace with:**
```python
df_merged.to_csv(os.path.join(DATA_PROCESSED, "unified_reviews.csv"), ...)
```

---

### **05_prepare_bert_training.py** (prepare_training.py)

**Find:**
```python
INPUT = "C:/Users/Atola/Downloads/temu_aspects.csv"
OUTPUT = "C:/Users/Atola/Downloads/training_data.csv"
```

**Replace with:**
```python
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")

INPUT = os.path.join(DATA_OUTPUTS, "temu_aspects.csv")
OUTPUT = os.path.join(DATA_OUTPUTS, "training_data.csv")
```

---

### **06_train_bert_model.py** (train_model.py)

**Find:**
```python
INPUT_FILE = "C:/Users/Atola/Downloads/training_data.csv"
OUTPUT_DIR = "C:/Users/Atola/Downloads/aspect_model"
```

**Replace with:**
```python
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")
MODEL_DIR = os.path.join(PROJECT_ROOT, "models", "bert_aspect_model")

os.makedirs(MODEL_DIR, exist_ok=True)

INPUT_FILE = os.path.join(DATA_OUTPUTS, "training_data.csv")
OUTPUT_DIR = MODEL_DIR
```

---

### **07_bert_predictions.py** (label_remaining_reviews.py)

**Find:**
```python
MODEL_PATH = "C:/Atola/Recommendation/aspect_model"
INPUT_FILE = "C:/Users/Atola/Downloads/unified_reviews_polarized.csv"
OUTPUT_FILE = "C:/Users/Atola/Downloads/all_reviews_aspects_local.csv"
```

**Replace with:**
```python
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
MODEL_DIR = os.path.join(PROJECT_ROOT, "models", "bert_aspect_model")
DATA_PROCESSED = os.path.join(PROJECT_ROOT, "data", "processed")
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")

MODEL_PATH = MODEL_DIR
INPUT_FILE = os.path.join(DATA_PROCESSED, "unified_reviews_polarized.csv")
OUTPUT_FILE = os.path.join(DATA_OUTPUTS, "all_reviews_aspects_local.csv")
```

---

### **08_convert_bert_format.py**

**Find:**
```python
df = pd.read_csv("C:/Users/Atola/Downloads/recommendation_project/all_reviews_aspects_structured.csv")
```

**Replace with:**
```python
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")

df = pd.read_csv(os.path.join(DATA_OUTPUTS, "all_reviews_aspects_structured.csv"))
```

**Find:**
```python
output_path = "C:/Users/Atola/Downloads/bert_predictions_claude_format.csv"
```

**Replace with:**
```python
output_path = os.path.join(DATA_OUTPUTS, "bert_36k_claude_format.csv")
```

---

### **09_analyze_bert_results.py**

**Find:**
```python
df = pd.read_csv("C:/Users/Atola/Downloads/recommendation_project/all_reviews_aspects_structured.csv")
```

**Replace with:**
```python
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")
OUTPUT_VIZ = os.path.join(PROJECT_ROOT, "outputs", "visualizations")

os.makedirs(OUTPUT_VIZ, exist_ok=True)

df = pd.read_csv(os.path.join(DATA_OUTPUTS, "all_reviews_aspects_structured.csv"))
```

**Find:**
```python
plt.savefig('C:/Users/Atola/Downloads/bert_36k_analysis.png', ...)
```

**Replace with:**
```python
plt.savefig(os.path.join(OUTPUT_VIZ, 'bert_36k_analysis.png'), ...)
```

---

### **10_final_merge_and_analysis.py**

**Find:**
```python
claude_df = pd.read_csv("C:/Users/Atola/Downloads/temu_aspects.csv")
bert_df = pd.read_csv("C:/Users/Atola/Downloads/bert_36k_claude_format.csv")
```

**Replace with:**
```python
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")
OUTPUT_VIZ = os.path.join(PROJECT_ROOT, "outputs", "visualizations")

os.makedirs(OUTPUT_VIZ, exist_ok=True)

claude_df = pd.read_csv(os.path.join(DATA_OUTPUTS, "temu_aspects.csv"))
bert_df = pd.read_csv(os.path.join(DATA_OUTPUTS, "bert_36k_claude_format.csv"))
```

**Find all save paths and update similarly**

---

## 🔄 Quick Search & Replace

Use your IDE's find-and-replace feature:

**Find:** `C:/Users/Atola/Downloads/`  
**Replace:** *(varies by script - see above)*

**Find:** `C:/Atola/Recommendation/`  
**Replace:** *(model directory path)*

---

## ✅ Verification

After fixing all scripts, verify they work:

```bash
# Test each script can find its inputs
python scripts/01_data_prep_temu.py --dry-run

# Or run a quick test
python -c "
import sys
sys.path.append('scripts')
from scripts.01_data_prep_temu import *
print('✅ Imports work!')
"
```

---

## 📌 Pro Tips

1. **Use os.path.join() everywhere** - Works on Windows, Mac, Linux
2. **Create directories before writing** - Use `os.makedirs(path, exist_ok=True)`
3. **Check file exists before reading** - Use `os.path.exists(file_path)`
4. **Store BASE_DIR at top** - Makes it easy to update later

---

## 🎯 Next Steps

Once all scripts are fixed:

1. Test each script individually
2. Run complete pipeline end-to-end
3. Commit to GitHub
4. Add sample data for others to test

---

## Need Help?

If you get stuck, compare your script to the FIXED versions I created:
- `01_data_prep_temu_FIXED.py`
- `04_aspect_extraction_claude_FIXED.py`
- `11_recommendation_system.py`

These show the complete pattern!
