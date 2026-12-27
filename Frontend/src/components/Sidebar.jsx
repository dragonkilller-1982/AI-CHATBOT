
function Sidebar({
    conversations = [],
    activeThreadId,
    onNewChat,
    onSelectChat,
}) {
    return (
        <aside className="sidebar">
            <div className="sidebar-header">
                <h2>AI Assistant</h2>
                <button onClick={onNewChat}>
                    + New Chat
                </button>
            </div>

            <div className="history-heading">
                Recent Conversations
            </div>

            <div className="conversation-list">
                {conversations.map((chat) => {
                    const threadId = chat.thread_id || chat.id;
                    return (
                        <button
                            key={threadId}
                            className={`conversation-item ${
                                activeThreadId === threadId
                                    ? "active"
                                    : ""
                            }`}
                            onClick={() => onSelectChat(threadId)}
                            title={chat.title || "New Chat"}
                        >
                            {chat.title || "New Chat"}
                        </button>
                    );
                })}

                {conversations.length === 0 && (
                    <p className="empty-history">
                        No conversations yet.
                    </p>
                )}
            </div>

            <div className="sidebar-footer">
                General AI Chatbot
                <span>Version 1.0</span>
            </div>
        </aside>
    );
}

export default Sidebar;
