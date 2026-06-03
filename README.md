# VoiceCompanion

轻量级AI语音交互伴侣引擎。

## 特性

- 多LLM后端：OpenAI、Ollama、Gemini、Claude
- 多ASR引擎：Whisper、浏览器Web Speech API、文件识别
- 多TTS引擎：OpenAI TTS、Edge TTS（免费）、浏览器TTS
- 零核心依赖（仅Python标准库）
- 模块化管道设计
- 内置Web控制面板
- 对话记忆管理（自动摘要）

## 快速开始

```bash
# 安装
pip install -e .

# 启动Web模式
voicecompanion start --mode web --port 8080

# 启动交互模式
voicecompanion start --mode interactive

# 文本对话
voicecompanion chat --text "你好"

# 查看状态
voicecompanion status

# 配置管理
voicecompanion config --show
voicecompanion config --set llm.provider openai
```

## 配置

复制 `config.example.json` 为 `config.json` 并填写API密钥。

## 许可证

MIT License
