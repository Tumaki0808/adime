"use client";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { LoaderCircle, Plus, RefreshCw, Send, Square } from "lucide-react";

type Message = {
  role: "user" | "assistant";
  content: string;
};

type ConnectionState = "checking" | "online" | "offline";

export default function PhilChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [connection, setConnection] = useState<ConnectionState>("checking");
  const [model, setModel] = useState("logos");
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [singleTurn, setSingleTurn] = useState(false);
  const [temperature, setTemperature] = useState(0.55);
  const [repeatPenalty, setRepeatPenalty] = useState(1.18);
  const [error, setError] = useState("");
  const controllerRef = useRef<AbortController | null>(null);
  const endOfThreadRef = useRef<HTMLDivElement>(null);

  const refreshStatus = useCallback(async (signal?: AbortSignal) => {
    try {
      const response = await fetch("/api/phil", { cache: "no-store", signal });
      if (!response.ok) throw new Error("Status request failed.");
      const result: { online: boolean; model?: string } = await response.json();
      setConnection(result.online ? "online" : "offline");
      if (result.model) setModel(result.model);
    } catch (statusError) {
      if (statusError instanceof DOMException && statusError.name === "AbortError") {
        return;
      }
      setConnection("offline");
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/phil", { cache: "no-store", signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("Status request failed.");
        return response.json() as Promise<{ online: boolean; model?: string }>;
      })
      .then((result) => {
        setConnection(result.online ? "online" : "offline");
        if (result.model) setModel(result.model);
      })
      .catch(() => {
        if (!controller.signal.aborted) setConnection("offline");
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    endOfThreadRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, streaming]);

  const stopGeneration = useCallback(() => {
    controllerRef.current?.abort();
  }, []);

  const startNewChat = useCallback(() => {
    stopGeneration();
    setMessages([]);
    setInput("");
    setError("");
  }, [stopGeneration]);

  const sendMessage = useCallback(
    async (rawMessage: string) => {
      const content = rawMessage.trim().slice(0, 360);
      if (!content || streaming) return;

      const userMessage: Message = { role: "user", content };
      const conversation = [...messages, userMessage];
      const requestMessages = singleTurn ? [userMessage] : conversation;
      setMessages([...conversation, { role: "assistant", content: "" }]);
      setInput("");
      setError("");
      setStreaming(true);

      const controller = new AbortController();
      controllerRef.current = controller;

      try {
        const response = await fetch("/api/phil", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            messages: requestMessages,
            temperature,
            repeatPenalty,
          }),
          signal: controller.signal,
        });

        if (response.status === 503) {
          setConnection("offline");
          throw new Error("offline");
        }
        if (!response.ok || !response.body) {
          throw new Error("Phil couldn't answer. Please try again.");
        }

        setConnection("online");
        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const delta = decoder.decode(value, { stream: true });
          if (delta) {
            setMessages((current) => {
              const updated = [...current];
              const last = updated[updated.length - 1];
              if (last?.role === "assistant") {
                updated[updated.length - 1] = {
                  ...last,
                  content: last.content + delta,
                };
              }
              return updated;
            });
          }
        }

        const remaining = decoder.decode();
        if (remaining) {
          setMessages((current) => {
            const updated = [...current];
            const last = updated[updated.length - 1];
            if (last?.role === "assistant") {
              updated[updated.length - 1] = {
                ...last,
                content: last.content + remaining,
              };
            }
            return updated;
          });
        }
      } catch (requestError) {
        if (requestError instanceof DOMException && requestError.name === "AbortError") {
          return;
        }
        if (requestError instanceof Error && requestError.message === "offline") {
          setError("");
        } else {
          setError(
            requestError instanceof Error
              ? requestError.message
              : "The response was interrupted. Please try again.",
          );
        }
      } finally {
        controllerRef.current = null;
        setStreaming(false);
        setMessages((current) =>
          current.filter(
            (message, index) =>
              message.role !== "assistant" ||
              message.content.length > 0 ||
              index !== current.length - 1,
          ),
        );
      }
    },
    [messages, repeatPenalty, singleTurn, streaming, temperature],
  );

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void sendMessage(input);
  };

  return (
    <section aria-labelledby="phil-title" className="phil-shell">
      <header className="phil-header">
        <div className="phil-heading">
          <h1 id="phil-title">Phil</h1>
        </div>
        <div className="phil-header-actions">
          <div
            aria-live="polite"
            className={`phil-status phil-status--${connection}`}
            title={connection === "online" ? `Connected to ${model}` : undefined}
          >
            <span aria-hidden="true" />
            {connection === "checking"
              ? "CHECKING"
              : connection === "online"
                ? "ONLINE"
                : "OFFLINE"}
          </div>
          <button
            aria-label="Refresh model status"
            className="phil-icon-button"
            disabled={connection === "checking"}
            onClick={() => {
              setConnection("checking");
              void refreshStatus();
            }}
            type="button"
          >
            <RefreshCw aria-hidden="true" size={15} />
          </button>
          <button
            className="phil-reset"
            onClick={startNewChat}
            type="button"
          >
            <Plus aria-hidden="true" size={14} />
            New chat
          </button>
        </div>
      </header>

      {connection === "offline" && (
        <div aria-live="polite" className="phil-notice">
          <span className="phil-notice__mark" aria-hidden="true">!</span>
          <p>
            Phil runs on my PC, which is currently offline. Please try again
            later.
          </p>
        </div>
      )}
      {error && <div aria-live="polite" className="phil-error">{error}</div>}

      <div aria-label="Conversation" aria-live="polite" className="phil-thread">
        {messages.length === 0 ? (
          <div className="phil-empty">
            <span aria-hidden="true" className="phil-empty__mark">∴</span>
            <h2>What&apos;s on your mind?</h2>
          </div>
        ) : (
          <ol className="phil-messages">
            {messages.map((message, index) => {
              const isLastAssistant =
                streaming &&
                message.role === "assistant" &&
                index === messages.length - 1;
              return (
                <li
                  className={`phil-message phil-message--${message.role}`}
                  key={`${message.role}-${index}`}
                >
                  <div className="phil-message__label">
                    <span>{message.role === "user" ? "YOU" : "PHIL"}</span>
                  </div>
                  <p>
                    {message.content}
                    {isLastAssistant && <span aria-hidden="true" className="phil-cursor" />}
                    {isLastAssistant && !message.content && (
                      <span className="phil-thinking">
                        <LoaderCircle aria-hidden="true" size={14} />
                        thinking…
                      </span>
                    )}
                  </p>
                </li>
              );
            })}
          </ol>
        )}
        <div ref={endOfThreadRef} />
      </div>

      <details className="phil-controls">
        <summary>SETTINGS</summary>
        <div className="phil-controls__body">
          <label className="phil-single-turn">
            <span>
              <strong>Single-turn mode</strong>
              <small>Send only the latest question</small>
            </span>
            <input
              checked={singleTurn}
              onChange={(event) => setSingleTurn(event.target.checked)}
              type="checkbox"
            />
            <span aria-hidden="true" className="phil-toggle" />
          </label>
          <label className="phil-slider">
            <span>Temperature <output>{temperature.toFixed(2)}</output></span>
            <input
              max="1"
              min="0"
              onChange={(event) => setTemperature(Number(event.target.value))}
              step="0.05"
              type="range"
              value={temperature}
            />
          </label>
          <label className="phil-slider">
            <span>Repetition penalty <output>{repeatPenalty.toFixed(2)}</output></span>
            <input
              max="1.4"
              min="1"
              onChange={(event) => setRepeatPenalty(Number(event.target.value))}
              step="0.02"
              type="range"
              value={repeatPenalty}
            />
          </label>
        </div>
      </details>

      <form className="phil-composer" onSubmit={handleSubmit}>
        <label className="phil-sr-only" htmlFor="phil-message">
          Message Phil
        </label>
        <textarea
          autoComplete="off"
          disabled={streaming}
          id="phil-message"
          maxLength={360}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              if (!streaming) void sendMessage(input);
            }
          }}
          placeholder="Message Phil..."
          rows={1}
          value={input}
        />
        {input.length > 0 && (
          <span className="phil-composer__count">{input.length}/360</span>
        )}
        {streaming ? (
          <button
            aria-label="Stop generating"
            className="phil-send phil-send--stop"
            onClick={stopGeneration}
            type="button"
          >
            <Square aria-hidden="true" fill="currentColor" size={13} />
            <span>STOP</span>
          </button>
        ) : (
          <button
            aria-label="Send message"
            className="phil-send"
            disabled={!input.trim()}
            type="submit"
          >
            <Send aria-hidden="true" size={15} />
          </button>
        )}
      </form>
    </section>
  );
}
