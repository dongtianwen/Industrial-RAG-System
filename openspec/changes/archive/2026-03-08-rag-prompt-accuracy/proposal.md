## Why

当前 RAG 系统的 LLM 回答对工业故障码（如 FANUC SV0401）存在"通用化扩写"问题：系统能从发那科维修手册 PDF 检索到相关内容，但 1.5B 参数的 LLM 无法有效利用破碎的英文手册片段，导致答案变成充斥电气常规检查项目（检查线缆、检查软件版本等）的通用列表，而非手册中真实记录的故障原因（`*DRDY SIGNAL TURNED OFF` → 伺服放大器的 Ready 信号断开）。需要强化 Prompt 策略，使模型在处理工业报警码时"忠于原文而非自由发挥"。

## What Changes

- **改进 LLM Prompt 模板**：增加"高精度引用模式"约束——当检索内容来自技术手册时，要求模型直接翻译引用，不做自由扩写。
- **添加报警码识别逻辑**：在 Prompt 构建阶段检测问题是否含有报警码，若含有，则切换到"精准引用"模式，而非"综合推理"模式。
- **增加检索结果质量提示**：在上下文中增加标注（如"以下内容来自技术规范手册，请优先直接翻译而非推理"）引导 LLM 行为。

## Capabilities

### New Capabilities

- `alarm-code-prompt-mode`：报警码识别 + 高精度引用模式的 Prompt 构造能力，确保 LLM 对工业故障码使用"翻译手册原文"而非"通用推断"策略。

### Modified Capabilities

（无现有 spec-level 要求变更）

## Impact

- 修改文件：`d:\RAG\rag_pipeline_final.py`（`generate_answer_with_llm` 函数）
- 不影响索引结构（`chunks.pkl`, `index.faiss`）
- 不影响检索逻辑（`CachedRetriever.retrieve`）
- 不需要安装新依赖
