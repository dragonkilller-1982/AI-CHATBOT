import { useEffect, useState } from "react";

import AuthForm from "./components/AuthForm";
import Sidebar from "./components/Sidebar";
import ChatWindow from "./components/ChatWindow";
import {
    createConversation,
    getConversations,
    getCurrentUser,
} from "./services/api";

function App() {
    const [token, setToken] = useState(null);
    const [user, setUser] = useState(null);
    const [authReady, setAuthReady] = useState(false);
    const [authError, setAuthError] = useState("");
    const [conversations, setConversations] = useState([]);
    const [activeThreadId, setActiveThreadId] = useState(null);
    const [conversationError, setConversationError] = useState("");

    useEffect(() => {
        let cancelled = false;

        async function restoreSession() {
            try {
                const savedToken = sessionStorage.getItem("accessToken");
                if (!savedToken) return;

                const currentUser = await getCurrentUser(savedToken);
                if (cancelled) {
                    return;
                }

                setToken(savedToken);
                setUser(currentUser);
            } catch (error) {
                if (error.status === 401) {
                    sessionStorage.removeItem("accessToken");
                } else {
                    setAuthError(`Unable to restore your session: ${error.message}`);
                }
            } finally {
                if (!cancelled) {
                    setAuthReady(true);
                }
            }
        }

        restoreSession();
        return () => {
            cancelled = true;
        };
    }, []);

    useEffect(() => {
        if (!token || !user) return undefined;

        let cancelled = false;

        async function loadConversations() {
            setConversationError("");

            try {
                const savedConversations = await getConversations(token);
                const conversationsToShow = savedConversations.length
                    ? savedConversations
                    : [await createConversation(token)];

                if (cancelled) {
                    return;
                }

                setConversations(conversationsToShow);
                setActiveThreadId(conversationsToShow[0].thread_id);
            } catch (error) {
                if (!cancelled) setConversationError(error.message);
            }
        }

        loadConversations();
        return () => {
            cancelled = true;
        };
    }, [token, user]);

    const handleAuthenticated = async (newToken) => {
        const currentUser = await getCurrentUser(newToken);
        sessionStorage.setItem("accessToken", newToken);
        setToken(newToken);
        setUser(currentUser);
        setAuthError("");
    };

    const handleLogout = () => {
        sessionStorage.removeItem("accessToken");
        setToken(null);
        setUser(null);
        setConversations([]);
        setActiveThreadId(null);
        setConversationError("");
    };

    const handleNewChat = async () => {
        setConversationError("");

        try {
            const conversation = await createConversation(token);
            setConversations((previous) => [conversation, ...previous]);
            setActiveThreadId(conversation.thread_id);
        } catch (error) {
            setConversationError(error.message);
        }
    };

    const updateConversation = (threadId, title) => {
        setConversations((previous) =>
            previous.map((conversation) => {
                if (conversation.thread_id !== threadId) {
                    return conversation;
                }

                return {
                    ...conversation,
                    title: title || conversation.title,
                    updated_at: new Date().toISOString(),
                };
            }).sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at))
        );
    };

    if (!authReady) {
        return <div className="auth-loading">Loading...</div>;
    }

    if (!user) {
        return (
            <div className="auth-page">
                {authError && (
                    <p className="auth-error" role="alert">
                        {authError}
                    </p>
                )}
                <AuthForm onAuthenticated={handleAuthenticated} />
            </div>
        );
    }

    return (
        <div className="app-container">
            <Sidebar
                conversations={conversations}
                activeThreadId={activeThreadId}
                onNewChat={handleNewChat}
                onSelectChat={setActiveThreadId}
            />

            <div className="chat-area">
                <div className="account-bar">
                    <span>{user.name}</span>
                    <button type="button" onClick={handleLogout}>
                        Sign out
                    </button>
                </div>

                {conversationError && (
                    <p className="conversation-error" role="alert">
                        {conversationError}
                    </p>
                )}

                {activeThreadId ? (
                    <ChatWindow
                        key={activeThreadId}
                        threadId={activeThreadId}
                        token={token}
                        userId={user.id}
                        onConversationUpdate={updateConversation}
                    />
                ) : (
                    <p className="conversation-error">
                        No conversation is available. Select New Chat to try again.
                    </p>
                )}
            </div>
        </div>
    );
}

export default App;
