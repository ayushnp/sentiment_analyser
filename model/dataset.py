# model/dataset.py

from datasets import load_dataset
from transformers import AutoTokenizer

# ── 1. Load the dataset ──────────────────────────────────────────────
def load_data():
    print("Loading Twitter sentiment dataset...")
    dataset = load_dataset("tweet_eval", "sentiment")
    print("Dataset loaded!")
    print(dataset)
    return dataset

# ── 2. Explore the data ──────────────────────────────────────────────
def explore_data(dataset):
    print("\n--- Sample tweet ---")
    print(dataset["train"][0])

    print("\n--- Label mapping ---")
    print("0 = negative, 1 = neutral, 2 = positive")

    print("\n--- Dataset size ---")
    print(f"Train: {len(dataset['train'])} tweets")
    print(f"Validation: {len(dataset['validation'])} tweets")
    print(f"Test: {len(dataset['test'])} tweets")

# ── 3. Tokenise the data ─────────────────────────────────────────────
# Tokenising = converting raw text into numbers the model understands
tokenizer = AutoTokenizer.from_pretrained("distilbert-base-uncased")

def tokenize_function(examples):
    return tokenizer(
        examples["text"],
        padding="max_length",   # pad short tweets to same length
        truncation=True,         # cut tweets longer than 128 tokens
        max_length=128
    )

def prepare_data():
    dataset = load_data()
    explore_data(dataset)

    print("\nTokenising dataset...")
    tokenized = dataset.map(tokenize_function, batched=True)
    print("Tokenising done!")

    return tokenized

# ── 4. Run this file directly to test ────────────────────────────────
if __name__ == "__main__":
    prepare_data()