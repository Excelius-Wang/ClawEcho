const { spawn } = require("child_process");

class OpenClawClient {
  constructor() {
    this.isAvailable = true;
    this.queue = [];
    this.isProcessing = false;
  }

  /**
   * Adds a message request to the queue.
   */
  async sendMessage(text) {
    return new Promise((resolve, reject) => {
      this.queue.push({ text, resolve, reject });
      this.processQueue();
    });
  }

  /**
   * Processes the queue sequentially.
   */
  async processQueue() {
    if (this.isProcessing || this.queue.length === 0) {
      return;
    }

    this.isProcessing = true;
    const { text, resolve, reject } = this.queue.shift();

    try {
      const response = await this._executeCommand(text);
      resolve(response);
    } catch (error) {
      // Even if it fails, we resolve with mock or error message to keep the bridge alive
      resolve(`Error: ${error.message}`);
    } finally {
      this.isProcessing = false;
      // Process next item
      if (this.queue.length > 0) {
        this.processQueue();
      }
    }
  }

  /**
   * Internal method to execute the CLI command.
   */
  _executeCommand(text) {
    console.log(`[OpenClaw] Sending: "${text}"`);

    return new Promise((resolve, reject) => {
      // Updated: Add --deliver and --channel webchat to sync with Web UI
      const args = [
        "agent",
        "--agent",
        "main",
        "--message",
        text,
        "--deliver",
        "--channel",
        "webchat",
        "--json",
      ];

      const child = spawn("openclaw", args);

      let stdout = "";
      let stderr = "";

      child.stdout.on("data", (data) => {
        stdout += data.toString();
      });

      child.stderr.on("data", (data) => {
        stderr += data.toString();
      });

      child.on("error", (err) => {
        console.error("Failed to launch OpenClaw CLI:", err.message);
        this.isAvailable = false;
        resolve(this.getMockResponse(text));
      });

      child.on("close", (code) => {
        if (code !== 0) {
          console.warn(
            `OpenClaw CLI exited with code ${code}. Stderr: ${stderr.trim()}`,
          );
          if (!stdout.trim()) {
            resolve(this.getMockResponse(text));
            return;
          }
        }

        try {
          const jsonResponse = JSON.parse(stdout.trim());
          if (jsonResponse.result && jsonResponse.result.payloads) {
            const textPayloads = jsonResponse.result.payloads
              .filter((p) => p.text)
              .map((p) => p.text)
              .join("\n");

            if (textPayloads) {
              console.log(`[OpenClaw] Response: "${textPayloads}"`);
              resolve(textPayloads);
              return;
            }
          }
        } catch (e) {
          console.warn("Failed to parse JSON response");
        }

        const response = stdout.trim();
        if (!response) {
          resolve(this.getMockResponse(text));
          return;
        }
        resolve(response);
      });
    });
  }

  getMockResponse(text) {
    const lowerText = text.toLowerCase();
    let reply = `[Mock] I heard: "${text}"`;

    if (lowerText.includes("time")) {
      reply = `[Mock] Current time is ${new Date().toLocaleTimeString()}. (OpenClaw CLI not found)`;
    } else if (lowerText.includes("weather")) {
      reply = "[Mock] Malibu is 72 degrees and sunny. (OpenClaw CLI not found)";
    } else {
      reply = `[Mock] Echo: ${text}. (Install 'openclaw' to enable AI)`;
    }

    return reply;
  }
}

module.exports = new OpenClawClient();
