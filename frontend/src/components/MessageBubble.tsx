// A single chat row: avatar + bubble + timestamp. User messages are
// right-aligned with a gradient bubble; assistant messages are left-aligned
// with a tool badge, the routing reason, and (while streaming) a live cursor.
import { Bot, User } from "lucide-react";

import type { Message } from "../types";
import Markdown from "./Markdown";
import ToolBadge from "./ToolBadge";

function formatTime(timestamp: Date): string {
  return timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === "user";
  return (
    <div
      className={`flex animate-fade-in-up items-end gap-2 ${
        isUser ? "flex-row-reverse" : ""
      }`}
    >
      <div
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full shadow-sm ${
          isUser
            ? "bg-slate-200 text-slate-500"
            : "bg-gradient-to-br from-blue-600 to-indigo-600 text-white"
        }`}
        aria-hidden
      >
        {isUser ? (
          <User className="h-4 w-4" strokeWidth={2} />
        ) : (
          <Bot className="h-4 w-4" strokeWidth={2} />
        )}
      </div>

      <div className={`flex max-w-[78%] flex-col ${isUser ? "items-end" : "items-start"}`}>
        {!isUser && message.tool_used && (
          <div className="mb-1 flex flex-col items-start gap-1">
            <ToolBadge tool={message.tool_used} />
            {message.reasoning && (
              <span className="px-0.5 text-[11px] leading-snug text-slate-400">
                {message.reasoning}
              </span>
            )}
          </div>
        )}
        <div
          className={`rounded-2xl px-4 py-2.5 text-sm leading-relaxed shadow-sm ${
            isUser
              ? "rounded-br-md bg-gradient-to-br from-blue-600 to-indigo-600 text-white"
              : "rounded-bl-md border border-slate-200 bg-white text-slate-700"
          }`}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap break-words">{message.content}</p>
          ) : message.streaming ? (
            <p className="whitespace-pre-wrap break-words">
              {message.content}
              <span className="ml-0.5 inline-block h-3.5 w-[2px] -translate-y-px animate-pulse bg-slate-400 align-middle" />
            </p>
          ) : (
            <Markdown content={message.content} />
          )}
        </div>
        <span className="mt-1 px-1 text-[10px] text-slate-400">
          {formatTime(message.timestamp)}
        </span>
      </div>
    </div>
  );
}
