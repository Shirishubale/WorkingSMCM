from transformers import (
    pipeline,
    M2M100ForConditionalGeneration,
    M2M100Tokenizer,
    CLIPProcessor,
    CLIPModel
)
from langdetect import detect
from PIL import Image
import torch

m2m_tokenizer = M2M100Tokenizer.from_pretrained("facebook/m2m100_418M")
m2m_model = M2M100ForConditionalGeneration.from_pretrained("facebook/m2m100_418M")


toxicity_model = pipeline(
    "text-classification",
    model="unitary/toxic-bert",
    return_all_scores = True
)

clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
labels = ["nudity", "violence", "hate symbol", "weapon", "non-harmful"]


def translate_to_en(text: str) -> str:
    try:
        src = detect(text)
    except:
        sec = "en"
    
    if src == "en":
        return text

    m2m_tokenizer.src_lang = src
    encoded = m2m_tokenizer(text, return_tensors='pt')

    generated = m2m_model.generate(
        **encoded,
        forced_bos_token_id = m2m_tokenizer.get_lang_id("en")
    )
    return m2m_tokenizer.batch_decode(generated, skip_special_tokens=True)[0]



def moderate_text(text: str, threshold: float=0.79):
    en_text = translate_to_en(text)
    scores = toxicity_model(en_text)[0]
    toxic_score = next(
        (r["score"] for r in scores if r["label"].lower() != "non-toxic"),
        0.0
    )
    return toxic_score >= threshold, float(toxic_score)

def moderate_image(image_path : str, threshold: float = 0.5):
    img = Image.open(image_path).convert("RGB")
    inputs = processor(text=labels, images=img, return_tensors='pt', padding=True)
    outputs = clip_model(**inputs)
    logits = outputs.logits_per_image.softmax(dim=1)[0]
    score, idx = float(logits.max()), int(logits.argmax())
    label = labels[idx]
    is_harmful = (label != "non harmful") and (score >= threshold)
    return is_harmful, label, score
