import os
import pdfplumber
from langchain_text_splitters import CharacterTextSplitter
import json

PDF_DIRS = ["./doc", "./industrial_dataset/manuals"]
OUT_DIR = "./data/chunks"
os.makedirs(OUT_DIR, exist_ok=True)

text_splitter = CharacterTextSplitter(
    separator="\n",
    chunk_size=1000,      # 推荐 800-1200
    chunk_overlap=200
)

def pdf_to_text(path):
    texts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                texts.append(t)
    return "\n".join(texts)

count = 0
for pdf_dir in PDF_DIRS:
    if not os.path.exists(pdf_dir):
        continue
    for fname in os.listdir(pdf_dir):
        if not fname.lower().endswith(".pdf"):
            continue
        path = os.path.join(pdf_dir, fname)
        txt = pdf_to_text(path)
        chunks = text_splitter.split_text(txt)
        base = os.path.splitext(fname)[0]
        for i, c in enumerate(chunks):
            out = {
                "source_pdf": fname,
                "chunk_id": f"{base}_{i}",
                "text": c
            }
            with open(os.path.join(OUT_DIR, f"{base}_{i}.json"), "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
            count += 1

print(f"wrote {count} chunks to {OUT_DIR}")
