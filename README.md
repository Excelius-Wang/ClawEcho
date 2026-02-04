# OpenClaw Voice Bridge (Jarvis Prototype)

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Node](https://img.shields.io/badge/node-%3E%3D16-green)
![Python](https://img.shields.io/badge/python-%3E%3D3.9-blue)
![OpenClaw](https://img.shields.io/badge/OpenClaw-Compatible-orange)

> A high-fidelity prototype demonstrating **Interruptible**, **Full-Duplex**, and **Proactive** voice interaction architecture for OpenClaw.

这是一个用于验证 OpenClaw 语音交互架构的原型项目。它展示了如何实现一个**可打断**、**全双工**、且支持**主动汇报**的语音助手系统，模拟了类似钢铁侠 Jarvis 的交互体验。

本项目通过 "Bridge Server" 充当网关，将本地语音客户端与 OpenClaw 的强大 AI 能力连接起来。

## 📖 目录

- [简介](#-introduction)
- [架构说明](#-architecture)
- [项目结构](#-project-structure)
- [快速开始](#-getting-started)
- [交互与调试](#-interaction--debugging)
- [路线图与待办](#-roadmap--todo)
- [贡献](#-contributing)

## 📖 Introduction

本项目将语音交互系统解耦为 "大脑" (Bridge Server) 和 "感官" (Voice Client) 两部分。

**核心验证能力：**
- **全双工 (Full-Duplex)**: 允许用户在助手说话时进行插话。
- **可打断 (Interruptible)**: 当检测到用户说话时，本地 VAD 会立即 Kill 掉 TTS 播放进程，实现毫秒级打断。
- **真实 AI 接入 (Real AI)**: 通过 CLI 桥接 OpenClaw Agent，支持调用 Kimi/OpenAI/Anthropic 等大模型进行对话。
- **多端同步 (Sync)**: 语音对话内容会自动投递到 OpenClaw WebChat，实现“语音输入，屏幕显示”。

## 🏗 Architecture

系统通过 WebSocket 进行双向通信，并通过 CLI Wrapper 与 OpenClaw 核心交互。

```mermaid
sequenceDiagram
    participant User
    participant Client as Voice Client (Python)
    participant Server as Bridge Server (Node.js)
    participant OpenClaw as OpenClaw Core (CLI)
    participant WebUI as WebChat UI

    User->>Client: 说话 ("帮我查下天气")
    Client->>Client: VAD 检测到人声 (防抖+过滤)
    Client->>Client: STT 语音转文本 (FunASR)
    Client->>Server: 发送 {type: "text_input", text: "..."}
    
    Server->>OpenClaw: spawn("openclaw agent ... --channel webchat")
    OpenClaw->>WebUI: 推送消息 (实时显示)
    OpenClaw-->>Server: 返回 JSON 格式回复
    
    Server->>Client: 发送 {type: "text_response", text: "..."}
    Client->>User: TTS 播放音频 (macOS Say)

    Note over User, Client: 打断机制 (Interruption)
    User->>Client: 说话 ("停下")
    Client->>Client: VAD 触发 -> Kill TTS Process
    Client->>Server: 发送 {type: "interrupt"}
```

## 📂 Project Structure

```bash
├── bridge_server/       # "大脑" - Node.js WebSocket 服务器
│   ├── server.js        # 入口文件 (WebSocket 网关)
│   ├── openclaw_client.js # OpenClaw CLI 封装 (队列管理 + JSON 解析)
│   └── package.json     # 依赖配置
├── voice_client/        # "感官" - Python 客户端
│   ├── client_mvp.py    # 纯逻辑模拟 (无需麦克风，用于调试协议)
│   ├── client_real.py   # 真实本地实现 (麦克风 + VAD + FunASR + TTS)
│   ├── client_pipecat.py# 云原生参考实现 (基于 Pipecat 框架)
│   └── requirements.txt # Python 依赖
└── README.md
```

## 🚀 Getting Started

### 环境要求
- **OpenClaw**: 必须已安装并配置 (`npm install -g openclaw`)。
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
*服务器将在 8765 端口启动。它会自动检测 OpenClaw 是否可用，不可用时会自动降级为 Mock 模式。*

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

## 🐛 Interaction & Debugging

### 如何查看对话历史？
由于我们集成了 `--channel webchat` 参数，您可以打开 OpenClaw 的 Web UI 查看实时对话：
1.  启动 OpenClaw Gateway (`openclaw gateway`).
2.  访问 `http://127.0.0.1:18789/`。
3.  点击右下角的 **WebChat** 图标。
4.  您通过麦克风说的话，以及 AI 的回复，都会实时出现在这里。

### 常见问题
- **401 Invalid Authentication**: 请检查 OpenClaw 的模型配置 (`openclaw models list`)，确保 API Key 有效。
- **检测太频繁**: 修改 `client_real.py` 中的 `VAD_MODE` 或 `MIN_TRIGGER_FRAMES` 参数。
- **EADDRINUSE**: 端口 8765 被占用，请先杀掉旧的 server 进程。

## 🔮 Roadmap & TODO

### 核心功能 (Core Features)
- [x] 基础 WebSocket 双向通信
- [x] **接入真实 OpenClaw**: 通过 CLI Wrapper 实现与 OpenClaw Agent 的对话。
- [x] **WebChat 同步**: 语音对话实时投递到 Web UI。
- [x] **请求队列**: 解决 CLI 并发锁导致的发送失败问题。
- [x] 客户端 VAD (静音检测) 优化 (防抖动)。
- [x] 打断机制 (VAD 触发时 Kill TTS 进程)。
- [ ] **唤醒词检测 (Wake Word)**: 增加 "Hey Jarvis" 本地唤醒 (使用 Porcupine 或 OpenWakeWord)。
- [ ] **二进制音频流**: 从 JSON 文本传输升级为二进制 PCM 流传输，降低延迟。

### 集成与扩展 (Integrations)
- [ ] **LLM 流式输出**: 目前 CLI 是一次性返回，未来可对接 OpenClaw 的 SSE 流式接口以降低首字延迟。
- [ ] **更强的 TTS**: 替换 `say` 命令，集成 EdgeTTS (免费/高质量) 或 ElevenLabs API。
- [ ] **主动事件 (Proactive)**: 恢复并完善主动事件推送逻辑 (目前已暂时禁用)。

### 工程化 (Engineering)
- [ ] **Docker 化**: 提供 `docker-compose.yml` 一键启动 Server 和 Client。
- [ ] **配置管理**: 将硬编码的端口、API Key 移至 `.env` 文件。
- [ ] **跨平台支持**: 适配 Windows/Linux 的 TTS 播放 (如使用 `pyttsx3` 或 `espeak`)。

## 🤝 Contributing

欢迎提交 Pull Request。对于重大变更，请先开 Issue 讨论。

## 📄 License

[MIT](LICENSE)
