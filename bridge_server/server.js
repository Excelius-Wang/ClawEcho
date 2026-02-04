const WebSocket = require("ws");
const openclaw = require("./openclaw_client");

const PORT = 8765;
const wss = new WebSocket.Server({ port: PORT });

console.log(`OpenClaw Bridge Server (Gateway Proxy Mode) running on port ${PORT}`);

wss.on("connection", (ws) => {
  console.log("Client connected.");

  // Proactive Event Simulation (Timer)
  // Disabled per user request to avoid noise
  /*
  const proactiveTimer = setInterval(() => {
    if (ws.readyState === WebSocket.OPEN) {
      console.log("Sending simulated proactive event...");
      ws.send(
        JSON.stringify({
          type: "proactive_event",
          text: "Sir, you have a new email from Pepper Potts.",
        }),
      );
    }
  }, 15000); // Every 15 seconds
  */

  ws.on("message", async (message) => {
    try {
      const data = JSON.parse(message);
      console.log(`Received: ${data.type}`);

      // Updated: Check for openclaw_message_send AND text_input
      if (data.type === "openclaw_message_send" || data.type === "text_input") {
        const userText = data.text;
        console.log(`User said: "${userText}"`);

        // Delegate to OpenClaw Client (CLI Wrapper)
        const reply = await openclaw.sendMessage(userText);

        // Send response back to voice client
        ws.send(
          JSON.stringify({
            type: "text_response",
            text: reply,
          }),
        );
      } else if (data.type === "interrupt") {
        console.log("!!! Interrupt signal received !!!");
        // In a real streaming scenario, we would kill the OpenClaw process 
        // or send a cancellation signal here.
      }
    } catch (e) {
      console.error("Error processing message:", e);
    }
  });

  ws.on("close", () => {
    console.log("Client disconnected.");
    // clearInterval(proactiveTimer);
  });
});
