// Single-page chat UI: an elevated card with a header, scrollable conversation,
// and the input bar. Full-screen on mobile, a centered column on desktop.
import { Bot, Trash2 } from "lucide-react";

import ChatWindow from "./components/ChatWindow";
import InputBar from "./components/InputBar";
import { useChat } from "./hooks/useChat";

export default function App() {
  const { messages, loading, error, send, clear } = useChat();

  return (
    <div className="flex min-h-full items-center justify-center bg-gradient-to-br from-slate-50 via-white to-indigo-50 sm:p-4">
      <div className="flex h-[100dvh] w-full max-w-[760px] flex-col overflow-hidden bg-white/80 shadow-xl ring-1 ring-slate-200 backdrop-blur sm:h-[88vh] sm:rounded-3xl">
        <header className="flex items-center justify-between border-b border-slate-200/70 bg-white/70 px-5 py-4 backdrop-blur">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-indigo-600 text-white shadow-sm">
              <Bot className="h-5 w-5" strokeWidth={2} />
            </div>
            <div>
              <h1 className="text-sm font-semibold text-slate-800">
                AI Agent Tool Router
              </h1>
              <p className="flex items-center gap-1.5 text-xs text-slate-400">
                <span className="inline-block h-1.5 w-1.5 rounded-full bg-emerald-500" />
                Weather · Math · LLM
              </p>
            </div>
          </div>
          {messages.length > 0 && (
            <button
              onClick={clear}
              className="inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
            >
              <Trash2 className="h-3.5 w-3.5" strokeWidth={2} />
              Clear
            </button>
          )}
        </header>

        <ChatWindow
          messages={messages}
          loading={loading}
          error={error}
          onExample={send}
        />

        <div className="border-t border-slate-200/70 bg-white/70 p-4 backdrop-blur">
          <InputBar onSend={send} disabled={loading} />
        </div>
      </div>
    </div>
  );
}
