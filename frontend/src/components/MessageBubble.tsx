// A single chat bubble: user messages right-aligned, assistant left-aligned
// with a tool badge above the content.
import type { Message } from "../types";
import ToolBadge from "./ToolBadge";

export default function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === "user";
  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-2 ${
          isUser
            ? "rounded-br-sm bg-blue-600 text-white"
            : "rounded-bl-sm bg-white text-gray-800 shadow-sm"
        }`}
      >
        {!isUser && message.tool_used && (
          <div className="mb-1">
            <ToolBadge tool={message.tool_used} />
          </div>
        )}
        <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
          {message.content}
        </p>
      </div>
    </div>
  );
}
