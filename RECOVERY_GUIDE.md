# 数据恢复与重建指南

## ⚠️ 当前状态

```
状态：数据已丢失
原因：faiss_index 被覆盖
备份：无
影响：27,429 个工业设备维修文档
```

---

## 🔧 恢复方案

### 方案 1：从备份恢复（如果有）

如果你在任何地方有备份（外部硬盘、云存储、其他电脑）：

```bash
# 1. 将备份文件复制到 RAG 目录
cp /path/to/backup/* d:\RAG\faiss_index\

# 2. 验证
python -c "import pickle; print(len(pickle.load(open('faiss_index/chunks.pkl', 'rb'))))"
```

### 方案 2：重新构建索引（需要原始文档）

如果你还有原始文档：

#### 步骤 1：收集原始文档
```
1. 将所有原始文档复制到 documents/ 目录
2. 支持的格式：.txt, .md, .csv, .json
3. 其他格式需要先转换为文本
```

#### 步骤 2：构建索引
```bash
python build_index.py
```

#### 步骤 3：验证
```bash
# 启动系统
start_menu.bat

# 测试查询
Query: 注塑机压力异常
```

### 方案 3：从公共数据集获取

如果原始文档来自公开数据集：

1. **重新下载数据集**
   - 检查浏览器历史记录
   - 查看下载记录
   - 搜索原始来源

2. **寻找替代数据集**
   - GitHub 工业文档
   - 开源技术手册
   - 学术数据集

---

## 🛡️ 预防措施（未来）

### 自动备份系统

我已经创建了自动备份工具：

```bash
# 创建备份
python backup_index.py create

# 或双击
backup.bat
```

### 定期备份计划

**推荐：每次修改索引后都备份**

```
1. 添加新文档
2. 运行 python build_index.py
3. 立即运行 python backup_index.py create
4. （可选）将 backups/ 目录复制到外部存储
```

### 备份位置

**建议多层备份：**

```
本地备份：d:\RAG\backups\
外部备份：D:\Backup\RAG\ 或 USB 驱动器
云端备份：OneDrive, Google Drive, Dropbox
```

### 备份管理

**查看所有备份：**
```bash
python backup_index.py list
```

**从备份恢复：**
```bash
# 恢复最新的备份
python backup_index.py restore

# 恢复特定备份
python backup_index.py restore index_backup_20260308_120000
```

---

## 📊 重建检查清单

如果你需要重建索引，请按以下步骤操作：

### ✅ 准备阶段

- [ ] 收集原始文档（txt, md, csv, json）
- [ ] 确认文档总数量
- [ ] 估算磁盘空间（约 2-3 倍文档大小）
- [ ] 关闭其他程序（释放内存）

### ✅ 构建阶段

- [ ] 将文档放入 documents/ 目录
- [ ] 运行 `python build_index.py`
- [ ] 等待完成（可能需要 10-30 分钟）
- [ ] 验证输出（检查 chunks 数量）

### ✅ 验证阶段

- [ ] 运行 `start_menu.bat`
- [ ] 测试查询功能
- [ ] 验证结果准确性
- [ ] 创建备份 `python backup_index.py create`

### ✅ 清理阶段

- [ ] （可选）删除 documents/ 中的原始文档
- [ ] （可选）清理临时文件
- [ ] 确认系统正常运行

---

## 🎯 快速重建脚本

如果你想快速重建，可以创建以下批处理文件：

**rebuild_all.bat**
```batch
@echo off
echo ========================================
echo RAG System Rebuild
echo ========================================
echo.

echo [Step 1] Build index from documents/
python build_index.py

if errorlevel 1 (
    echo [ERROR] Build failed!
    pause
    exit /b 1
)

echo.
echo [Step 2] Create backup
python backup_index.py create

echo.
echo ========================================
echo [SUCCESS] System rebuilt successfully!
echo ========================================
echo.
echo You can now start the system with:
echo   start_menu.bat
echo.
pause
```

---

## 📝 技术细节

### 索引文件说明

```
faiss_index/
├── index.faiss    # FAISS 向量索引（搜索用）
└── chunks.pkl     # 文档块（包含完整文本）
```

**重要：**
- `index.faiss` 存储向量（用于相似度搜索）
- `chunks.pkl` 存储文档文本（用于显示结果）
- **两者缺一不可**

### 构建参数

当前配置（可在 `build_index.py` 中修改）：

```python
CHUNK_SIZE = 500        # 每块 500 字符
CHUNK_OVERLAP = 80      # 块之间重叠 80 字符
EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"  # 中文嵌入模型
```

---

## ❓ 常见问题

### Q: 为什么需要备份？
A: 因为 `build_index.py` 会覆盖整个索引，没有撤销功能。

### Q: 备份会占用多少空间？
A: 每个备份约等于索引大小（例如：66 MB 索引 = 66 MB 备份）。

### Q: 应该多久备份一次？
A:
- **最少**：每次添加新文档后
- **推荐**：每天一次
- **最佳**：每次修改索引后立即备份

### Q: 可以增量添加文档吗？
A: 当前版本不支持。需要重新构建整个索引。

### Q: 如何自动备份？
A: 可以创建 Windows 定时任务或使用第三方备份软件。

---

## 📞 需要帮助？

如果遇到问题：

1. **查看错误日志**：检查 `build_index.py` 的输出
2. **验证文档格式**：确保是 .txt, .md, .csv, 或 .json
3. **检查磁盘空间**：至少需要索引大小 3 倍的空闲空间
4. **重启系统**：关闭所有程序，重新构建

---

## 总结

**教训：**
- ❌ 永远在没有备份的情况下运行 `build_index.py`
- ✅ 每次构建索引后立即备份
- ✅ 保留多个备份（至少保留最近 3 个）

**下一步：**
1. 收集原始文档
2. 运行 `python build_index.py`
3. 立即运行 `python backup_index.py create`
4. 测试系统功能

**记住：数据备份是预防数据丢失的唯一方法！**
