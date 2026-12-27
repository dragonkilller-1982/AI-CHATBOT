const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function errorMessage(detail, status) {
    if (typeof detail === "string") {
        return detail;
    }
    if (Array.isArray(detail)) {
        return detail
            .map((item) => {
                const field = Array.isArray(item.loc)
                    ? item.loc[item.loc.length - 1]
                    : null;
                return `${field ? `${field}: ` : ""}${item.msg || "Invalid value"}`;
            })
            .join("\n");
    }
    if (detail && typeof detail === "object") {
        return Object.entries(detail)
            .map(([field, value]) => `${field}: ${value}`)
            .join("\n");
    }
    return `Request failed (${status}).`;
}

async function request(path, { token, body, ...options } = {}) {
    const headers = new Headers(options.headers);
    let requestBody = body;

    if (token) {
        headers.set("Authorization", `Bearer ${token}`);
    }

    if (body !== undefined && !(body instanceof FormData)) {
        headers.set("Content-Type", "application/json");
        requestBody = JSON.stringify(body);
    }

    let response;
    try {
        response = await fetch(`${API_URL}${path}`, {
            ...options,
            headers,
            body: requestBody,
        });
    } catch {
        throw new Error("Unable to connect to the server. Please check that the backend is running.");
    }

    let data;
    try {
        data = await response.json();
    } catch {
        if (response.ok) {
            throw new Error("The server returned an invalid response.");
        }
    }

    if (!response.ok) {
        const error = new Error(errorMessage(data?.detail, response.status));
        error.status = response.status;
        throw error;
    }

    return data;
}

export function login(email, password) {
    return request("/api/auth/login", {
        method: "POST",
        body: { email, password },
    });
}

export function register(name, email, password) {
    return request("/api/auth/register/request-otp", {
        method: "POST",
        body: { name, email, password },
    });
}

export function verifyRegistrationOTP(email, otp) {
    return request("/api/auth/register/verify-otp", {
        method: "POST",
        body: { email, otp },
    });
}

export function getCurrentUser(token) {
    return request("/api/auth/me", { token });
}

export function getConversations(token) {
    return request("/api/threads/", { token });
}

export function getConversationMessages(threadId, token) {
    return request(`/api/threads/${encodeURIComponent(threadId)}/messages`, {
        token,
    });
}

export function createConversation(token) {
    return request("/api/threads/", {
        method: "POST",
        token,
    });
}

export async function sendChatMessage(
    threadId,
    message,
    token,
    uploadedFileIds = [],
    onToken = () => {}
) {
    const headers = new Headers({
        "Content-Type": "application/json",
        Accept: "application/x-ndjson",
    });
    if (token) {
        headers.set("Authorization", `Bearer ${token}`);
    }

    let response;
    try {
        response = await fetch(`${API_URL}/api/chat`, {
            method: "POST",
            headers,
            body: JSON.stringify({
                thread_id: threadId,
                message,
                uploaded_file_ids: uploadedFileIds,
            }),
        });
    } catch {
        throw new Error("Unable to connect to the server. Please check that the backend is running.");
    }

    if (!response.ok) {
        let data;
        try {
            data = await response.json();
        } catch {
            data = null;
        }
        throw new Error(errorMessage(data?.detail, response.status));
    }
    if (!response.body) {
        throw new Error("The server did not provide a response stream.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let result = null;

    const handleLine = (line) => {
        if (!line.trim()) {
            return;
        }

        let event;
        try {
            event = JSON.parse(line);
        } catch {
            throw new Error("The server sent an invalid chat stream.");
        }

        if (event.type === "token" && typeof event.text === "string") {
            onToken(event.text);
        } else if (event.type === "error") {
            throw new Error(event.message || "The chat response failed.");
        } else if (event.type === "done") {
            result = event;
        }
    };

    while (true) {
        const { value, done } = await reader.read();
        buffer += decoder.decode(value, { stream: !done });
        const lines = buffer.split(/\r?\n/);
        buffer = lines.pop() || "";
        lines.forEach(handleLine);

        if (done) {
            break;
        }
    }

    if (buffer.trim()) {
        handleLine(buffer);
    }
    if (!result) {
        throw new Error("The chat stream ended before the response was complete.");
    }
    return result;
}

export function uploadFiles(threadId, files, token) {
    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));

    return request(`/api/upload/${threadId}`, {
        method: "POST",
        token,
        body: formData,
    });
}
