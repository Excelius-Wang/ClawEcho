import asyncio
import websockets
import json
import time
import random

# 配置
SERVER_URI = "ws://localhost:8765"
CLIENT_ID = "jarvis_voice_client_01"


async def listen_for_messages(websocket):
    """
    监听来自 OpenClaw (Bridge) 的消息。
    处理 TTS 播放和主动事件。
    """
    try:
        async for message in websocket:
            data = json.loads(message)
            msg_type = data.get("type")

            if msg_type == "audio_chunk":
                # 在真实应用中：将此流式传输到扬声器
                print(
                    f"[扬声器] 正在播放音频块... ({len(data.get('payload', ''))} 字节)"
                )

            elif msg_type == "text_response":
                print(f"[Jarvis] {data.get('text')}")

            elif msg_type == "proactive_event":
                print(f"\n[!!!] 主动提醒: {data.get('text')}")
                # 逻辑：检查用户是否正在说话。如果没有，播放音频。

    except websockets.exceptions.ConnectionClosed:
        print("连接已被服务器关闭。")


async def voice_input_simulation(websocket):
    """
    模拟 VAD 和用户语音。
    在真实应用中，这将读取麦克风 -> VAD -> STT。
    """
    print("正在模拟语音输入循环...")

    # 模拟用户等待，然后说话
    await asyncio.sleep(2)

    print("\n[用户] (正在说话...) '你好 Jarvis，有新邮件吗？'")
    await websocket.send(
        json.dumps(
            {
                "type": "text_input",  # 在真实应用中，这可能是 "audio_stream" 或最终的 STT 文本
                "text": "Hello Jarvis, is there any new mail?",
            }
        )
    )

    # 等待一会儿
    await asyncio.sleep(5)

    # 模拟打断
    print("\n[用户] (正在打断...) '停下，实际上查一下我的日历。'")
    await websocket.send(json.dumps({"type": "interrupt"}))

    await websocket.send(
        json.dumps({"type": "text_input", "text": "Check my calendar instead."})
    )

    # 保持连接以进行主动测试
    await asyncio.sleep(10)


async def main():
    print(f"正在连接到 {SERVER_URI}...")
    try:
        async with websockets.connect(SERVER_URI) as websocket:
            print("已连接到 OpenClaw Bridge。")

            # 并发运行监听器和输入循环
            listener_task = asyncio.create_task(listen_for_messages(websocket))
            input_task = asyncio.create_task(voice_input_simulation(websocket))

            await asyncio.gather(listener_task, input_task)

    except ConnectionRefusedError:
        print("无法连接。Bridge 服务器是否正在运行？")


if __name__ == "__main__":
    asyncio.run(main())
