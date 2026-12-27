
import { useState, useEffect, useRef } from "react";
import {
    getConversationMessages,
    sendChatMessage,
    uploadFiles,
} from "../services/api";

export default function useChat(threadId, token, userId, onConversationUpdated) {
    const [messages, setMessages] = useState([]);
    const [loading, setLoading] = useState(false);
    const [uploading, setUploading] = useState(false);
    const [streaming, setStreaming] = useState(false);
    const [historyLoading, setHistoryLoading] = useState(false);
    const loadingRef = useRef(false);

    useEffect(() => {
        let cancelled = false;

        if (!threadId) {
            setMessages([]);
            setHistoryLoading(false);
            return undefined;
        }

        setMessages([]);
        setHistoryLoading(true);

        getConversationMessages(threadId, token)
            .then((history) => {
                if (!cancelled) {
                    setMessages(history);
                }
            })
            .catch((error) => {
                if (!cancelled) {
                    setMessages([
                        {
                            role: "error",
                            content: `Unable to load this conversation: ${error.message}`,
                        },
                    ]);
                }
            })
            .finally(() => {
                if (!cancelled) {
                    setHistoryLoading(false);
                }
            });

        return () => {
            cancelled = true;
        };
    }, [threadId, token]);

    const sendMessage = async (text, files = []) => {
        if (!threadId || historyLoading || loadingRef.current) {
            return false;
        }

        const message = text.trim();
        if (!message) {
            return false;
        }

        loadingRef.current = true;
        setLoading(true);

        let streamedContent = "";
        let assistantMessageId = null;
        try {
            let uploadedFiles = { files: [] };
            if (files.length) {
                setUploading(true);
                uploadedFiles = await uploadFiles(threadId, files, token);
                setUploading(false);
            }
            const fileIds = uploadedFiles.files.map((file) => file.file_id);

            setMessages((previous) => [
                ...previous,
                {
                    role: "user",
                    content: message,
                    attachments: uploadedFiles.files.map((file) => file.filename),
                },
            ]);

            assistantMessageId = `stream-${Date.now()}-${Math.random()}`;
            const result = await sendChatMessage(
                threadId,
                message,
                token,
                fileIds,
                (tokenText) => {
                    setStreaming(true);
                    streamedContent += tokenText;
                    setMessages((previous) => {
                        const existing = previous.some(
                            (item) => item.localId === assistantMessageId
                        );
                        if (!existing) {
                            return [
                                ...previous,
                                {
                                    localId: assistantMessageId,
                                    role: "assistant",
                                    content: streamedContent,
                                    streaming: true,
                                },
                            ];
                        }
                        return previous.map((item) =>
                            item.localId === assistantMessageId
                                ? { ...item, content: streamedContent, streaming: true }
                                : item
                        );
                    });
                }
            );

            setMessages((previous) => {
                const finalContent = result.message || streamedContent;
                const hasStreamedMessage = previous.some(
                    (item) => item.localId === assistantMessageId
                );
                if (!hasStreamedMessage) {
                    return [
                        ...previous,
                        { role: "assistant", content: finalContent },
                    ];
                }
                return previous.map((item) => (
                    item.localId === assistantMessageId
                        ? {
                            ...item,
                            role: "assistant",
                            content: finalContent,
                            streaming: false,
                        }
                        : item
                ));
            });

            if (result.title && onConversationUpdated) {
                onConversationUpdated(threadId, result.title);
            }
            return true;
        } catch (error) {
            setStreaming(false);
            setMessages((previous) => {
                const stoppedStreaming = previous.map((item) =>
                    item.localId === assistantMessageId
                        ? { ...item, streaming: false }
                        : item
                );
                const withoutEmptyResponse = streamedContent
                    ? stoppedStreaming
                    : stoppedStreaming.filter((item) => item.localId !== assistantMessageId);
                return [
                    ...withoutEmptyResponse,
                    { role: "error", content: error.message },
                ];
            });
            return false;
        } finally {
            setUploading(false);
            setStreaming(false);
            loadingRef.current = false;
            setLoading(false);
        }
    };

    return {
        messages,
        loading,
        uploading,
        streaming,
        historyLoading,
        sendMessage,
    };
}
