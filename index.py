import os
import json
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

CHUNKS_DIR = "./data/chunks"
PERSIST_DIR = "./db/chroma"

# 使用 BGE-small 中文 embedding
embedding = HuggingFaceEmbeddings(model_name="BAAI/bge-small-zh-v1.5")

# 如果内存不够，设置 client_settings 以文件存储
db = Chroma(persist_directory=PERSIST_DIR, embedding_function=embedding)

docs = []
metadatas = []
ids = []
for fname in os.listdir(CHUNKS_DIR):
    if not fname.endswith(".json"):
        continue
    with open(os.path.join(CHUNKS_DIR, fname), "r", encoding="utf-8") as f:
        j = json.load(f)
    docs.append(j["text"])
    metadatas.append({"source": j["source_pdf"], "chunk_id": j["chunk_id"]})
    ids.append(j["chunk_id"])

db.add_texts(docs, metadatas=metadatas, ids=ids)
db.persist()
print("indexed", len(docs))
