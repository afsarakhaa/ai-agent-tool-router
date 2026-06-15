// Single-page chat UI: header, scrollable conversation, and the input bar.
// Layout is full-width on mobile and a centered 720px column on desktop.
import ChatWindow from "./components/ChatWindow";
import InputBar from "./components/InputBar";
import { useChat } from "./hooks/useChat";

export default function App() {
  const { messages, loading, error, send, clear } = useChat();

  return (
    <div className="bg-gray-50">
      <div className="mx-auto flex h-screen w-full max-w-[720px] flex-col bg-gray-50">
        <header className="flex items-center justify-between border-b border-gray-200 bg-white px-4 py-3">
          <div>
            <h1 className="text-base font-semibold text-gray-800">
              AI Agent Tool Router
            </h1>
            <p className="text-xs text-gray-400">Weather · Math · LLM</p>
          </div>
          {messages.length > 0 && (
            <button
              onClick={clear}
              className="text-xs text-gray-400 transition hover:text-gray-600"
            >
              Clear
            </button>
          )}
        </header>

        <ChatWindow messages={messages} loading={loading} error={error} />

        <div className="border-t border-gray-200 bg-white p-4">
          <InputBar onSend={send} disabled={loading} />
        </div>
      </div>
    </div>
  );
}
