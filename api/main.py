# api/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import time

# ── 1. Create the FastAPI app ────────────────────────────────────────
app = FastAPI(
    title="Sentiment Analysis API",
    description="Real-time sentiment analysis using fine-tuned DistilBERT",
    version="1.0.0"
)

# ── 2. Load model once when API starts ──────────────────────────────
# We load it here so it stays in memory — not reloaded every request
print("Loading model...")
tokenizer = AutoTokenizer.from_pretrained("./model/saved")
model = AutoModelForSequenceClassification.from_pretrained("./model/saved")
model.eval()
print("Model ready!")

# ── 3. Label mapping ─────────────────────────────────────────────────
LABELS = {0: "negative", 1: "neutral", 2: "positive"}

# ── 4. Define request and response shapes ───────────────────────────
# Pydantic automatically validates incoming data
class TextInput(BaseModel):
    text: str

class PredictionOutput(BaseModel):
    text: str
    label: str
    score: float
    latency_ms: float

# ── 5. Health check endpoint ─────────────────────────────────────────
# Always add this — shows the API is alive
@app.get("/health")
def health():
    return {"status": "ok", "model": "distilbert-sentiment"}

# ── 6. Prediction endpoint ───────────────────────────────────────────
@app.post("/predict", response_model=PredictionOutput)
def predict(body: TextInput):
    if not body.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    start = time.time()

    # Tokenise input
    inputs = tokenizer(
        body.text,
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=128,
        return_token_type_ids=False
    )

    # Run through model
    with torch.no_grad():
        outputs = model(**inputs)

    # Convert to probabilities
    scores = torch.softmax(outputs.logits, dim=1)
    predicted_class = torch.argmax(scores).item()
    confidence = scores[0][predicted_class].item()

    latency = round((time.time() - start) * 1000, 2)

    return PredictionOutput(
        text=body.text,
        label=LABELS[predicted_class],
        score=round(confidence, 3),
        latency_ms=latency
    )

# ── 7. Batch prediction endpoint ─────────────────────────────────────
# Predict multiple texts at once — useful for the Reddit stream
class BatchInput(BaseModel):
    texts: list[str]

@app.post("/predict/batch")
def predict_batch(body: BatchInput):
    if not body.texts:
        raise HTTPException(status_code=400, detail="Texts list cannot be empty")
    
    results = []
    for text in body.texts:
        inputs = tokenizer(
            text,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=128,
            return_token_type_ids=False
        )
        with torch.no_grad():
            outputs = model(**inputs)
        scores = torch.softmax(outputs.logits, dim=1)
        predicted_class = torch.argmax(scores).item()
        confidence = scores[0][predicted_class].item()
        results.append({
            "text": text,
            "label": LABELS[predicted_class],
            "score": round(confidence, 3)
        })
    
    return {"predictions": results, "count": len(results)}