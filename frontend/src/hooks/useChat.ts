// Chat state + API call logic for the tool router UI.
//
// Owns the message list, loading flag, and a transient network-error string,
// persists history to localStorage, and exposes `send`/`clear` actions.
import { useCallback, useEffect, useState } from "react";

import type { Message, QueryResponse } from "../types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const STORAGE_KEY = "ai-tool-router.messages";
const NETWORK_ERROR = "Couldn't reach the server. Make sure the backend is running, then try again.";

/** POST the query to the backend and return its structured response. */
async function sendQuery(query: string): Promise<QueryResponse> {
  const res = await fetch(`${BASE_URL}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

function createId(): string {
  return typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

/** Load persisted history, reviving timestamps back into Date objects. */
function loadMessages(): Message[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    return (JSON.parse(raw) as Message[]).map((m) => ({
      ...m,
      timestamp: new Date(m.timestamp),
    }));
  } catch {
    return [];
  }
}

export function useChat() {
  const [messages, setMessages] = useState<Message[]>(loadMessages);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Persist the conversation whenever it changes.
  useEffect(() => {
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

      try {
        const data = await sendQuery(query);
        setMessages((prev) => [
          ...prev,
          {
            id: createId(),
            role: "assistant",
            content: data.result ?? data.error ?? "No response.",
            tool_used: data.tool_used,
            timestamp: new Date(),
          },
        ]);
      } catch {
        setError(NETWORK_ERROR);
      } finally {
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
