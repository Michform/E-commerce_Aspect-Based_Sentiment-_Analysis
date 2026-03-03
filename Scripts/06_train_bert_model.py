import os
import pandas as pd
import ast
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments
)

print("="*60)
print("STEP 6: TRAIN BERT MODEL")
print("="*60)

# ==================================================
# CONFIGURATION - RELATIVE PATHS
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_OUTPUTS = os.path.join(PROJECT_ROOT, "data", "outputs")
MODEL_DIR = os.path.join(PROJECT_ROOT, "models", "bert_aspect_model")

# Create directory
os.makedirs(MODEL_DIR, exist_ok=True)

MODEL_NAME = "neuralmind/bert-base-portuguese-cased"
INPUT_FILE = os.path.join(DATA_OUTPUTS, "training_data.csv")
OUTPUT_DIR = MODEL_DIR

# ==================================================
# 1. LOAD TRAINING DATA
# ==================================================

print(f"\n📂 Loading: {INPUT_FILE}")
if not os.path.exists(INPUT_FILE):
    print(f"❌ File not found!")
    print(f"   Run '05_prepare_bert_training.py' first!")
    exit(1)

df = pd.read_csv(INPUT_FILE)
print(f"✅ Loaded {len(df):,} training samples")

# Parse labels from string to list
df["labels"] = df["labels"].apply(ast.literal_eval)

# Shuffle
df = df.sample(frac=1, random_state=42).reset_index(drop=True)
print(f"✅ Data shuffled")

# ==================================================
# 2. TRAIN/VAL SPLIT
# ==================================================

print(f"\n🔪 Splitting data...")

train_size = int(0.9 * len(df))
df_train = df[:train_size]
df_val = df[train_size:]

print(f"✅ Train set: {len(df_train):,} samples")
print(f"✅ Val set:   {len(df_val):,} samples")

train_dataset = Dataset.from_pandas(df_train)
val_dataset = Dataset.from_pandas(df_val)

# ==================================================
# 3. TOKENIZATION
# ==================================================

print(f"\n🔤 Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
print(f"✅ Tokenizer loaded: {MODEL_NAME}")

def tokenize(example):
    return tokenizer(
        example["text"],
        truncation=True,
        padding="max_length",
        max_length=128  # reduced from 256 for faster CPU training
    )

print(f"\n⚙️  Tokenizing...")
train_dataset = train_dataset.map(tokenize, batched=True)
val_dataset = val_dataset.map(tokenize, batched=True)
print(f"✅ Tokenization complete")

# ==================================================
# 4. PREPARE LABELS
# ==================================================

def convert_labels(example):
    example["labels"] = [float(i) for i in example["labels"]]
    return example

train_dataset = train_dataset.map(convert_labels)
val_dataset = val_dataset.map(convert_labels)

train_dataset.set_format(type="torch", columns=["input_ids", "attention_mask", "labels"])
val_dataset.set_format(type="torch", columns=["input_ids", "attention_mask", "labels"])

print(f"✅ Labels converted to float tensors")

# ==================================================
# 5. LOAD MODEL
# ==================================================

print(f"\n🤖 Loading BERT model...")
model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME,
    num_labels=8,
    problem_type="multi_label_classification"
)
print(f"✅ Model loaded: {MODEL_NAME}")
print(f"   Task: Multi-label classification (8 aspects)")

# ==================================================
# 6. TRAINING CONFIGURATION
# ==================================================

print(f"\n⚙️  Configuring training...")

training_args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    per_device_train_batch_size=8,
    per_device_eval_batch_size=8,
    num_train_epochs=3,
    learning_rate=2e-5,
    logging_steps=100,
    save_steps=500,
    eval_strategy="steps",
    eval_steps=500,
    save_total_limit=2,
    no_cuda=True,  # Force CPU (change to False if GPU available)
    report_to="none"  # Disable wandb
)

print(f"✅ Training configuration:")
print(f"   Epochs: 3")
print(f"   Batch size: 8")
print(f"   Learning rate: 2e-5")
print(f"   Device: CPU (change no_cuda=False for GPU)")
print(f"   Max length: 128 tokens")

# ==================================================
# 7. TRAIN MODEL
# ==================================================

print(f"\n🚀 Starting training...")
print(f"⏰ Estimated time: 1-2 hours on CPU, 10-20 min on GPU")
print("-"*60)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=val_dataset,
)

trainer.train()

print("\n✅ Training complete!")

# ==================================================
# 8. SAVE MODEL
# ==================================================

print(f"\n💾 Saving model...")
trainer.save_model(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print(f"✅ Model saved to: {OUTPUT_DIR}")

# ==================================================
# 9. SUMMARY
# ==================================================

print("\n" + "="*60)
print("✅ STEP 6 COMPLETE — BERT model trained!")
print("="*60)
print(f"\nModel location: {OUTPUT_DIR}")
print(f"Files created:")
print(f"  - config.json")
print(f"  - pytorch_model.bin (or model.safetensors)")
print(f"  - tokenizer.json")
print(f"  - tokenizer_config.json")

print(f"\n🎯 Model Capabilities:")
print(f"  ✅ Multi-label classification")
print(f"  ✅ 8 e-commerce aspects")
print(f"  ✅ Portuguese language")
print(f"  ✅ Ready for inference")

print(f"\nNext step: Run predictions (07_bert_predictions.py)")
print("="*60)
