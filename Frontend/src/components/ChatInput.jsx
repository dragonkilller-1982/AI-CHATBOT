
import { useEffect, useState } from "react";
import FileUpload from "./FileUpload";

const MAX_IMAGES_PER_MESSAGE = 5;
const MAX_ATTACHMENTS_PER_MESSAGE = 5;

function isImageFile(file) {
    return file.type?.startsWith("image/") || /\.(png|jpe?g)$/i.test(file.name);
}

function AttachmentPreview({ file, onRemove }) {
    const [previewUrl, setPreviewUrl] = useState("");
    const isImage = isImageFile(file);

    useEffect(() => {
        if (!isImage) return undefined;

        const url = URL.createObjectURL(file);
        setPreviewUrl(url);
        return () => URL.revokeObjectURL(url);
    }, [file, isImage]);

    return (
        <span className="selected-attachment">
            {previewUrl && (
                <img
                    className="selected-attachment-preview"
                    src={previewUrl}
                    alt={`Preview of ${file.name}`}
                />
            )}
            <span className="selected-attachment-name">{file.name}</span>
            <button
                type="button"
                aria-label={`Remove ${file.name}`}
                onClick={onRemove}
            >
                ×
            </button>
        </span>
    );
}

function ChatInput({ onSend, loading, uploading }) {
    const [input, setInput] = useState("");
    const [attachments, setAttachments] = useState([]);
    const imageCount = attachments.filter(isImageFile).length;

    const handleSubmit = (event) => {
        event.preventDefault();
        if ((!input.trim() && attachments.length === 0) || loading) return;

        onSend(
            input.trim() || "Please summarize the attached files.",
            attachments
        );
        setInput("");
        setAttachments([]);
    };

    const addAttachments = (files) => {
        const incomingImageCount = files.filter(isImageFile).length;
        if (imageCount + incomingImageCount > MAX_IMAGES_PER_MESSAGE) {
            alert(`You can attach up to ${MAX_IMAGES_PER_MESSAGE} images per message.`);
            return;
        }
        if (attachments.length + files.length > MAX_ATTACHMENTS_PER_MESSAGE) {
            alert(`You can attach up to ${MAX_ATTACHMENTS_PER_MESSAGE} files per message.`);
            return;
        }
        setAttachments((previous) => [...previous, ...files]);
    };

    const handleKeyDown = (event) => {
        if (event.key !== "Enter" || event.shiftKey) return;
        event.preventDefault();
        handleSubmit(event);
    };

    return (
        <form className="chat-input-area" onSubmit={handleSubmit}>
            {attachments.length > 0 && (
                <div className="selected-attachments">
                    <div className="selected-attachment-summary" aria-live="polite">
                        <span>
                            {imageCount}/{MAX_IMAGES_PER_MESSAGE} images, {attachments.length}/{MAX_ATTACHMENTS_PER_MESSAGE} files
                        </span>
                        <span>Image text is extracted with OCR.</span>
                    </div>
                    {attachments.map((file, index) => (
                        <AttachmentPreview
                            key={`${file.name}-${file.lastModified}-${index}`}
                            file={file}
                            onRemove={() => setAttachments((previous) =>
                                previous.filter((_, fileIndex) => fileIndex !== index)
                            )}
                        />
                    ))}
                </div>
            )}
            <FileUpload
                onFilesSelected={addAttachments}
                uploading={uploading}
                disabled={loading}
            />
            <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask anything..."
                rows="1"
                maxLength={10000}
                disabled={loading}
            />
            <button
                className="send-button"
                type="submit"
                disabled={(!input.trim() && attachments.length === 0) || loading}
            >
                ↑
            </button>
        </form>
    );
}

export default ChatInput;
