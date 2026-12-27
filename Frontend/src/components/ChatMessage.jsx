
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

function remarkHtmlBreaks() {
    return (tree) => {
        const transform = (node) => {
            if (!Array.isArray(node.children)) {
                return;
            }

            node.children = node.children.flatMap((child) => {
                if (child.type !== "html" || !/<br\s*\/?>/i.test(child.value)) {
                    transform(child);
                    return [child];
                }

                return child.value
                    .split(/(<br\s*\/?>)/gi)
                    .filter(Boolean)
                    .map((part) => (
                        /^<br\s*\/?>$/i.test(part)
                            ? { type: "break" }
                            : { type: "html", value: part }
                    ));
            });
        };

        transform(tree);
    };
}

function ChatMessage({ message }) {
    const isUser = message.role === "user";
    const isError = message.role === "error";
    const content = typeof message.content === "string"
        ? message.content.replace(/&lt;\s*br\s*\/?\s*&gt;/gi, "<br />")
        : String(message.content ?? "");

    return (
        <div className={`message-row ${isUser ? "user-row" : "ai-row"} ${isError ? "error-row" : ""}`}>
            <div className={`message-bubble ${isUser ? "user-bubble" : "ai-bubble"} ${isError ? "error-bubble" : ""}`}>
                {isError && <div className="error-label">Error</div>}
                {!isUser && !isError && <div className="ai-label">AI Assistant</div>}
                {isUser ? (
                    <>
                        <p>{message.content}</p>
                        {message.attachments?.length > 0 && (
                            <ul className="message-attachments">
                                {message.attachments.map((filename, index) => (
                                    <li key={`${filename}-${index}`}>{filename}</li>
                                ))}
                            </ul>
                        )}
                    </>
                ) : isError ? (
                    <p>{message.content}</p>
                ) : (
                    <>
                        <ReactMarkdown remarkPlugins={[remarkGfm, remarkHtmlBreaks]}>
                            {content}
                        </ReactMarkdown>
                        {message.streaming && (
                            <span className="streaming-cursor" aria-hidden="true" />
                        )}
                    </>
                )}
            </div>
        </div>
    );
}

export default ChatMessage;
