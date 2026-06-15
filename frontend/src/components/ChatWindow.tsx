// Scrollable conversation history. Auto-scrolls to the latest message, shows a
// welcoming empty state with clickable example prompts, the typing indicator,
// and any network error.
import { useEffect, useRef } from "react";
import {
  Calculator,
  CloudSun,
  Sparkles,
  TriangleAlert,
  type LucideIcon,
} from "lucide-react";

import type { Message } from "../types";
import LoadingIndicator from "./LoadingIndicator";
import MessageBubble from "./MessageBubble";

const EXAMPLES: { text: string; Icon: LucideIcon }[] = [
  { text: "What's the weather in Tokyo?", Icon: CloudSun },
  { text: "What is 42 * 7?", Icon: Calculator },
  { text: "Calculate 15% of 200", Icon: Calculator },
  { text: "Who is the president of France?", Icon: Sparkles },
];

interface ChatWindowProps {
  messages: Message[];
  loading: boolean;
  error: string | null;
  onExample: (query: string) => void;
}

export default function ChatWindow({
  messages,
  loading,
  error,
  onExample,
}: ChatWindowProps) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading, error]);

  const isEmpty = messages.length === 0 && !loading;

  return (
    <div className="chat-scroll min-w-0 flex-1 space-y-4 overflow-y-auto px-4 py-5">
      {isEmpty && (
        <div className="flex h-full flex-col items-center justify-center gap-5 px-6 text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 text-white shadow-md">
            <Sparkles className="h-7 w-7" strokeWidth={1.75} />
          </div>
          <div className="w-full">
            <p className="text-base font-semibold text-slate-700">How can I help?</p>
            <p className="mt-1 text-sm text-slate-400">
              Ask about the weather, do some math, or ask anything else.
            </p>
          </div>
          <div className="flex w-full flex-wrap justify-center gap-2">
            {EXAMPLES.map(({ text, Icon }) => (
              <button
                key={text}
                onClick={() => onExample(text)}
                className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-600 shadow-sm transition hover:border-blue-300 hover:text-blue-600 hover:shadow"
              >
                <Icon className="h-3.5 w-3.5" strokeWidth={2} />
                {text}
              </button>
            ))}
          </div>
        </div>
      )}

      {messages.map((message) => (
        <MessageBubble key={message.id} message={message} />
      ))}

      {loading && <LoadingIndicator />}

      {error && (
        <div className="flex animate-fade-in-up justify-center">
          <div className="inline-flex items-center gap-1.5 rounded-full border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-600">
            <TriangleAlert className="h-3.5 w-3.5" strokeWidth={2} />
            {error}
          </div>
        </div>
      )}

      <div ref={endRef} />
    </div>
  );
}
