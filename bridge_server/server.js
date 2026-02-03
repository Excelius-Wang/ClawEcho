const WebSocket = require("ws");

const PORT = 8765;
const wss = new WebSocket.Server({ port: PORT });

console.log(`OpenClaw Bridge Server (Echo 模式) 运行在端口 ${PORT}`);

wss.on("connection", (ws) => {
  console.log("客户端已连接。");

  // 模拟主动事件定时器 (例如，检查邮件)
  const proactiveTimer = setInterval(() => {
    if (ws.readyState === WebSocket.OPEN) {
      console.log("正在发送主动事件...");
      ws.send(
        JSON.stringify({
          type: "proactive_event",
          text: "先生，您有一封来自 Pepper Potts 的新邮件。",
        }),
      );
    }
  }, 15000); // 每 15 秒发送一次 (对于真实测试来说较慢)

  ws.on("message", async (message) => {
    try {
      const data = JSON.parse(message);
      console.log(`收到: ${data.type}`);

      if (data.type === "text_input") {
        const userText = data.text;
        console.log(`用户说: "${userText}"`);

        // 模拟简单逻辑
        let reply = `我听到你说: ${userText}`;

        if (userText.toLowerCase().includes("time")) {
          reply = `当前时间是 ${new Date().toLocaleTimeString()}`;
        } else if (userText.toLowerCase().includes("weather")) {
          reply = "马里布目前气温 72 度，阳光明媚。";
        }

        // 发送响应
        ws.send(
          JSON.stringify({
            type: "text_response",
            text: reply,
          }),
        );
      } else if (data.type === "interrupt") {
        console.log("!!! 收到打断信号 !!!");
        // 在真实流中，我们将在此处停止发送音频块。
        // 既然我们是发送文本给本地 TTS，客户端会处理停止逻辑。
      }
    } catch (e) {
      console.error("解析消息时出错:", e);
    }
  });

  ws.on("close", () => {
    console.log("客户端已断开连接。");
    clearInterval(proactiveTimer);
  });
});
