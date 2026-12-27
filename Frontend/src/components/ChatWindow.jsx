
import { useState, useEffect, useRef } from "react";

import useChat from "../hooks/useChat";

import ChatMessage from "./ChatMessage";
import ChatInput from "./ChatInput";
import ToolStatus from "./ToolStatus";

function ChatWindow({ threadId, token, userId, onConversationUpdate }) {
    const { messages, loading, uploading, streaming, historyLoading, sendMessage } = useChat(
        threadId,
        token,
        userId,
        onConversationUpdate
    );

    const messagesContainerRef = useRef(null);

    useEffect(() => {
        const container = messagesContainerRef.current;
        if (container) {
            container.scrollTo({
                top: container.scrollHeight,
                behavior: streaming ? "auto" : "smooth",
            });
        }
    }, [messages, loading, historyLoading, streaming]);

    const handleSend = (text, files) => {
        onConversationUpdate(threadId);
        return sendMessage(text, files);
    };

    return (
        <main className="chat-window">
            <header className="chat-header">
                <div>
                    <h3>AI Assistant</h3>
                    <span>Your personal AI workspace</span>
                </div>
            </header>

            <section className="messages-container" ref={messagesContainerRef}>
                {historyLoading ? (
                    <p className="history-loading">Loading conversation...</p>
                ) : messages.length === 0 ? (
                    <div className="welcome-screen">
                        <div className="welcome-icon">✦</div>
                        <h1>How can I help you today?</h1>
                        <p>
                            Ask questions, explore ideas or upload a PDF, image, or DOCX
                            to get started.
                        </p>
                    </div>
                ) : (
                    messages.map((message, index) => (
                        <ChatMessage key={index} message={message} />
                    ))
                )}

                {loading && !streaming && <ToolStatus uploading={uploading} />}
            </section>

            <ChatInput
                onSend={handleSend}
                loading={loading || historyLoading}
                uploading={uploading}
            />
            <p className="disclaimer">AI can make mistakes. Verify important information.</p>
        </main>
    );
}

export default ChatWindow;
