export const maxDuration = 60;

const OFFLINE_MESSAGE =
  "The philosopher is currently offline (host PC is asleep). Try again later.";
const DEFAULT_MODEL = "logos";
const DEFAULT_KEEP_ALIVE = "30m";
const DEFAULT_TEMPERATURE = 0.55;
const DEFAULT_REPEAT_PENALTY = 1.18;

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

function getOllamaBaseUrl() {
  const configuredUrl = process.env.OLLAMA_BASE_URL?.trim();
  if (!configuredUrl) return null;

  const baseUrl = configuredUrl.replace(/\/+$/, "");
  try {
    const url = new URL(baseUrl);
    if (url.protocol !== "http:" && url.protocol !== "https:") return null;
    return baseUrl;
  } catch {
    return null;
  }
}

function getModel() {
  return process.env.OLLAMA_MODEL?.trim() || DEFAULT_MODEL;
}

function getKeepAlive() {
  return process.env.OLLAMA_KEEP_ALIVE?.trim() || DEFAULT_KEEP_ALIVE;
}

function getUpstreamHeaders() {
  const headers = new Headers({ "Content-Type": "application/json" });
  const accessClientId = process.env.CF_ACCESS_CLIENT_ID?.trim();
  const accessClientSecret = process.env.CF_ACCESS_CLIENT_SECRET?.trim();
  const proxySecret = process.env.PHIL_API_SECRET?.trim();

  if (accessClientId) headers.set("CF-Access-Client-Id", accessClientId);
  if (accessClientSecret) {
    headers.set("CF-Access-Client-Secret", accessClientSecret);
  }
  if (proxySecret) headers.set("X-Phil-Secret", proxySecret);

  return headers;
}

function clampNumber(value: unknown, fallback: number, min: number, max: number) {
  if (typeof value !== "number" || !Number.isFinite(value)) return fallback;
  return Math.min(max, Math.max(min, value));
}

function isChatMessage(value: unknown): value is ChatMessage {
  if (typeof value !== "object" || value === null) return false;
  const message = value as Record<string, unknown>;
  return (
    (message.role === "user" || message.role === "assistant") &&
    typeof message.content === "string"
  );
}

function parseDelta(line: string) {
  const value: unknown = JSON.parse(line);
  if (typeof value !== "object" || value === null) return "";

  const error = (value as { error?: unknown }).error;
  if (typeof error === "string") {
    throw new Error("The philosopher returned an error.");
  }

  const message = (value as { message?: unknown }).message;
  if (typeof message !== "object" || message === null) return "";

  const content = (message as { content?: unknown }).content;
  return typeof content === "string" ? content : "";
}

export async function GET() {
  const baseUrl = getOllamaBaseUrl();
  if (!baseUrl) return Response.json({ online: false, reason: "offline" });

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 4_000);

  try {
    const response = await fetch(`${baseUrl}/api/tags`, {
      headers: getUpstreamHeaders(),
      cache: "no-store",
      signal: controller.signal,
    });

    return response.ok
      ? Response.json({ online: true, model: getModel() })
      : Response.json({ online: false, reason: "offline" });
  } catch {
    return Response.json({ online: false, reason: "offline" });
  } finally {
    clearTimeout(timeout);
  }
}

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "Request body must be valid JSON." }, { status: 400 });
  }

  if (typeof body !== "object" || body === null || !Array.isArray((body as { messages?: unknown }).messages)) {
    return Response.json({ error: "A messages array is required." }, { status: 400 });
  }

  const payload = body as {
    messages: unknown[];
    temperature?: unknown;
    repeatPenalty?: unknown;
  };
  const messages = payload.messages
    .filter(isChatMessage)
    .map((message) => ({
      role: message.role,
      content: message.content.slice(0, 360),
    }))
    .slice(-8);

  if (messages.length === 0) {
    return Response.json({ error: "At least one valid message is required." }, { status: 400 });
  }

  const baseUrl = getOllamaBaseUrl();
  if (!baseUrl) {
    return Response.json({ error: OFFLINE_MESSAGE }, { status: 503 });
  }

  const temperature = clampNumber(
    payload.temperature,
    DEFAULT_TEMPERATURE,
    0,
    1.2,
  );
  const repeatPenalty = clampNumber(
    payload.repeatPenalty,
    DEFAULT_REPEAT_PENALTY,
    1,
    1.5,
  );
  const connectionController = new AbortController();
  const timeout = setTimeout(() => connectionController.abort(), 10_000);
  let upstream: Response;

  try {
    upstream = await fetch(`${baseUrl}/api/chat`, {
      method: "POST",
      headers: getUpstreamHeaders(),
      cache: "no-store",
      signal: connectionController.signal,
      body: JSON.stringify({
        model: getModel(),
        messages,
        stream: true,
        keep_alive: getKeepAlive(),
        options: {
          temperature,
          top_p: 0.88,
          repeat_penalty: repeatPenalty,
          repeat_last_n: 96,
          num_ctx: 512,
          num_predict: 140,
        },
      }),
    });
  } catch {
    return Response.json({ error: OFFLINE_MESSAGE }, { status: 503 });
  } finally {
    clearTimeout(timeout);
  }

  if (!upstream.ok || !upstream.body) {
    return Response.json(
      { error: "The philosopher could not answer this request." },
      { status: 502 },
    );
  }

  const reader = upstream.body.getReader();
  const decoder = new TextDecoder();
  const encoder = new TextEncoder();
  let buffer = "";
  let finished = false;

  const stream = new ReadableStream<Uint8Array>({
    async pull(controller) {
      try {
        while (true) {
          const lineBreak = buffer.indexOf("\n");
          if (lineBreak >= 0) {
            const line = buffer.slice(0, lineBreak).trim();
            buffer = buffer.slice(lineBreak + 1);
            if (!line) continue;

            const delta = parseDelta(line);
            if (delta) {
              controller.enqueue(encoder.encode(delta));
              return;
            }
            continue;
          }

          if (finished) {
            const finalLine = buffer.trim();
            if (finalLine) {
              const delta = parseDelta(finalLine);
              if (delta) {
                buffer = "";
                controller.enqueue(encoder.encode(delta));
                return;
              }
            }
            controller.close();
            return;
          }

          const { done, value } = await reader.read();
          if (done) {
            buffer += decoder.decode();
            finished = true;
          } else {
            buffer += decoder.decode(value, { stream: true });
          }
        }
      } catch (error) {
        controller.error(error);
      }
    },
    async cancel(reason) {
      await reader.cancel(reason);
    },
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "no-cache, no-transform",
      "X-Content-Type-Options": "nosniff",
    },
  });
}
