#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""工业 RAG 系统 - 最终加固版 (基于 Qwen2.5 1.5B)"""
import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
import pickle
import time
import sys
import re
import numpy as np
import faiss
import ollama
from sentence_transformers import SentenceTransformer
from typing import List, Dict

# ============ 配置 ============
DATA_DIR = r"d:\RAG\industrial_dataset"
INDEX_DIR = r"d:\RAG\faiss_index"
EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
OLLAMA_MODEL = "qwen2.5:1.5b"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
TOP_K = 8

# ============ 报警码检测 ============
# 1.2 辅助关键词：需要同时含有这些词，才确认是报警查询（避免普通数字误触发）
_ALARM_KEYWORDS = {"报警", "alarm", "error", "故障", "排查", "维修", "维护", "故障码", "alm", "sv", "al", "sp"}

def detect_alarm_code(query: str) -> bool:
    """
    任务 1.1 + 1.2
    检测问题是否含有工业报警码（字母前缀+3位以上数字，如 SV0401、AL003、401）。
    策略：
    - 若匹配到 字母+数字 格式（如 SV0401、AL003），直接返回 True。
    - 若只匹配到纯数字（如 401），需要查询中同时含有报警相关关键词才返回 True。
    """
    q_lower = query.lower()
    # 字母前缀 + 数字：直接认定为报警码（如 SV0401、AL003）
    if re.search(r'[A-Za-z]{1,4}\d{3,}', query):
        return True
    # 纯数字 >= 3位：需要配合关键词
    if re.search(r'\b\d{3,}\b', query):
        if any(kw in q_lower for kw in _ALARM_KEYWORDS):
            return True
    return False

# ============ 缓存管理器 ============
class CacheManager:
    def __init__(self):
        self.cache_hits = 0
        self.cache_misses = 0

    def record_hit(self):
        self.cache_hits += 1

    def record_miss(self):
        self.cache_misses += 1

    def print_stats(self):
        total = self.cache_hits + self.cache_misses
        if total > 0:
            rate = (self.cache_hits / total) * 100
            print(f"\n[Cache Stats] Hits: {self.cache_hits}, Misses: {self.cache_misses}, Hit Rate: {rate:.1f}%")

cache_manager = CacheManager()

# ============ 检索核心 ============
class CachedRetriever:
    def __init__(self, model, index, chunks, cache_size=256):
        self.model = model
        self.index = index
        self.chunks = chunks
        self._encode_cache = {}  # 简单的 LRU 缓存
        self.cache_size = cache_size

    def get_embedding(self, query: str):
        query_hash = query.strip()
        if query_hash in self._encode_cache:
            cache_manager.record_hit()
            return self._encode_cache[query_hash], True
        
        # 计算新向量
        embedding = self.model.encode([query], normalize_embeddings=True)[0]
        
        # 维护缓存大小
        if len(self._encode_cache) >= self.cache_size:
            oldest_key = next(iter(self._encode_cache))
            del self._encode_cache[oldest_key]

        self._encode_cache[query_hash] = embedding
        cache_manager.record_miss()
        return embedding, False

    def retrieve(self, query: str, top_k=TOP_K) -> List[Dict]:
        """增强版检索：向量搜索 + 关键词强制注入（针对工业报警码）"""
        start = time.time()
        
        # 1. 向量搜索获取候选
        query_vec, is_cached = self.get_embedding(query)
        query_vec = np.array(query_vec, dtype='float32').reshape(1, -1)
        scores, indices = self.index.search(query_vec, top_k * 2)

        vec_results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.chunks):
                vec_results.append({
                    "text": self.chunks[idx]["text"],
                    "source": self.chunks[idx]["source"],
                    "score": float(scores[0][i])
                })

        # 2. 关键词强制注入：提取数字，全库扫描命中的 PDF 块，强制排最前
        codes = re.findall(r'\d+', query)
        normalized_codes = set()
        for c in codes:
            normalized_codes.add(c)
            try:
                normalized_codes.add(str(int(c)))  # 0401 -> 401
            except:
                pass

        forced = []
        seen_texts = set()
        for code in normalized_codes:
            if len(code) < 2:
                continue
            for chunk in self.chunks:
                # 只注入 PDF 来源的块（CSV 噪音不注入）
                if code in chunk["text"] and chunk["source"].lower().endswith(".pdf"):
                    key = chunk["text"][:80]
                    if key not in seen_texts:
                        seen_texts.add(key)
                        forced.append({
                            "text": chunk["text"],
                            "source": chunk["source"],
                            "score": 99.0  # 强制排最前
                        })
            if len(forced) >= 3:  # 最多强制注入 3 块
                break

        # 3. 合并：强制块在前，向量结果在后（去重）
        forced_texts = {r["text"][:80] for r in forced}
        vec_deduped = [r for r in vec_results if r["text"][:80] not in forced_texts]

        combined = forced + vec_deduped
        combined = combined[:top_k]

        elapsed = (time.time() - start) * 1000
        return combined, elapsed, is_cached


# ============ 索引加载 ============
def load_index():
    index_path = os.path.join(INDEX_DIR, "index.faiss")
    chunks_path = os.path.join(INDEX_DIR, "chunks.pkl")

    if not os.path.exists(index_path) or not os.path.exists(chunks_path):
        return None, None

    index = faiss.read_index(index_path)
    with open(chunks_path, 'rb') as f:
        chunks = pickle.load(f)
    return index, chunks

# ============ LLM 调用 ============

# 任务 2.1：通用 Prompt 模板（不变）
def _build_prompt_general(query: str, context: str) -> str:
    return f"""你是一个专业的工业机器人维修专家。请严格根据参考资料回答。

[准则]
1. 使用中文回答。资料中的英文请直接翻译总结。
2. 如果资料完全没提到，请回答"资料中未提及"。

[参考资料]
{context}

[问题]
{query}

请给出专业详尽的回答："""


# 任务 2.2 + 2.3：精准引用 Prompt 模板（报警码模式）
def _build_prompt_precise(query: str, context: str) -> str:
    return f"""你是一个专业的工业设备维修专家。以下是来自技术维修手册的原文资料。

[重要指令 - 必须严格遵守]
1. 使用中文回答。
2. 参考资料来自技术规范手册，请逐段翻译手册原文，不要自己添加通用化的检查步骤。
3. 如果资料中提到了报警码的含义（如 ALARM 401, *DRDY, READY signal），必须在回答中明确引用并翻译。
4. 严禁输出手册中未提及的通用维修步骤（如"检查软件版本"、"检查网络连接"等）。
5. 如果资料确实没有提到该报警码，请直接说"手册中未找到该报警码的具体说明"。

[参考资料]
{context}

[问题]
{query}

请直接翻译并引用手册内容来回答："""


def generate_answer_with_llm(query: str, retrieved_docs: List[Dict]):
    """
    任务 3.1~3.3：根据 detect_alarm_code 结果选择 Prompt 模板，并在控制台显示当前模式。
    """
    if not retrieved_docs:
        print("\n\n[Answer]: 抱歉，未找到相关参考资料。")
        return

    # 显示文件来源
    sources = sorted(list(set([d['source'] for d in retrieved_docs])))
    print(f"📖 检索到参考文件: {', '.join(sources)}")

    # 任务 3.1：检测报警码，选择模式
    is_alarm_query = detect_alarm_code(query)
    if is_alarm_query:
        mode_label = "🔍 精准引用模式（报警码检测命中）"
    else:
        mode_label = "💬 通用问答模式"
    print(f"[模式] {mode_label}")

    try:
        # 任务 3.2：根据模式组装上下文
        context_items = []
        for i, d in enumerate(retrieved_docs):
            if is_alarm_query:
                # 任务 2.3：精准引用模式加上技术手册标注
                prefix = f"【技术手册原文 - 请逐段翻译，不要扩写 | 来源: {d['source']}】"
            else:
                prefix = f"【参考资料 {i+1} 来源: {d['source']}】"
            context_items.append(f"{prefix}\n{d['text']}")

        context = "\n\n---\n\n".join(context_items)

        # 任务 3.2：选择对应 Prompt 模板
        if is_alarm_query:
            prompt = _build_prompt_precise(query, context)
        else:
            prompt = _build_prompt_general(query, context)

        print(f"\n[LLM] 正在生成回答（使用 {OLLAMA_MODEL}）...")
        start = time.time()
        print("\n[Answer]:")

        stream = ollama.generate(
            model=OLLAMA_MODEL,
            prompt=prompt,
            stream=True,
        )

        for chunk in stream:
            print(chunk['response'], end='', flush=True)

        elapsed = time.time() - start
        print(f"\n\n[LLM] 生成完毕（耗时 {elapsed:.2f}秒）")
        return ""

    except Exception as e:
        return f"[ERROR] LLM 调用失败: {e}"

# ============ 主交互 ============
def main():
    print("\n" + "=" * 70)
    print("Industrial Equipment Maintenance Assistant")
    print("   FAISS + Hybrid Search + Qwen2.5 1.5B (No-Thinking)")
    print("=" * 70)

    index, chunks = load_index()
    if index is None:
        print("[ERROR] No index found.")
        return
    
    print(f"\n[OK] {index.ntotal} vectors loaded")
    model = SentenceTransformer(EMBEDDING_MODEL)
    retriever = CachedRetriever(model, index, chunks)

    print("\nSYSTEM READY. Ask anything or 'exit' to quit.\n")

    while True:
        try:
            query = input("Query: ").strip()
            if not query: continue
            if query.lower() in ['exit', 'quit']: break

            print("\n[Searching...]")
            results, q_time, hit = retriever.retrieve(query)

            if results:
                print(f"Found {len(results)} chunks in {q_time:.1f}ms. (Max Score: {results[0]['score']:.2f})")
                generate_answer_with_llm(query, results)
                print("-" * 70)
            else:
                print("[!] No matching documents.")

        except KeyboardInterrupt: break
        except Exception as e:
            import traceback
            print(f"[ERROR] {e}")
            traceback.print_exc()

if __name__ == "__main__":
    main()
