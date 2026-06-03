<div align="center">

# 🎙️ VoiceCompanion

**轻量级 AI 语音交互伴侣引擎 | Lightweight AI Voice Interactive Companion Engine**

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Core-Zero%20Dependencies-orange.svg)]()
[![Cross Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)]()
[![Tests](https://img.shields.io/badge/Tests-108%20Passing-brightgreen.svg)]()

[English](#english) · [简体中文](#简体中文) · [繁體中文](#繁體中文)

</div>

---

## 简体中文

### 🎉 项目介绍

**VoiceCompanion** 是一款轻量级 AI 语音交互伴侣引擎，旨在为开发者提供一个**零核心依赖、模块化、可插拔**的语音交互解决方案。

**解决的用户痛点：**
- 🔴 现有语音交互方案依赖复杂，安装配置繁琐
- 🔴 不同 LLM/ASR/TTS 服务商之间切换困难
- 🔴 缺乏统一的语音交互管道抽象层
- 🔴 开源方案多为重型框架，不适合快速集成

**自研差异化亮点：**
- ✅ **零核心依赖** — 仅使用 Python 标准库即可运行，无需安装任何第三方包
- ✅ **多后端适配** — 一套代码无缝切换 OpenAI、Ollama、Gemini、Claude 等多种 LLM
- ✅ **模块化管道** — ASR → LLM → TTS 全链路可插拔，自由组合
- ✅ **内置 Web 面板** — 开箱即用的现代化 Web 控制面板，零前端依赖
- ✅ **智能记忆** — 自动摘要长对话，保留关键上下文信息
- ✅ **跨平台** — Windows、macOS、Linux 全平台兼容

**灵感来源：** 受 GitHub Trending 热门项目 Open-LLM-VTuber 的启发，VoiceCompanion 专注于提供更轻量、更灵活的语音交互引擎核心，让开发者可以快速集成到自己的项目中。

---

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🤖 **多 LLM 后端** | 支持 **OpenAI**（及兼容 API 如 DeepSeek、通义千问）、**Ollama**（本地推理）、**Google Gemini**、**Anthropic Claude** |
| 🎤 **多 ASR 引擎** | 支持 **Whisper API**、**浏览器 Web Speech API**、**音频文件识别** |
| 🔊 **多 TTS 引擎** | 支持 **OpenAI TTS**、**Edge TTS**（完全免费）、**浏览器 SpeechSynthesis** |
| 🧠 **智能记忆管理** | 对话记忆（Token 窗口滑动）+ 摘要记忆（自动压缩长对话） |
| 🌐 **Web 控制面板** | 内置 HTTP 服务器 + 现代化深色主题 UI，支持实时语音对话 |
| ⌨️ **完整 CLI** | `start`、`config`、`chat`、`status` 全功能命令行接口 |
| 📦 **零核心依赖** | 核心功能仅使用 Python 标准库，可选依赖按需安装 |
| 🔄 **流式输出** | 支持 LLM 流式响应，实时输出对话内容 |
| 🧪 **完善测试** | 108 个单元测试，覆盖所有核心模块 |

---

### 🚀 快速开始

#### 环境要求

- **Python 3.8+**（核心功能仅需标准库）
- **可选依赖**：`requests`（HTTP 请求优化）、`pyaudio`（麦克风录音优化）

#### 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/VoiceCompanion.git
cd VoiceCompanion

# 安装（开发模式）
pip install -e .

# 或安装可选依赖
pip install -e ".[all]"
```

#### 配置

```bash
# 复制配置模板
cp config.example.json config.json

# 编辑配置文件，填入你的 API 密钥
# 至少需要配置一个 LLM 提供商的 API Key
```

**最简配置示例**（使用 Ollama 本地 LLM + Edge 免费 TTS）：

```json
{
  "llm": {
    "provider": "ollama",
    "ollama": {
      "base_url": "http://localhost:11434",
      "model": "llama3"
    }
  },
  "tts": {
    "provider": "edge",
    "edge": {
      "voice": "zh-CN-XiaoxiaoNeural"
    }
  }
}
```

#### 启动

```bash
# 🌐 Web 模式（推荐）— 打开浏览器访问 http://localhost:8080
voicecompanion start --mode web --port 8080

# 💬 交互模式 — 终端内语音对话
voicecompanion start --mode interactive

# 📝 文本对话 — 快速测试
voicecompanion chat --text "你好，请介绍一下你自己"

# 🔍 状态检查 — 查看当前配置和组件状态
voicecompanion status

# ⚙️ 配置管理
voicecompanion config --show                    # 查看当前配置
voicecompanion config --set llm.provider openai  # 修改配置
```

---

### 📖 详细使用指南

#### LLM 配置

**OpenAI 及兼容 API**（支持 DeepSeek、通义千问等）：

```json
{
  "llm": {
    "provider": "openai",
    "openai": {
      "api_key": "sk-xxx",
      "model": "gpt-4o-mini",
      "base_url": "https://api.openai.com/v1"
    }
  }
}
```

**Ollama 本地推理**（完全免费，无需 API Key）：

```json
{
  "llm": {
    "provider": "ollama",
    "ollama": {
      "base_url": "http://localhost:11434",
      "model": "llama3"
    }
  }
}
```

**Google Gemini**：

```json
{
  "llm": {
    "provider": "gemini",
    "gemini": {
      "api_key": "your-gemini-key",
      "model": "gemini-pro"
    }
  }
}
```

**Anthropic Claude**：

```json
{
  "llm": {
    "provider": "claude",
    "claude": {
      "api_key": "sk-ant-xxx",
      "model": "claude-3-haiku-20240307"
    }
  }
}
```

#### TTS 配置

**Edge TTS**（推荐，完全免费，多种中文语音）：

```json
{
  "tts": {
    "provider": "edge",
    "edge": {
      "voice": "zh-CN-XiaoxiaoNeural",
      "rate": "+0%",
      "volume": "+0%"
    }
  }
}
```

可用中文语音：`zh-CN-XiaoxiaoNeural`（晓晓）、`zh-CN-YunxiNeural`（云希）、`zh-CN-YunjianNeural`（云健）等。

#### 自定义 System Prompt

```json
{
  "memory": {
    "system_prompt": "你是一个幽默风趣的AI伙伴，喜欢用轻松的语气回答问题，偶尔会讲冷笑话。"
  }
}
```

#### 记忆管理

```json
{
  "memory": {
    "max_tokens": 4000,
    "summary_threshold": 3000
  }
}
```

- `max_tokens`：对话记忆最大 Token 数（超出后自动裁剪旧消息）
- `summary_threshold`：触发自动摘要的 Token 阈值

---

### 💡 设计思路与迭代规划

**设计理念：**
- **极简核心**：核心引擎仅依赖 Python 标准库，确保在任何环境下都能运行
- **插件化架构**：ASR/LLM/TTS 均为可插拔模块，通过抽象基类定义统一接口
- **渐进增强**：基础功能零依赖可用，高级功能通过可选依赖按需启用

**技术选型原因：**
- Python 标准库 `http.server` 用于 Web 面板 — 零前端构建依赖
- JSON 配置文件 — 人类可读、易于版本管理
- 抽象基类模式 — 统一接口、便于扩展新后端

**后续迭代计划：**
- [ ] 🎨 添加更多 TTS 语音风格（情感、语速控制）
- [ ] 📡 支持 WebSocket 实时通信
- [ ] 🔌 插件系统（允许第三方扩展 ASR/LLM/TTS）
- [ ] 📊 对话分析与统计面板
- [ ] 🌍 多语言 System Prompt 模板库
- [ ] 📱 移动端适配优化

---

### 📦 打包与部署指南

#### 作为 Python 包使用

```bash
pip install git+https://github.com/gitstq/VoiceCompanion.git
```

#### 作为独立服务部署

```bash
# 克隆并安装
git clone https://github.com/gitstq/VoiceCompanion.git
cd VoiceCompanion
pip install -e .

# 使用 systemd（Linux）
# 创建 /etc/systemd/system/voicecompanion.service
# 然后 systemctl enable voicecompanion

# 使用 Docker
docker build -t voicecompanion .
docker run -p 8080:8080 -v ./config.json:/app/config.json voicecompanion
```

#### 兼容环境

| 环境 | 支持状态 |
|------|---------|
| Python 3.8+ | ✅ 完全支持 |
| Windows 10/11 | ✅ 完全支持 |
| macOS 12+ | ✅ 完全支持 |
| Linux (Ubuntu/Debian/CentOS) | ✅ 完全支持 |

---

### 🤝 贡献指南

我们欢迎任何形式的贡献！请遵循以下规范：

1. **Fork** 本仓库
2. 创建功能分支：`git checkout -b feat/your-feature`
3. 提交变更：`git commit -m "feat: 添加你的功能"`
4. 推送分支：`git push origin feat/your-feature`
5. 提交 **Pull Request**

**提交规范**（Angular Convention）：
- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具相关

**Issue 反馈**：请使用 [GitHub Issues](https://github.com/gitstq/VoiceCompanion/issues) 提交 Bug 报告或功能建议。

---

### 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源，可自由用于商业和个人项目。

---

## 繁體中文

### 🎉 專案介紹

**VoiceCompanion** 是一款輕量級 AI 語音互動伴侶引擎，旨在為開發者提供一個**零核心依賴、模組化、可插拔**的語音互動解決方案。

**解決的用戶痛點：**
- 🔴 現有語音互動方案依賴複雜，安裝配置繁瑣
- 🔴 不同 LLM/ASR/TTS 服務商之間切換困難
- 🔴 缺乏統一的語音互動管道抽象層
- 🔴 開源方案多為重型框架，不適合快速整合

**自研差異化亮點：**
- ✅ **零核心依賴** — 僅使用 Python 標準庫即可運行，無需安裝任何第三方套件
- ✅ **多後端適配** — 一套程式碼無縫切換 OpenAI、Ollama、Gemini、Claude 等多種 LLM
- ✅ **模組化管道** — ASR → LLM → TTS 全鏈路可插拔，自由組合
- ✅ **內建 Web 面板** — 開箱即用的現代化 Web 控制面板，零前端依賴
- ✅ **智慧記憶** — 自動摘要長對話，保留關鍵上下文資訊
- ✅ **跨平台** — Windows、macOS、Linux 全平台相容

**靈感來源：** 受 GitHub Trending 熱門專案 Open-LLM-VTuber 的啟發，VoiceCompanion 專注於提供更輕量、更靈活的語音互動引擎核心，讓開發者可以快速整合到自己的專案中。

---

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🤖 **多 LLM 後端** | 支援 **OpenAI**（及相容 API 如 DeepSeek、通義千問）、**Ollama**（本地推理）、**Google Gemini**、**Anthropic Claude** |
| 🎤 **多 ASR 引擎** | 支援 **Whisper API**、**瀏覽器 Web Speech API**、**音訊檔案辨識** |
| 🔊 **多 TTS 引擎** | 支援 **OpenAI TTS**、**Edge TTS**（完全免費）、**瀏覽器 SpeechSynthesis** |
| 🧠 **智慧記憶管理** | 對話記憶（Token 視窗滑動）+ 摘要記憶（自動壓縮長對話） |
| 🌐 **Web 控制面板** | 內建 HTTP 伺服器 + 現代化深色主題 UI，支援即時語音對話 |
| ⌨️ **完整 CLI** | `start`、`config`、`chat`、`status` 全功能命令列介面 |
| 📦 **零核心依賴** | 核心功能僅使用 Python 標準庫，可選依賴按需安裝 |
| 🔄 **串流輸出** | 支援 LLM 串流回應，即時輸出對話內容 |
| 🧪 **完善測試** | 108 個單元測試，覆蓋所有核心模組 |

---

### 🚀 快速開始

#### 環境要求

- **Python 3.8+**（核心功能僅需標準庫）
- **可選依賴**：`requests`（HTTP 請求最佳化）、`pyaudio`（麥克風錄音最佳化）

#### 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/VoiceCompanion.git
cd VoiceCompanion

# 安裝（開發模式）
pip install -e .

# 或安裝可選依賴
pip install -e ".[all]"
```

#### 配置

```bash
# 複製配置範本
cp config.example.json config.json

# 編輯配置檔案，填入你的 API 金鑰
# 至少需要配置一個 LLM 提供商的 API Key
```

**最簡配置範例**（使用 Ollama 本地 LLM + Edge 免費 TTS）：

```json
{
  "llm": {
    "provider": "ollama",
    "ollama": {
      "base_url": "http://localhost:11434",
      "model": "llama3"
    }
  },
  "tts": {
    "provider": "edge",
    "edge": {
      "voice": "zh-CN-XiaoxiaoNeural"
    }
  }
}
```

#### 啟動

```bash
# 🌐 Web 模式（推薦）— 開啟瀏覽器訪問 http://localhost:8080
voicecompanion start --mode web --port 8080

# 💬 互動模式 — 終端內語音對話
voicecompanion start --mode interactive

# 📝 文字對話 — 快速測試
voicecompanion chat --text "你好，請介紹一下你自己"

# 🔍 狀態檢查 — 查看當前配置和元件狀態
voicecompanion status

# ⚙️ 配置管理
voicecompanion config --show                    # 查看當前配置
voicecompanion config --set llm.provider openai  # 修改配置
```

---

### 📖 詳細使用指南

#### LLM 配置

**OpenAI 及相容 API**（支援 DeepSeek、通義千問等）：

```json
{
  "llm": {
    "provider": "openai",
    "openai": {
      "api_key": "sk-xxx",
      "model": "gpt-4o-mini",
      "base_url": "https://api.openai.com/v1"
    }
  }
}
```

**Ollama 本地推理**（完全免費，無需 API Key）：

```json
{
  "llm": {
    "provider": "ollama",
    "ollama": {
      "base_url": "http://localhost:11434",
      "model": "llama3"
    }
  }
}
```

**Google Gemini**：

```json
{
  "llm": {
    "provider": "gemini",
    "gemini": {
      "api_key": "your-gemini-key",
      "model": "gemini-pro"
    }
  }
}
```

**Anthropic Claude**：

```json
{
  "llm": {
    "provider": "claude",
    "claude": {
      "api_key": "sk-ant-xxx",
      "model": "claude-3-haiku-20240307"
    }
  }
}
```

#### TTS 配置

**Edge TTS**（推薦，完全免費，多種中文語音）：

```json
{
  "tts": {
    "provider": "edge",
    "edge": {
      "voice": "zh-CN-XiaoxiaoNeural",
      "rate": "+0%",
      "volume": "+0%"
    }
  }
}
```

可用中文語音：`zh-CN-XiaoxiaoNeural`（曉曉）、`zh-CN-YunxiNeural`（雲希）、`zh-CN-YunjianNeural`（雲健）等。

#### 自訂 System Prompt

```json
{
  "memory": {
    "system_prompt": "你是一個幽默風趣的AI夥伴，喜歡用輕鬆的語氣回答問題，偶爾會講冷笑話。"
  }
}
```

#### 記憶管理

```json
{
  "memory": {
    "max_tokens": 4000,
    "summary_threshold": 3000
  }
}
```

- `max_tokens`：對話記憶最大 Token 數（超出後自動裁剪舊訊息）
- `summary_threshold`：觸發自動摘要的 Token 閾值

---

### 💡 設計思路與迭代規劃

**設計理念：**
- **極簡核心**：核心引擎僅依賴 Python 標準庫，確保在任何環境下都能運行
- **外掛化架構**：ASR/LLM/TTS 均為可插拔模組，透過抽象基類定義統一介面
- **漸進增強**：基礎功能零依賴可用，高級功能透過可選依賴按需啟用

**技術選型原因：**
- Python 標準庫 `http.server` 用於 Web 面板 — 零前端建構依賴
- JSON 配置檔案 — 人類可讀、易於版本管理
- 抽象基類模式 — 統一介面、便於擴展新後端

**後續迭代計畫：**
- [ ] 🎨 新增更多 TTS 語音風格（情感、語速控制）
- [ ] 📡 支援 WebSocket 即時通訊
- [ ] 🔌 外掛系統（允許第三方擴展 ASR/LLM/TTS）
- [ ] 📊 對話分析與統計面板
- [ ] 🌍 多語言 System Prompt 範本庫
- [ ] 📱 行動裝置適配最佳化

---

### 📦 打包與部署指南

#### 作為 Python 套件使用

```bash
pip install git+https://github.com/gitstq/VoiceCompanion.git
```

#### 作為獨立服務部署

```bash
# 克隆並安裝
git clone https://github.com/gitstq/VoiceCompanion.git
cd VoiceCompanion
pip install -e .

# 使用 systemd（Linux）
# 建立 /etc/systemd/system/voicecompanion.service
# 然後 systemctl enable voicecompanion

# 使用 Docker
docker build -t voicecompanion .
docker run -p 8080:8080 -v ./config.json:/app/config.json voicecompanion
```

#### 相容環境

| 環境 | 支援狀態 |
|------|---------|
| Python 3.8+ | ✅ 完全支援 |
| Windows 10/11 | ✅ 完全支援 |
| macOS 12+ | ✅ 完全支援 |
| Linux (Ubuntu/Debian/CentOS) | ✅ 完全支援 |

---

### 🤝 貢獻指南

我們歡迎任何形式的貢獻！請遵循以下規範：

1. **Fork** 本倉庫
2. 建立功能分支：`git checkout -b feat/your-feature`
3. 提交變更：`git commit -m "feat: 新增你的功能"`
4. 推送分支：`git push origin feat/your-feature`
5. 提交 **Pull Request**

**提交規範**（Angular Convention）：
- `feat:` 新增功能
- `fix:` 修復問題
- `docs:` 文件更新
- `refactor:` 程式碼重構
- `test:` 測試相關
- `chore:` 建構/工具相關

**Issue 回饋**：請使用 [GitHub Issues](https://github.com/gitstq/VoiceCompanion/issues) 提交 Bug 回報或功能建議。

---

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源，可自由用於商業和個人專案。

---

## English

### 🎉 Project Introduction

**VoiceCompanion** is a lightweight AI voice interactive companion engine designed to provide developers with a **zero-core-dependency, modular, and pluggable** voice interaction solution.

**User Pain Points Solved:**
- 🔴 Existing voice interaction solutions have complex dependencies and cumbersome setup
- 🔴 Switching between different LLM/ASR/TTS providers is difficult
- 🔴 Lack of a unified abstraction layer for voice interaction pipelines
- 🔴 Most open-source solutions are heavyweight frameworks unsuitable for quick integration

**Differentiated Highlights:**
- ✅ **Zero Core Dependencies** — Runs with Python standard library only, no third-party packages needed
- ✅ **Multi-Backend Support** — Seamlessly switch between OpenAI, Ollama, Gemini, Claude and more
- ✅ **Modular Pipeline** — ASR → LLM → TTS fully pluggable, mix and match freely
- ✅ **Built-in Web Panel** — Ready-to-use modern web control panel with zero frontend dependencies
- ✅ **Smart Memory** — Auto-summarizes long conversations, retains key context
- ✅ **Cross-Platform** — Full compatibility with Windows, macOS, and Linux

**Inspiration:** Inspired by the trending GitHub project Open-LLM-VTuber, VoiceCompanion focuses on providing a lighter, more flexible voice interaction engine core that developers can quickly integrate into their own projects.

---

### ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🤖 **Multi-LLM Backend** | **OpenAI** (and compatible APIs like DeepSeek), **Ollama** (local inference), **Google Gemini**, **Anthropic Claude** |
| 🎤 **Multi-ASR Engine** | **Whisper API**, **Browser Web Speech API**, **Audio File Recognition** |
| 🔊 **Multi-TTS Engine** | **OpenAI TTS**, **Edge TTS** (completely free), **Browser SpeechSynthesis** |
| 🧠 **Smart Memory Management** | Conversation memory (token window sliding) + Summary memory (auto-compress long conversations) |
| 🌐 **Web Control Panel** | Built-in HTTP server + modern dark-themed UI with real-time voice chat |
| ⌨️ **Full-Featured CLI** | `start`, `config`, `chat`, `status` complete command-line interface |
| 📦 **Zero Core Dependencies** | Core features use only Python standard library, optional deps installed on demand |
| 🔄 **Streaming Output** | Supports LLM streaming responses for real-time output |
| 🧪 **Comprehensive Tests** | 108 unit tests covering all core modules |

---

### 🚀 Quick Start

#### Prerequisites

- **Python 3.8+** (core features require only the standard library)
- **Optional dependencies**: `requests` (optimized HTTP), `pyaudio` (optimized microphone recording)

#### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/VoiceCompanion.git
cd VoiceCompanion

# Install (development mode)
pip install -e .

# Or install with optional dependencies
pip install -e ".[all]"
```

#### Configuration

```bash
# Copy the config template
cp config.example.json config.json

# Edit the config file and fill in your API keys
# At minimum, configure one LLM provider's API Key
```

**Minimal Configuration** (using Ollama local LLM + Edge free TTS):

```json
{
  "llm": {
    "provider": "ollama",
    "ollama": {
      "base_url": "http://localhost:11434",
      "model": "llama3"
    }
  },
  "tts": {
    "provider": "edge",
    "edge": {
      "voice": "zh-CN-XiaoxiaoNeural"
    }
  }
}
```

#### Launch

```bash
# 🌐 Web mode (recommended) — Open browser at http://localhost:8080
voicecompanion start --mode web --port 8080

# 💬 Interactive mode — Voice chat in terminal
voicecompanion start --mode interactive

# 📝 Text chat — Quick test
voicecompanion chat --text "Hello, introduce yourself"

# 🔍 Status check — View current config and component status
voicecompanion status

# ⚙️ Config management
voicecompanion config --show                    # View current config
voicecompanion config --set llm.provider openai  # Update config
```

---

### 📖 Detailed Usage Guide

#### LLM Configuration

**OpenAI and Compatible APIs** (supports DeepSeek, etc.):

```json
{
  "llm": {
    "provider": "openai",
    "openai": {
      "api_key": "sk-xxx",
      "model": "gpt-4o-mini",
      "base_url": "https://api.openai.com/v1"
    }
  }
}
```

**Ollama Local Inference** (completely free, no API key needed):

```json
{
  "llm": {
    "provider": "ollama",
    "ollama": {
      "base_url": "http://localhost:11434",
      "model": "llama3"
    }
  }
}
```

**Google Gemini**:

```json
{
  "llm": {
    "provider": "gemini",
    "gemini": {
      "api_key": "your-gemini-key",
      "model": "gemini-pro"
    }
  }
}
```

**Anthropic Claude**:

```json
{
  "llm": {
    "provider": "claude",
    "claude": {
      "api_key": "sk-ant-xxx",
      "model": "claude-3-haiku-20240307"
    }
  }
}
```

#### TTS Configuration

**Edge TTS** (recommended, completely free, multiple voice options):

```json
{
  "tts": {
    "provider": "edge",
    "edge": {
      "voice": "zh-CN-XiaoxiaoNeural",
      "rate": "+0%",
      "volume": "+0%"
    }
  }
}
```

Available voices: `zh-CN-XiaoxiaoNeural`, `en-US-JennyNeural`, `ja-JP-NanamiNeural`, and many more across 400+ voices in 100+ languages.

#### Custom System Prompt

```json
{
  "memory": {
    "system_prompt": "You are a humorous and witty AI companion who enjoys answering questions in a lighthearted tone and occasionally tells dad jokes."
  }
}
```

#### Memory Management

```json
{
  "memory": {
    "max_tokens": 4000,
    "summary_threshold": 3000
  }
}
```

- `max_tokens`: Maximum token count for conversation memory (older messages are trimmed when exceeded)
- `summary_threshold`: Token threshold that triggers automatic summarization

---

### 💡 Design Philosophy & Roadmap

**Design Principles:**
- **Minimal Core**: Core engine depends only on Python standard library, ensuring it runs in any environment
- **Plugin Architecture**: ASR/LLM/TTS are all pluggable modules with unified interfaces defined through abstract base classes
- **Progressive Enhancement**: Basic features work with zero dependencies, advanced features enabled through optional dependencies

**Technology Choices:**
- Python standard library `http.server` for web panel — zero frontend build dependencies
- JSON configuration files — human-readable, easy to version control
- Abstract base class pattern — unified interface, easy to extend with new backends

**Roadmap:**
- [ ] 🎨 More TTS voice styles (emotion, speed control)
- [ ] 📡 WebSocket real-time communication
- [ ] 🔌 Plugin system (allow third-party ASR/LLM/TTS extensions)
- [ ] 📊 Conversation analytics dashboard
- [ ] 🌍 Multi-language System Prompt template library
- [ ] 📱 Mobile-responsive optimization

---

### 📦 Packaging & Deployment Guide

#### As a Python Package

```bash
pip install git+https://github.com/gitstq/VoiceCompanion.git
```

#### As a Standalone Service

```bash
# Clone and install
git clone https://github.com/gitstq/VoiceCompanion.git
cd VoiceCompanion
pip install -e .

# Using systemd (Linux)
# Create /etc/systemd/system/voicecompanion.service
# Then systemctl enable voicecompanion

# Using Docker
docker build -t voicecompanion .
docker run -p 8080:8080 -v ./config.json:/app/config.json voicecompanion
```

#### Compatible Environments

| Environment | Status |
|-------------|--------|
| Python 3.8+ | ✅ Fully Supported |
| Windows 10/11 | ✅ Fully Supported |
| macOS 12+ | ✅ Fully Supported |
| Linux (Ubuntu/Debian/CentOS) | ✅ Fully Supported |

---

### 🤝 Contributing

We welcome contributions of all forms! Please follow these guidelines:

1. **Fork** this repository
2. Create a feature branch: `git checkout -b feat/your-feature`
3. Commit your changes: `git commit -m "feat: add your feature"`
4. Push the branch: `git push origin feat/your-feature`
5. Submit a **Pull Request**

**Commit Convention** (Angular Convention):
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation update
- `refactor:` Code refactoring
- `test:` Test-related
- `chore:` Build/tooling

**Issue Reporting**: Please use [GitHub Issues](https://github.com/gitstq/VoiceCompanion/issues) to submit bug reports or feature requests.

---

### 📄 License

This project is licensed under the [MIT License](LICENSE) and is free for both commercial and personal use.

---

<div align="center">

**Made with ❤️ by [gitstq](https://github.com/gitstq)**

⭐ If you find this project helpful, please give it a star!

</div>
