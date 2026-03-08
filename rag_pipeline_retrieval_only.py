"""
工业设备维修 AI 助手 - 纯检索版本（无 LLM）
跳过 Ollama LLM，直接显示检索到的文档片段
适用于：LLM 服务不可用或只需要查看检索结果
"""
import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
import csv
import json
import pickle
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from typing import List, Dict

# ============ 配置 ============
DATA_DIR = r"d:\RAG\industrial_dataset"
INDEX_DIR = r"d:\RAG\faiss_index"
EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 80
TOP_K = 3  # 显示更多结果


# ============ 缓存管理器 ============
class CacheManager:
    """查询缓存管理器"""
    def __init__(self):
        self.cache_hits = 0
        self.cache_misses = 0
        self.total_queries = 0

    def record_hit(self):
        self.cache_hits += 1

    def record_miss(self):
        self.cache_misses += 1

    def get_stats(self) -> Dict:
        self.total_queries = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / self.total_queries * 100) if self.total_queries > 0 else 0
        return {
            "total_queries": self.total_queries,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "hit_rate": hit_rate
        }

    def print_stats(self):
        stats = self.get_stats()
        print("\n" + "=" * 60)
        print("CACHE STATISTICS")
        print("=" * 60)
        print(f"Total queries:    {stats['total_queries']}")
        print(f"Cache hits:       {stats['cache_hits']} ({stats['hit_rate']:.1f}%)")
        print(f"Cache misses:     {stats['cache_misses']}")
        print("=" * 60 + "\n")


cache_manager = CacheManager()


# ============ 文档加载 ============
def load_index():
    """从本地加载已有的 FAISS 索引"""
    index_path = os.path.join(INDEX_DIR, "index.faiss")
    chunks_path = os.path.join(INDEX_DIR, "chunks.pkl")
    if os.path.exists(index_path) and os.path.exists(chunks_path):
        index = faiss.read_index(index_path)
        with open(chunks_path, 'rb') as f:
            chunks = pickle.load(f)
        return index, chunks
    return None, None


# ============ 带缓存的检索 ============
class CachedRetriever:
    """带 LRU 缓存的检索器"""

    def __init__(self, model, index, chunks, cache_size=256):
        self.model = model
        self.index = index
        self.chunks = chunks
        self.cache_size = cache_size
        self._encode_cache = {}

    def _query_to_hash(self, query: str) -> str:
        import hashlib
        return hashlib.md5(query.encode('utf-8')).hexdigest()

    def get_embedding(self, query: str) -> np.ndarray:
        """获取查询的 embedding，带 LRU 缓存"""
        query_hash = self._query_to_hash(query)

        # 检查缓存
        if query_hash in self._encode_cache:
            cache_manager.record_hit()
            return self._encode_cache[query_hash], True

        # 计算新 embedding
        import time
        start = time.time()
        embedding = self.model.encode([query], normalize_embeddings=True)
        embedding = np.array(embedding, dtype='float32')

        # 更新缓存（LRU 策略）
        if len(self._encode_cache) >= self.cache_size:
            oldest_key = next(iter(self._encode_cache))
            del self._encode_cache[oldest_key]

        self._encode_cache[query_hash] = embedding
        cache_manager.record_miss()
        return embedding, False

    def retrieve(self, query: str, top_k=TOP_K) -> List[Dict]:
        """检索相关文档"""
        import time
        start = time.time()

        # 获取 embedding
        query_vec, is_cached = self.get_embedding(query)
        query_vec = np.array(query_vec, dtype='float32')

        # FAISS 搜索
        scores, indices = self.index.search(query_vec, top_k)

        # 组装结果
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.chunks):
                results.append({
                    "text": self.chunks[idx]["text"],
                    "source": self.chunks[idx]["source"],
                    "score": float(scores[0][i])
                })

        elapsed = (time.time() - start) * 1000
        return results, elapsed, is_cached


def format_results(results: List[Dict], query_time: float, is_cached: bool):
    """格式化检索结果"""
    print(f"\n{'=' * 70}")
    print(f"RETRIEVAL RESULTS (Time: {query_time:.1f}ms | Cache: {'HIT' if is_cached else 'MISS'})")
    print(f"{'=' * 70}\n")

    for i, result in enumerate(results, 1):
        print(f"[Result {i}] Score: {result['score']:.3f}")
        print(f"Source: {result['source']}")
        print(f"{'─' * 70}")
        # 显示文本片段（限制长度）
        text = result['text']
        if len(text) > 300:
            text = text[:300] + "..."
        print(f"{text}\n")

    print(f"{'=' * 70}\n")


# ============ 主程序 ============
def main():
    print("\n" + "=" * 70)
    print("Industrial Equipment Maintenance Assistant (Retrieval Only)")
    print("   FAISS + BGE Embedding + Cache | No LLM Required")
    print("=" * 70)

    # 加载索引
    print("\n[Loading index...]")
    index, chunks = load_index()
    if index is None:
        print("[ERROR] No cached index found. Please run rag_pipeline.py first.")
        return
    print(f"  [OK] {index.ntotal} vectors loaded")

    # 加载模型
    print("\n[Loading embedding model...]")
    model = SentenceTransformer(EMBEDDING_MODEL)
    print(f"  [OK] Model ready")

    # 创建检索器
    retriever = CachedRetriever(model, index, chunks, cache_size=256)

    # 启动交互
    print("\n" + "=" * 70)
    print("SYSTEM READY (Retrieval Only Mode)")
    print("Commands: 'stats' - show cache stats | 'exit' - quit")
    print("=" * 70 + "\n")

    example_queries = [
        "注塑机压力异常",
        "FANUC报警代码",
        "塑料材料特性",
        "注射工艺参数"
    ]

    print("Example queries you can try:")
    for q in example_queries:
        print(f"  - {q}")
    print("\n")

    while True:
        try:
            query = input("Query: ").strip()

            if query.lower() in ['exit', 'quit', 'q']:
                print("\n[BYE] Goodbye!")
                cache_manager.print_stats()
                break

            if query.lower() == 'stats':
                cache_manager.print_stats()
                continue

            if not query:
                continue

            # 检索
            print("\n[Searching...]")
            results, query_time, is_cached = retriever.retrieve(query, top_k=TOP_K)

            if results:
                format_results(results, query_time, is_cached)
            else:
                print("[ERROR] No results found")

        except KeyboardInterrupt:
            print("\n\n[INTERRUPTED] Bye!")
            cache_manager.print_stats()
            break
        except Exception as e:
            print(f"\n[ERROR] {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
