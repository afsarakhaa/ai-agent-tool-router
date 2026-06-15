// Scrollable conversation history. Auto-scrolls to the latest message,
// shows an empty-state prompt, the loading indicator, and network errors.
import { useEffect, useRef } from "react";

import type { Message } from "../types";
import LoadingIndicator from "./LoadingIndicator";
import MessageBubble from "./MessageBubble";

interface ChatWindowProps {
  messages: Message[];
  loading: boolean;
  error: string | null;
}

export default function ChatWindow({ messages, loading, error }: ChatWindowProps) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading, error]);

  return (
    <div className="flex-1 space-y-3 overflow-y-auto p-4">
      {messages.length === 0 && !loading && (
        <div className="flex h-full items-center justify-center px-6 text-center text-sm text-gray-400">
          <div>
            <p className="mb-2 text-base">👋 Ask me anything</p>
            <p>
              Try “What's the weather in Tokyo?”, “What is 42 * 7?”, or “Who is
              the president of France?”
            </p>
          </div>
        </div>
      )}

      {messages.map((message) => (
        <MessageBubble key={message.id} message={message} />
      ))}

      {loading && <LoadingIndicator />}

      {error && (
        <div className="flex justify-start">
          <div className="rounded-2xl rounded-bl-sm border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700">
            {error}
          </div>
        </div>
      )}

      <div ref={endRef} />
    </div>
  );
}
