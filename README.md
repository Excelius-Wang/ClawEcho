# OpenClaw Voice Bridge (Jarvis Prototype)

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Node](https://img.shields.io/badge/node-%3E%3D16-green)
![Python](https://img.shields.io/badge/python-%3E%3D3.9-blue)

> A high-fidelity prototype demonstrating **Interruptible**, **Full-Duplex**, and **Proactive** voice interaction architecture for OpenClaw.

这是一个用于验证 OpenClaw 语音交互架构的原型项目。它展示了如何实现一个**可打断**、**全双工**、且支持**主动汇报**的语音助手系统，模拟了类似钢铁侠 Jarvis 的交互体验。

## 📖 目录

- [简介](#-introduction)
- [架构说明](#-architecture)
- [项目结构](#-project-structure)
- [快速开始](#-getting-started)
- [路线图与待办](#-roadmap--todo)
- [贡献](#-contributing)

## 📖 Introduction

本项目将语音交互系统解耦为 "大脑" (Bridge Server) 和 "感官" (Voice Client) 两部分。

**核心验证能力：**
- **全双工 (Full-Duplex)**: 允许用户在助手说话时进行插话。
- **可打断 (Interruptible)**: 当检测到用户说话时，立即停止当前的 TTS 播报。
- **主动交互 (Proactive Events)**: 服务器可以异步推送通知（如“收到新邮件”），而无需等待用户唤醒。

## 🏗 Architecture

系统通过 WebSocket 进行双向通信。

```mermaid
sequenceDiagram
    participant User
    participant Client as Voice Client (Ear/Mouth)
    participant Server as Bridge Server (Brain)

    User->>Client: 说话 ("现在几点了？")
    Client->>Client: VAD 检测到人声
    Client->>Server: 发送文本/音频流
    Server->>Server: 处理意图 (Mock Logic)
    Server->>Client: 流式返回响应 ("现在是下午 3 点...")
    Client->>User: 播放音频
    
    Note over Server, Client: 主动事件 (Proactive)
    Server->>Client: 推送通知 ("收到 Pepper 的邮件")
    Client->>User: 播放提示音 ("您有一封新邮件")

    Note over User, Client: 打断机制 (Interruption)
    User->>Client: 说话 ("停下，我知道了")
    Client->>Client: VAD 检测到人声
    Client->>Client: 立即 Kill 播放进程
    Client->>Server: 发送 {type: "interrupt"} 指令
    Server-->>Client: 停止生成后续内容
```

## 📂 Project Structure

```bash
├── bridge_server/       # "大脑" - Node.js WebSocket 服务器
│   ├── server.js        # 入口文件
│   └── package.json     # 依赖配置
├── voice_client/        # "感官" - Python 客户端
│   ├── client_mvp.py    # 纯逻辑模拟 (无需麦克风，用于调试协议)
│   ├── client_real.py   # 真实本地实现 (麦克风 + 扬声器 + FunASR + macOS Say)
│   ├── client_pipecat.py# 云原生参考实现 (基于 Pipecat 框架接入 Deepgram/ElevenLabs)
│   └── requirements.txt # Python 依赖
└── README.md
```

## 🚀 Getting Started

### 环境要求
- **Node.js**: v16+
- **Python**: v3.9+
- **系统库** (仅 `client_real.py` 需要):
  - macOS: `brew install portaudio` (用于 sounddevice)
  - Linux: `sudo apt-get install libportaudio2`

### 1. 启动 Bridge Server (大脑)

```bash
cd bridge_server
npm install
node server.js
```
*服务器将在 8765 端口启动，并每隔 15 秒模拟发送一条“主动邮件提醒”。*

### 2. 启动 Voice Client (听觉终端)

请根据需求选择以下客户端之一：

#### 选项 A: 逻辑模拟 (MVP)
最适合在没有硬件环境的情况下测试 WebSocket 协议和状态机逻辑。
```bash
cd voice_client
pip install -r requirements.txt
python3 client_mvp.py
```

#### 选项 B: 真实交互 (Local Real)
使用本地麦克风和扬声器。
*   **STT**: 使用阿里达摩院 FunASR (首次运行会自动下载模型，约 1GB+)。
*   **TTS**: 使用 macOS 内置 `say` 命令 (仅限 macOS)。
```bash
cd voice_client
# 确保已安装依赖
python3 client_real.py
```

## 🔮 Roadmap & TODO

### 核心功能 (Core Features)
- [x] 基础 WebSocket 双向通信
- [x] 模拟 "大脑" 逻辑 (时间/天气查询)
- [x] 主动事件模拟 (Proactive Event Simulation)
- [x] 客户端 VAD (静音检测) 集成
- [x] 打断机制 (VAD 触发时 Kill TTS 进程)
- [ ] **唤醒词检测 (Wake Word)**: 增加 "Hey Jarvis" 本地唤醒 (使用 Porcupine 或 OpenWakeWord)。
- [ ] **二进制音频流**: 从 JSON 文本传输升级为二进制 PCM 流传输，降低延迟。

### 集成与扩展 (Integrations)
- [ ] **接入真实 OpenClaw**: 将 `bridge_server` 替换为真实的 OpenClaw Channel Plugin。
- [ ] **LLM 集成**: 接入 OpenAI/Anthropic API 替代硬编码的 `if-else` 逻辑。
- [ ] **更强的 TTS**: 替换 `say` 命令，集成 EdgeTTS (免费/高质量) 或 ElevenLabs API。
- [ ] **流式 STT**: 支持流式语音识别 (Whisper Streaming 或 Deepgram)，提升响应速度。

### 工程化 (Engineering)
- [ ] **Docker 化**: 提供 `docker-compose.yml` 一键启动 Server 和 Client。
- [ ] **配置管理**: 将硬编码的端口、API Key 移至 `.env` 文件。
- [ ] **跨平台支持**: 适配 Windows/Linux 的 TTS 播放 (如使用 `pyttsx3` 或 `espeak`)。

## 🤝 Contributing

欢迎提交 Pull Request。对于重大变更，请先开 Issue 讨论。

## 📄 License

[MIT](LICENSE)
