## 1. 报警码检测模块

- [x] 1.1 在 `rag_pipeline_final.py` 中新增 `detect_alarm_code(query: str) -> bool` 函数，使用正则 `[A-Za-z]{0,4}\d{3,}` 检测问题是否含工业报警码
- [x] 1.2 增加辅助关键词检测（报警、alarm、error、故障、排查），用于辅助判断，避免普通数字误触发
- [x] 1.3 编写简单的单元测试验证：`SV0401` → True，`800字` → False，`AL003报警` → True

## 2. 双 Prompt 模板实现

- [x] 2.1 将现有通用 Prompt 提取为独立常量 `PROMPT_GENERAL`，内容不变
- [x] 2.2 新增精准引用模式常量 `PROMPT_PRECISE`，要求 LLM 逐段翻译手册，禁止自由扩写
- [x] 2.3 在精准引用模式中，为每段参考资料前添加标注 `【技术手册原文 - 请逐段翻译，不要扩写】`

## 3. generate_answer_with_llm 逻辑更新

- [x] 3.1 修改 `generate_answer_with_llm(query, retrieved_docs)` 调用 `detect_alarm_code(query)` 判断模式
- [x] 3.2 根据检测结果选择对应 Prompt 模板组装上下文和 prompt
- [x] 3.3 在控制台输出中显示当前使用的模式（如 `🔍 精准引用模式` 或 `💬 通用问答模式`）

## 4. 验收测试

- [x] 4.1 用 `SV0401 报警具体如何排查？` 测试，验证回答包含“伺服放大器”或“Ready 信号”或“DRDY”相关术语，不出现通用套话
- [x] 4.2 用 `PP料有什么机械特性？` 测试，验证系统使用通用模式正常回答
- [x] 4.3 验证两种模式的切换在控制台输出中有明确显示
