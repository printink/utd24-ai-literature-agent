"use client";

import { useEffect, useMemo, useRef, useState, useTransition } from "react";

import { MarkdownContent } from "@/components/markdown-content";
import { WorkspaceIcon } from "@/components/workspace-icon";
import { ApiError, chatWithAI } from "@/lib/api";
import type { AIChatMessage } from "@/lib/types";

const copy = {
  trigger: "点击打开 AI 对话窗口",
  placeholder: "点击打开 AI 对话窗口...",
  title: "AI 对话",
  subtitle: "你可以直接向已接入的模型提问。对话内容会保存在当前浏览器中，点击清空后即可移除。",
  inputPlaceholder: "输入你的问题，例如：请帮我比较实验法和档案研究法的适用场景",
  send: "发送",
  sending: "思考中...",
  empty: "开始一段新的 AI 对话吧。",
  close: "关闭",
  clear: "清空对话",
  errorFallback: "AI 对话暂时不可用，请稍后重试。",
};

const STORAGE_KEY = "utd24-ai-chat-history-v1";

export function AIChatLauncher() {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<AIChatMessage[]>([]);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();
  const messagesRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    try {
      const stored = window.localStorage.getItem(STORAGE_KEY);
      if (!stored) {
        return;
      }
      const parsed = JSON.parse(stored) as AIChatMessage[];
      if (Array.isArray(parsed)) {
        setMessages(
          parsed.filter(
            (item): item is AIChatMessage =>
              (item?.role === "user" || item?.role === "assistant") && typeof item?.content === "string" && item.content.trim() !== "",
          ),
        );
      }
    } catch {
      window.localStorage.removeItem(STORAGE_KEY);
    }
  }, []);

  useEffect(() => {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
  }, [messages]);

  useEffect(() => {
    const container = messagesRef.current;
    if (!container) {
      return;
    }
    container.scrollTop = container.scrollHeight;
  }, [messages, open, errorMessage]);

  function closeModal() {
    setOpen(false);
    setInput("");
    setErrorMessage(null);
  }

  function clearConversation() {
    setMessages([]);
    setErrorMessage(null);
    window.localStorage.removeItem(STORAGE_KEY);
  }

  const hasMessages = useMemo(() => messages.length > 0, [messages.length]);

  return (
    <>
      <button
        aria-label={copy.trigger}
        className="workspace-topbar__search workspace-topbar__search-button"
        onClick={() => setOpen(true)}
        type="button"
      >
        <WorkspaceIcon className="workspace-topbar__search-icon" name="search" />
        <span>{copy.placeholder}</span>
      </button>

      {open ? (
        <div className="ai-chat-modal" role="dialog" aria-modal="true">
          <div className="ai-chat-modal__backdrop" onClick={closeModal} />
          <div className="ai-chat-modal__panel">
            <div className="ai-chat-modal__header">
              <div>
                <h2>{copy.title}</h2>
                <p>{copy.subtitle}</p>
              </div>
              <div className="ai-chat-modal__header-actions">
                <button className="action-button action-button--ghost" onClick={clearConversation} type="button">
                  {copy.clear}
                </button>
                <button className="action-button action-button--secondary" onClick={closeModal} type="button">
                  {copy.close}
                </button>
              </div>
            </div>

            <div className="ai-chat-modal__messages" ref={messagesRef}>
              {!hasMessages ? <p className="ai-chat-modal__empty">{copy.empty}</p> : null}
              {messages.map((message, index) => (
                <div key={`${message.role}-${index}`} className={`ai-chat-bubble ai-chat-bubble--${message.role}`}>
                  <strong>{message.role === "user" ? "你" : "AI"}</strong>
                  {message.role === "assistant" ? (
                    <MarkdownContent className="ai-chat-bubble__content" content={message.content} />
                  ) : (
                    <p className="ai-chat-bubble__content">{message.content}</p>
                  )}
                </div>
              ))}
              {errorMessage ? <p className="update-status update-status--error">{errorMessage}</p> : null}
            </div>

            <form
              className="ai-chat-modal__composer"
              onSubmit={(event) => {
                event.preventDefault();
                const message = input.trim();
                if (!message) {
                  return;
                }
                setErrorMessage(null);
                const nextMessages: AIChatMessage[] = [...messages, { role: "user", content: message }];
                setMessages(nextMessages);
                setInput("");
                startTransition(async () => {
                  try {
                    const response = await chatWithAI({ message, messages: nextMessages });
                    setMessages((current) => [...current, { role: "assistant", content: response.reply }]);
                  } catch (error) {
                    if (error instanceof ApiError) {
                      setErrorMessage(error.message);
                      return;
                    }
                    setErrorMessage(copy.errorFallback);
                  }
                });
              }}
            >
              <textarea
                onChange={(event) => setInput(event.target.value)}
                placeholder={copy.inputPlaceholder}
                rows={4}
                value={input}
              />
              <button className="action-button action-button--primary" disabled={isPending} type="submit">
                {isPending ? copy.sending : copy.send}
              </button>
            </form>
          </div>
        </div>
      ) : null}
    </>
  );
}
