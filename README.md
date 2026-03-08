# 工业设备维修 AI 助手 - RAG 系统

基于 FAISS + BGE 嵌入模型的智能检索系统，支持纯检索模式和完整 RAG 模式（含 LLM）。

---

## 🚀 快速开始

### 启动系统

**双击 `start_menu.bat`** 或运行：

```bash
python launcher.py
```

### 选择模式

启动后会看到菜单：

```
[1] 纯检索模式 (推荐 - 超快)
    ⚡ 响应时间: ~88ms
    📚 直接显示相关文档片段

[2] 完整 RAG 模式 (含 LLM)
    ⏱️  响应时间: 1-3 分钟
    🤖 AI 生成完整答案

[3] 查看系统信息

[0] 退出
```

---

## 📁 目录结构

```
d:\RAG\
├── launcher.py                 # 统一启动器 ⭐
├── start_menu.bat              # 快速启动
├── rag_pipeline_retrieval_only.py   # 纯检索版本（快速）
├── rag_pipeline_final.py       # 完整 RAG 版本（含 LLM）
├── build_index.py              # 索引构建工具
├── backup_index.py             # 备份工具 ⭐
├── backup.bat                  # 快速备份
├── faiss_index/                # 向量索引目录
│   ├── index.faiss            # FAISS 索引
│   └── chunks.pkl             # 文档块（包含文本）
├── backups/                    # 备份目录（自动创建）
├── documents/                  # 临时文档存放（构建索引用）
│   ├── README.md              # 添加文档说明
│   └── example.txt            # 示例文件
├── LAUNCHER_GUIDE.md           # 启动器使用指南
├── USER_GUIDE.md               # 系统使用指南
├── RECOVERY_GUIDE.md           # 恢复与重建指南
└── README.md                   # 本文件
```

---

## 📚 使用指南

### 日常使用

1. **启动系统**：双击 `start_menu.bat`
2. **选择模式**：推荐使用 `[1]` 纯检索模式（超快）
3. **输入查询**：例如 "注塑机压力异常"
4. **查看结果**：系统会显示相关文档片段

### 添加新文档

**⚠️ 重要：添加新文档前请先备份！**

```bash
# 1. 创建备份
python backup_index.py create

# 2. 将新文档复制到 documents/ 目录

# 3. 构建索引
python build_index.py

# 4. 再次备份
python backup_index.py create

# 5. （可选）删除 documents/ 中的临时文档
```

### 备份管理

**查看所有备份：**
```bash
python backup_index.py list
```

**恢复备份：**
```bash
# 恢复最新的备份
python backup_index.py restore

# 恢复特定备份
python backup_index.py restore index_backup_20260308_120000
```

---

## 🎯 模式说明

### 模式 1：纯检索（推荐）

**优点：**
- ⚡ 极快响应（~88ms）
- 💾 低内存占用
- 🎯 直接显示原文
- ✅ 带缓存功能（重复查询更快）

**适用场景：**
- 快速查找资料
- 查看原文内容
- 频繁查询

**示例输出：**
```
Query: 注塑机压力异常

[检索结果 - 耗时 88ms]
相似度: 0.8234 | 来源: injection_manual.txt
---
注塑机压力异常的处理方法：
1. 检查液压系统压力表读数
2. 确认压力调节阀门是否正常
...
```

### 模式 2：完整 RAG

**优点：**
- 🤖 AI 生成完整答案
- 📝 综合多个文档片段
- 💡 答案更易理解

**缺点：**
- ⏱️ 首次查询需要 1-3 分钟（模型预热）
- 🐌 后续查询仍需 30-60 秒
- 💻 需要 Ollama 服务运行

**适用场景：**
- 需要详细解答
- 非紧急查询
- 想要 AI 生成的综合答案

---

## ⚙️ 技术细节

### 系统配置

- **向量数据库**: FAISS (CPU 版本)
- **嵌入模型**: BGE-small-zh-v1.5 (512 维)
- **LLM 模型**: qwen3.5:0.8b (通过 Ollama)
- **分块大小**: 500 字符
- **块重叠**: 80 字符

### 性能指标

| 指标 | 数值 |
|------|------|
| 向量数量 | 8 (当前) |
| 索引大小 | ~17 KB |
| 检索延迟 | 40-88 ms |
| 缓存加速 | 5.14x |

---

## 🛡️ 备份策略

**为什么需要备份？**
- ❌ `build_index.py` 会覆盖整个索引，无法撤销
- ❌ 原始文档删除后无法恢复
- ✅ 备份是唯一的安全保障

**推荐备份频率：**
- ✅ 每次添加新文档后
- ✅ 每天至少一次
- ✅ 修改系统配置前

**备份位置：**
```
本地备份：d:\RAG\backups\
外部备份：USB 驱动器、外接硬盘
云端备份：OneDrive, Google Drive
```

---

## ⚠️ 重要提示

### DO（推荐做法）
- ✅ 定期运行 `python backup_index.py create`
- ✅ 删除 documents/ 前确认索引已构建
- ✅ 保留多个备份（至少 3 个）
- ✅ 将 backups/ 复制到外部存储

### DON'T（避免做法）
- ❌ 在没有备份的情况下运行 `build_index.py`
- ❌ 删除 documents/ 前未验证索引
- ❌ 删除所有备份（保留至少一个）
- ❌ 覆盖 faiss_index/ 而不备份

---

## 📖 相关文档

- **[LAUNCHER_GUIDE.md](LAUNCHER_GUIDE.md)** - 启动器详细使用指南
- **[USER_GUIDE.md](USER_GUIDE.md)** - 系统使用指南
- **[documents/README.md](documents/README.md)** - 添加新文档指南
- **[RECOVERY_GUIDE.md](RECOVERY_GUIDE.md)** - 数据恢复与重建指南

---

## 🐛 故障排查

### 问题：系统无法启动

**检查：**
```bash
# 1. 确认索引存在
ls faiss_index/

# 2. 验证索引完整性
python -c "import pickle; print(len(pickle.load(open('faiss_index/chunks.pkl', 'rb'))))"

# 3. 检查模型
python -c "from sentence_transformers import SentenceTransformer; print(SentenceTransformer('BAAI/bge-small-zh-v1.5'))"
```

### 问题：查询结果为空

**可能原因：**
1. 索引损坏 → 重新构建
2. 查询不相关 → 尝试其他查询
3. 文档格式错误 → 检查原始文档

### 问题：索引构建失败

**检查：**
1. documents/ 目录是否存在
2. 文件格式是否正确（.txt, .md, .csv, .json）
3. 文件编码是否为 UTF-8
4. 磁盘空间是否充足

---

## 🔄 从头重建

如果需要完全重建系统：

```bash
# 1. 收集原始文档
# 将所有文档复制到 documents/ 目录

# 2. 构建索引
python build_index.py

# 3. 验证
python -c "import pickle; chunks = pickle.load(open('faiss_index/chunks.pkl', 'rb')); print(f'Total chunks: {len(chunks)}')"

# 4. 测试
python launcher.py
# 选择 [1] 纯检索模式，测试查询

# 5. 备份
python backup_index.py create

# 6. （可选）清理 documents/
rm documents/*.txt
```

---

## 📊 系统状态

```
当前索引：8 个文档
索引大小：17 KB
最后更新：2026-03-08
备份数量：1 个
```

---

## 💡 最佳实践

1. **日常使用**
   - 使用纯检索模式（快速）
   - 定期创建备份
   - 保留多个备份版本

2. **添加文档**
   - 先备份 → 再构建 → 再备份
   - 验证索引完整性
   - 测试查询功能

3. **长期维护**
   - 定期清理旧备份（保留最近 10 个）
   - 将备份复制到外部存储
   - 记录文档来源和版本

---

## 📞 支持

如果遇到问题：

1. 查看相关文档：[RECOVERY_GUIDE.md](RECOVERY_GUIDE.md)
2. 检查系统日志和错误信息
3. 验证索引完整性
4. 尝试从备份恢复

---

**记住：数据无价，备份第一！** ⭐
