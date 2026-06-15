// Assistant "typing" row: bot avatar + three bouncing dots, shown while a
// request is in flight.
import { Bot } from "lucide-react";

export default function LoadingIndicator() {
  return (
    <div className="flex animate-fade-in-up items-end gap-2">
      <div
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-600 to-indigo-600 text-white shadow-sm"
        aria-hidden
      >
        <Bot className="h-4 w-4" strokeWidth={2} />
      </div>
      <div
        className="flex items-center gap-1 rounded-2xl rounded-bl-md border border-slate-200 bg-white px-4 py-3 shadow-sm"
        role="status"
        aria-label="Assistant is typing"
      >
        {[0, 150, 300].map((delay) => (
          <span
            key={delay}
            className="h-2 w-2 animate-bounce rounded-full bg-slate-300"
            style={{ animationDelay: `${delay}ms` }}
          />
        ))}
      </div>
    </div>
  );
}
