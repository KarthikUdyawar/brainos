import { useEffect, useRef, useState } from "react";
import { api } from "../services/api";
import { Plus, Send, Trash2 } from "lucide-react";

interface Msg {
  role: string;
  content: string;
  sources?: any[];
}

export default function Chat() {
  const [conversations, setConversations] = useState<any[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [mode, setMode] = useState("general");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.conversations().then(setConversations).catch(() => {});
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function newChat() {
    const conv = await api.createConversation("New Conversation", mode);
    setConversations((c) => [conv, ...c]);
    setActiveId(conv.id);
    setMessages([]);
  }

  async function selectConv(id: string) {
    setActiveId(id);
    const conv = await api.getConversation(id);
    setMessages(
      (conv.messages || []).map((m: any) => ({
        role: m.role,
        content: m.content,
        sources: m.metadata_?.sources || m.metadata?.sources,
      }))
    );
  }

  async function send() {
    if (!input.trim() || streaming) return;
    let convId = activeId;
    if (!convId) {
      const conv = await api.createConversation(input.slice(0, 40), mode);
      setConversations((c) => [conv, ...c]);
      convId = conv.id;
      setActiveId(convId);
    }

    const userMsg = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "user", content: userMsg }]);
    setStreaming(true);

    let assistant = "";
    setMessages((m) => [...m, { role: "assistant", content: "" }]);

    try {
      await api.sendMessage(
        convId!,
        userMsg,
        (token) => {
          assistant += token;
          setMessages((m) => {
            const copy = [...m];
            copy[copy.length - 1] = { role: "assistant", content: assistant };
            return copy;
          });
        },
        (sources) => {
          setMessages((m) => {
            const copy = [...m];
            copy[copy.length - 1] = {
              role: "assistant",
              content: assistant,
              sources,
            };
            return copy;
          });
        },
        () => setStreaming(false)
      );
    } catch (e: any) {
      setMessages((m) => [
        ...m.slice(0, -1),
        { role: "assistant", content: `Error: ${e.message}` },
      ]);
    } finally {
      setStreaming(false);
    }
  }

  return (
    <div className="flex h-full">
      {/* Conversation list */}
      <div className="w-56 border-r border-surface-200 flex flex-col bg-surface-50">
        <div className="p-3">
          <button className="btn-primary w-full text-sm" onClick={newChat}>
            <Plus size={16} className="inline mr-1" /> New Chat
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-2 space-y-0.5">
          {conversations.map((c) => (
            <button
              key={c.id}
              onClick={() => selectConv(c.id)}
              className={`w-full text-left px-3 py-2 rounded-lg text-sm truncate ${
                activeId === c.id
                  ? "bg-accent/15 text-accent-hover"
                  : "text-zinc-400 hover:bg-surface-200"
              }`}
            >
              {c.title}
            </button>
          ))}
        </div>
      </div>

      {/* Chat area */}
      <div className="flex-1 flex flex-col">
        <div className="border-b border-surface-200 px-4 py-3 flex items-center gap-3">
          <h2 className="font-medium">AI Chat</h2>
          <select
            className="input w-auto text-sm py-1"
            value={mode}
            onChange={(e) => setMode(e.target.value)}
          >
            <option value="general">General</option>
            <option value="knowledge">Knowledge</option>
            <option value="research">Research</option>
            <option value="coding">Coding</option>
            <option value="document">Document</option>
          </select>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && (
            <div className="text-center text-zinc-500 mt-20">
              <p className="text-lg">Ask anything about your knowledge base</p>
              <p className="text-sm mt-2">Sources will be cited as [[note paths]]</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div
              key={i}
              className={`max-w-3xl ${m.role === "user" ? "ml-auto" : ""}`}
            >
              <div
                className={`rounded-xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                  m.role === "user"
                    ? "bg-accent/20 text-zinc-100"
                    : "bg-surface-100 border border-surface-200"
                }`}
              >
                {m.content || (streaming && i === messages.length - 1 ? "…" : "")}
              </div>
              {m.sources && m.sources.length > 0 && (
                <div className="mt-2 text-xs text-zinc-500 space-y-1">
                  <div className="font-medium text-zinc-400">Sources:</div>
                  {m.sources.map((s: any, j: number) => (
                    <div key={j}>
                      [[{s.source_path}]] — {s.title}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
          <div ref={bottomRef} />
        </div>

        <div className="border-t border-surface-200 p-4">
          <div className="flex gap-2 max-w-3xl mx-auto">
            <input
              className="input flex-1"
              placeholder="Ask about your notes…"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && send()}
              disabled={streaming}
            />
            <button className="btn-primary" onClick={send} disabled={streaming || !input.trim()}>
              <Send size={18} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
