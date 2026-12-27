
import { useRef } from "react";

function FileUpload({ onFilesSelected, uploading, disabled }) {
    const fileRef = useRef(null);

    const handleChange = (event) => {
        const selectedFiles = Array.from(event.target.files || []);
        const supportedFiles = selectedFiles.filter((file) =>
            /\.(pdf|png|jpe?g|docx)$/i.test(file.name)
        );
        if (supportedFiles.length !== selectedFiles.length) {
            alert("Supported files are PDF, PNG/JPG images, and Word DOCX documents.");
        }
        if (supportedFiles.length) {
            onFilesSelected(supportedFiles);
        }

        event.target.value = "";
    };

    return (
        <>
            <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.docx,application/pdf,image/png,image/jpeg,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                multiple
                ref={fileRef}
                hidden
                onChange={handleChange}
            />

            <button
                className="upload-button"
                type="button"
                disabled={uploading || disabled}
                onClick={() => fileRef.current.click()}
                aria-label="Attach files; up to 5 images per message"
                title="Attach PDF, PNG/JPG image, or Word DOCX. Up to 5 images per message."
            >
                {uploading ? "Working..." : "📎"}
            </button>
        </>
    );
}

export default FileUpload;
