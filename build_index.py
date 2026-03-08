#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""RAG 索引构建脚本 - 用于添加新文档或重建索引"""
import os
import pickle
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from typing import List, Dict
from pathlib import Path

# ============ 配置 ============
# 数据源目录 - 将所有相关文档目录放在这里
DATA_DIRS = [r"d:\RAG\industrial_dataset", r"d:\RAG\doc"]
# 索引保存目录
INDEX_DIR = r"d:\RAG\faiss_index"
# 嵌入模型
EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
# 分块参数
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150


def load_text_files(data_dirs: List[str]) -> List[Dict]:
    """加载多个目录下的所有文件并提取文本"""
    chunks = []
    
    # 支持的文件类型
    supported_extensions = {'.txt', '.md', '.csv', '.json', '.pdf', '.xlsx'}
    
    for dir_path_str in data_dirs:
        data_path = Path(dir_path_str)
        if not data_path.exists():
            print(f"[WARNING] Directory not found: {dir_path_str}")
            continue

        print(f"\n[Scanning directory: {dir_path_str}]")
        files = [f for f in data_path.rglob('*')
                 if f.is_file() and f.suffix.lower() in supported_extensions]

        if not files:
            print(f"  - No supported files found in {dir_path_str}")
            continue

        print(f"  - Found {len(files)} files")

        for file_path in files:
            try:
                content = ""
                ext = file_path.suffix.lower()
                source_name = str(file_path.name)

                # ======== 分类解析 ========
                if ext == '.pdf':
                    try:
                        import pdfplumber
                    except ImportError:
                        print("  [ERROR] pdfplumber not installed. Cannot read PDF.")
                        continue
                    with pdfplumber.open(file_path) as pdf:
                        for page in pdf.pages:
                            extracted = page.extract_text()
                            if extracted:
                                content += extracted + "\n"
                                
                elif ext in {'.xlsx', '.xls'}:
                    try:
                        import pandas as pd
                    except ImportError:
                        print("  [ERROR] pandas or openpyxl not installed. Cannot read Excel.")
                        continue
                    df = pd.read_excel(file_path)
                    content = df.to_csv(index=False)
                    
                else:
                    # 处理 .txt, .md, .csv, .json 等纯文本
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()

                if not content.strip():
                    continue

                # 分块
                file_chunks = chunk_text(content, source_name)
                chunks.extend(file_chunks)
                print(f"  - {source_name}: {len(file_chunks)} chunks")

            except Exception as e:
                print(f"  [ERROR] {file_path.name}: {e}")

    return chunks


def chunk_text(text: str, source: str) -> List[Dict]:
    """将文本分块，并注入文件名作为上下文标签"""
    chunks = []
    start = 0
    chunk_id = 0

    # 给每一块开头注入文件名，极大地提高向量匹配的准确率
    prefix = f"[文档来源: {source}] "

    while start < len(text):
        end = start + CHUNK_SIZE
        # 获取切片内容
        body = text[start:end]
        
        # 拼接后的总内容（带标签）
        full_chunk_text = prefix + body

        chunks.append({
            "text": full_chunk_text,
            "source": source,
            "chunk_id": chunk_id
        })

        chunk_id += 1
        start = end - CHUNK_OVERLAP

    return chunks


def build_index(chunks: List[Dict], model_name: str):
    """构建 FAISS 索引"""
    if not chunks:
        print("[ERROR] No chunks to index")
        return None, None

    print(f"\n[Loading embedding model: {model_name}]")
    model = SentenceTransformer(model_name)

    print(f"[Generating embeddings for {len(chunks)} chunks...]")
    texts = [chunk["text"] for chunk in chunks]
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)

    # 转换为 FAISS 格式
    embeddings = np.array(embeddings, dtype='float32')
    dimension = embeddings.shape[1]

    print(f"\n[Building FAISS index...]")
    print(f"  - Dimension: {dimension}")
    print(f"  - Vectors: {len(embeddings)}")

    # 创建索引
    index = faiss.IndexFlatIP(dimension)  # 内积相似度
    index.add(embeddings)

    return index, chunks


def save_index(index, chunks, index_dir: str):
    """保存索引到磁盘"""
    index_path = os.path.join(index_dir, "index.faiss")
    chunks_path = os.path.join(index_dir, "chunks.pkl")

    # 创建目录
    os.makedirs(index_dir, exist_ok=True)

    # 保存 FAISS 索引
    faiss.write_index(index, index_path)
    print(f"\n[Saved FAISS index: {index_path}]")

    # 保存 chunks
    with open(chunks_path, 'wb') as f:
        pickle.dump(chunks, f)
    print(f"[Saved chunks: {chunks_path}]")

    # 显示文件大小
    index_size = os.path.getsize(index_path) / (1024 * 1024)
    chunks_size = os.path.getsize(chunks_path) / (1024 * 1024)
    print(f"\n[Index file sizes:]")
    print(f"  - index.faiss: {index_size:.1f} MB")
    print(f"  - chunks.pkl: {chunks_size:.1f} MB")
    print(f"  - Total: {index_size + chunks_size:.1f} MB")


def backup_existing_index(index_dir: str):
    """备份现有索引"""
    if not os.path.exists(index_dir):
        return

    import shutil
    from datetime import datetime

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{index_dir}_backup_{timestamp}"

    print(f"\n[WARNING] Existing index found!")
    print(f"[Backing up to: {backup_path}]")

    try:
        shutil.copytree(index_dir, backup_path)
        print(f"[OK] Backup created successfully")
        return True
    except Exception as e:
        print(f"[ERROR] Backup failed: {e}")
        return False


def main():
    print("=" * 70)
    print("RAG Index Builder".center(70))
    print("=" * 70)

    # 安全检查：备份现有索引
    if os.path.exists(INDEX_DIR):
        print("\n" + "!" * 70)
        print("WARNING: This will OVERWRITE the existing index!")
        print("!" * 70)

        # 自动备份
        if not backup_existing_index(INDEX_DIR):
            print("\n[ERROR] Backup failed. Aborting.")
            print("Please manually backup the index directory:")
            print(f"  {INDEX_DIR}")
            return

        print("\n[Continue with index rebuild...]")
        input("Press Enter to continue, or Ctrl+C to cancel...")
        print()

    # 加载文档
    chunks = load_text_files(DATA_DIRS)

    if not chunks:
        print("\n[ERROR] No documents found. Please add documents to:")
        for d in DATA_DIRS:
            print(f"  - {d}")
        return

    print(f"\n[Total chunks: {len(chunks)}]")

    # 构建索引
    index, chunks = build_index(chunks, EMBEDDING_MODEL)

    if index is None:
        print("\n[ERROR] Failed to build index")
        return

    # 保存索引
    save_index(index, chunks, INDEX_DIR)

    print("\n" + "=" * 70)
    print("[SUCCESS] Index built successfully!")
    print("=" * 70)
    print("\nYou can now run the RAG system using:")
    print("  - Double-click: start_menu.bat")
    print("  - Or run: python launcher.py")
    print()


if __name__ == "__main__":
    main()
