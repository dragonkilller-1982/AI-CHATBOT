
function ToolStatus({ uploading }) {
    return (
        <div className="tool-status">
            <div className="loader" />
            <span>{uploading ? "Reading attached files..." : "AI is thinking..."}</span>
        </div>
    );
}

export default ToolStatus;
