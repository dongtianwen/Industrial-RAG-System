from langchain.vectorstores import Chroma
from langchain.embeddings import HuggingFaceEmbeddings
import ollama
import os

PERSIST_DIR = "./db/chroma"
embedding = HuggingFaceEmbeddings(model_name="BAAI/bge-small-zh-v1.5")
db = Chroma(persist_directory=PERSIST_DIR, embedding_function=embedding)

def get_context(query, k=4):
    res = db.similarity_search(query, k=k)
    return "\n\n".join([f"来源: {m.metadata['source']}\n{m.page_content}" for m in res])

def ask_llm(query):
    ctx = get_context(query, k=4)
    prompt = f"""你是工业设备专家，下面是检索到的参考资料，请基于资料并结合工程常识回答用户问题。若资料不足，请表明不确定并给出排查建议。

参考资料：
{ctx}

问题：{query}"""

    resp = ollama.chat(model="qwen3.5:0.8b", messages=[{"role":"user", "content": prompt}])
    return resp["message"]["content"]

if __name__ == "__main__":
    q = "机床报警 E103 是什么意思？如何排查？"
    print(ask_llm(q))
