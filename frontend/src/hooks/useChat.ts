// Chat state + API call logic for the tool router UI.
//
// Streams responses from POST /query with `stream: true` (Server-Sent Events):
// a `meta` event sets the tool + reasoning, `delta` events append text (the LLM
// tool arrives token-by-token), and `done` ends the turn. History is persisted
// to localStorage, but not on every streamed token.
import { useCallback, useEffect, useState } from "react";

import type { Message, ToolName } from "../types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const STORAGE_KEY = "ai-tool-router.messages";
const NETWORK_ERROR =
  "Couldn't reach the server. Make sure the backend is running, then try again.";

function createId(): string {
  return typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

/** Load persisted history, reviving timestamps and clearing any stale streaming flag. */
function loadMessages(): Message[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    return (JSON.parse(raw) as Message[]).map((m) => ({
      ...m,
      timestamp: new Date(m.timestamp),
      streaming: false,
    }));
  } catch {
    return [];
  }
}

interface StreamEvent {
  tool_used?: ToolName;
  reasoning?: string;
  text?: string;
  error?: string;
}

export function useChat() {
  const [messages, setMessages] = useState<Message[]>(loadMessages);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Persist the conversation — but skip writes while a message is streaming.
  useEffect(() => {
    if (messages.some((m) => m.streaming)) return;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
    } catch {
      /* ignore quota / private-mode write failures */
    }
  }, [messages]);

  const send = useCallback(
    async (text: string) => {
      const query = text.trim();
      if (!query || loading) return;

      setError(null);
      setMessages((prev) => [
        ...prev,
        { id: createId(), role: "user", content: query, timestamp: new Date() },
      ]);
      setLoading(true);

      const assistantId = createId();
      const timestamp = new Date();
      let content = "";
      let tool: ToolName | undefined;
      let reasoning: string | undefined;
      let started = false;

      const writeAssistant = (streaming: boolean) => {
        // Snapshot the accumulated values; decide append-vs-update from the
        // live `prev` array (not a mutable flag) so the updater stays correct
        // even when React runs it lazily or twice (StrictMode).
        const snapshot = { content, tool, reasoning };
        setMessages((prev) => {
          const msg: Message = {
            id: assistantId,
            role: "assistant",
            content: snapshot.content,
            tool_used: snapshot.tool,
            reasoning: snapshot.reasoning,
            timestamp,
            streaming,
          };
          return prev.some((m) => m.id === assistantId)
            ? prev.map((m) => (m.id === assistantId ? msg : m))
            : [...prev, msg];
        });
      };

      const handleEvent = (rawEvent: string) => {
        let event = "message";
        let data = "";
        for (const line of rawEvent.split("\n")) {
          if (line.startsWith("event:")) event = line.slice(6).trim();
          else if (line.startsWith("data:")) data += line.slice(5).trim();
        }
        if (!data) return;
        let payload: StreamEvent;
        try {
          payload = JSON.parse(data);
        } catch {
          return;
        }
        if (event === "meta") {
          tool = payload.tool_used;
          reasoning = payload.reasoning;
          started = true;
          setLoading(false); // the assistant bubble is about to appear
          writeAssistant(true);
        } else if (event === "delta") {
          content += payload.text ?? "";
          started = true;
          writeAssistant(true);
        } else if (event === "error") {
          setError(payload.error || NETWORK_ERROR);
        }
      };

      try {
        const res = await fetch(`${BASE_URL}/query`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query, stream: true }),
        });
        if (!res.ok || !res.body) throw new Error(`API error: ${res.status}`);

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          let idx: number;
          while ((idx = buffer.indexOf("\n\n")) !== -1) {
            handleEvent(buffer.slice(0, idx));
            buffer = buffer.slice(idx + 2);
          }
        }
      } catch {
        if (!started) setError(NETWORK_ERROR);
      } finally {
        if (started) writeAssistant(false); // finalize: stop the cursor, render Markdown
        setLoading(false);
      }
    },
    [loading],
  );

  const clear = useCallback(() => {
    setMessages([]);
    setError(null);
  }, []);

  return { messages, loading, error, send, clear };
}
