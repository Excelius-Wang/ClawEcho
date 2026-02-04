import asyncio
import websockets
import json
import sounddevice as sd
import numpy as np
import webrtcvad
import subprocess
import threading
import queue
import time
import sys
import os
from funasr import AutoModel

# 配置
SERVER_URI = "ws://localhost:8765"
SAMPLE_RATE = 16000
FRAME_DURATION = 30  # ms
FRAME_SIZE = int(SAMPLE_RATE * FRAME_DURATION / 1000)
# VAD_MODE: 0 (Normal) - 3 (Aggressive). 
# 如果环境噪音较大导致频繁触发，可以尝试降低模式（如 1 或 0），或者使用 3 但增加静音阈值。
# 实际上，如果误触频繁（把噪音当人声），应该保持 3 但增加触发所需的连续帧数，或者增加静音时长。
# 如果想降低灵敏度（更难触发），保持 3 是对的（过滤更严格），但这里用户说“太频繁”，
# 可能是因为噪音被误判，或者 VAD 对微弱声音太敏感。
# 让我们稍微降低一下 VAD 的激进程度，同时在逻辑层增加“最小语音长度”的过滤。
VAD_MODE = 3 

class JarvisClient:
    def __init__(self):
        self.vad = webrtcvad.Vad(VAD_MODE)
        
        print("[初始化] 正在加载 FunASR 模型 (Paraformer-ZH)...")
        # 首次运行时会自动下载模型，可能需要几分钟
        self.asr_model = AutoModel(
            model="paraformer-zh",
            model_revision="v2.0.4",
            vad_model="fsmn-vad",
            vad_model_revision="v2.0.4",
            punc_model="ct-punc-c",
            punc_model_revision="v2.0.4",
        )
        print("[初始化] 模型加载完成！")
        
        self.audio_queue = queue.Queue()
        self.is_speaking = False
        self.current_tts_process = None
        self.websocket = None
        self.loop = None
        self.stop_event = threading.Event()

    def audio_callback(self, indata, frames, time, status):
        """sounddevice 的回调函数，用于捕获音频。"""
        if status:
            print(status, file=sys.stderr)
        self.audio_queue.put(indata.copy())

    def process_audio(self):
        """
        处理音频块以进行 VAD 的线程函数。
        检测语音开始/结束并触发 STT。
        """
        print("[音频] 正在监听...")
        buffer = b''
        speech_frames = []
        silence_frames = 0
        triggered = False
        
        # 新增：触发所需的最小连续语音帧数（防抖动）
        # 30ms * 5 = 150ms 的持续人声才算开始
        MIN_TRIGGER_FRAMES = 5
        # 临时缓冲区，用于存放尚未确认为语音的帧
        ring_buffer = [] 
        
        while not self.stop_event.is_set():
            try:
                # 获取原始音频数据 (numpy 数组)
                indata = self.audio_queue.get(timeout=0.5)
                
                # 转换为 16 位 PCM 用于 VAD
                # 假设输入是 float32 [-1, 1]，转换为 int16
                pcm_data = (indata * 32767).astype(np.int16).tobytes()
                
                is_speech = self.vad.is_speech(pcm_data, SAMPLE_RATE)

                if not triggered:
                    if is_speech:
                        ring_buffer.append(pcm_data)
                        if len(ring_buffer) >= MIN_TRIGGER_FRAMES:
                            print("[VAD] 检测到语音！正在打断...")
                            triggered = True
                            # 将缓冲区的内容全部移入语音帧
                            speech_frames.extend(ring_buffer)
                            ring_buffer = []
                            self.interrupt_playback()
                    else:
                        # 如果出现非语音，清空防抖动缓冲区
                        # (也可以选择保留一部分作为上下文，这里简单处理)
                        ring_buffer = []
                else:
                    # 已经处于触发状态
                    speech_frames.append(pcm_data)
                    if not is_speech:
                        silence_frames += 1
                    else:
                        silence_frames = 0
                    
                    # 语音结束检测 (例如：500ms -> 改为 800ms 的静音，避免说话停顿被切断)
                    if silence_frames > (800 / FRAME_DURATION):
                        print("[VAD] 检测到语音结束。")
                        triggered = False
                        
                        # 过滤掉太短的语音片段（比如只有 0.5秒的噪音）
                        # 30ms * 20 = 600ms
                        if len(speech_frames) > 20:
                            self.handle_speech_segment(b''.join(speech_frames))
                        else:
                            print("[VAD] 忽略过短的音频片段")
                            
                        speech_frames = []
                        silence_frames = 0
                        ring_buffer = []
            
            except queue.Empty:
                continue
            except Exception as e:
                print(f"音频处理出错: {e}")

    def interrupt_playback(self):
        """如果正在运行，则停止当前的 TTS 进程。"""
        if self.current_tts_process and self.current_tts_process.poll() is None:
            print("[Jarvis] 正在打断播放！")
            self.current_tts_process.terminate()
            self.current_tts_process = None
            # 通知服务器停止生成
            if self.websocket:
                asyncio.run_coroutine_threadsafe(
                    self.websocket.send(json.dumps({"type": "interrupt"})), 
                    self.loop
                )

    def handle_speech_segment(self, audio_data):
        """将捕获的音频转换为文本 (STT) 并发送到服务器。"""
        print("[STT] 正在识别...")
        try:
            # 将 bytes 转回 numpy array (int16)
            audio_np = np.frombuffer(audio_data, dtype=np.int16)
            
            # 解决 Input dtype must be either a floating point or complex dtype. Got: Short 报错
            # FunASR 内部处理时可能需要 float32 类型的 numpy 数组来进行归一化处理
            audio_fp32 = audio_np.astype(np.float32) / 32768.0
            
            # 推理
            res = self.asr_model.generate(input=audio_fp32)
            
            if res and len(res) > 0:
                text = res[0].get('text', '')
                # 过滤掉空文本或极短的误识别
                if len(text.strip()) < 2:
                    print(f"[STT] 忽略过短识别结果: {text}")
                    return

                print(f"[用户] {text}")
                
                if text and self.websocket:
                    asyncio.run_coroutine_threadsafe(
                        self.websocket.send(json.dumps({
                            "type": "openclaw_message_send", # 修正为新协议
                            "text": text
                        })),
                        self.loop
                    )
            else:
                print("[STT] 未识别到有效文本")

        except Exception as e:
            print(f"[STT] 错误: {e}")

    def play_text(self, text):
        """使用 macOS 'say' 命令进行 TTS。"""
        self.interrupt_playback() # 确保上一个已停止
        print(f"[Jarvis] 正在说话: {text}")
        try:
            is_chinese = any(u'\u4e00' <= c <= u'\u9fff' for c in text)
            voice = "Ting-Ting" if is_chinese else "Samantha"
            
            self.current_tts_process = subprocess.Popen(["say", "-v", voice, text])
        except Exception as e:
            print(f"TTS 错误: {e}")

    async def listen_server(self):
        """WebSocket 监听循环。"""
        async for message in self.websocket:
            data = json.loads(message)
            msg_type = data.get("type")
            
            if msg_type == "text_response":
                # 常规响应
                self.play_text(data.get("text"))
            
            elif msg_type == "proactive_event":
                # 主动提醒
                print(f"\n[!!!] 提醒: {data.get('text')}")
                self.play_text(f"打扰一下。 {data.get('text')}")

    async def run(self):
        self.loop = asyncio.get_running_loop()
        print(f"正在连接到 {SERVER_URI}...")
        async with websockets.connect(SERVER_URI) as ws:
            self.websocket = ws
            print("已连接！开始说话...")
            
            audio_thread = threading.Thread(target=self.process_audio)
            audio_thread.start()
            
            try:
                with sd.InputStream(channels=1, samplerate=SAMPLE_RATE, 
                                  blocksize=FRAME_SIZE, dtype='float32',
                                  callback=self.audio_callback):
                    await self.listen_server()
            except KeyboardInterrupt:
                print("正在停止...")
            finally:
                self.stop_event.set()
                audio_thread.join()

if __name__ == "__main__":
    client = JarvisClient()
    try:
        asyncio.run(client.run())
    except KeyboardInterrupt:
        pass
