const API_BASE_URL = window.EGMA_CONFIG.API_BASE_URL.replace(/\/$/, "");
const CSRF_STORAGE_KEY = "egmaCsrfToken";
const PUBLIC_AUTH_PATHS = new Set([
    "/api/auth/login",
    "/api/auth/forgot-password",
    "/api/auth/reset-password"
]);


function getCsrfToken() {
    const cookie = document.cookie
        .split(";")
        .map(value => value.trim())
        .find(value => value.startsWith("egma_csrf="));

    return cookie
        ? decodeURIComponent(cookie.slice("egma_csrf=".length))
        : sessionStorage.getItem(CSRF_STORAGE_KEY);
}


class APIError extends Error {
    constructor(message, statusCode) {
        super(message);
        this.name = "APIError";
        this.statusCode = statusCode;
    }
}


async function apiRequest(path, options = {}) {
    const method = (options.method || "GET").toUpperCase();
    const headers = {
        Accept: "application/json",
        ...options.headers
    };

    const requestOptions = {
        ...options,
        method,
        headers,
        credentials: "include"
    };

    if (options.body !== undefined) {
        headers["Content-Type"] = "application/json";
        requestOptions.body = JSON.stringify(options.body);
    }

    if (["POST", "PUT", "PATCH", "DELETE"].includes(method) && !PUBLIC_AUTH_PATHS.has(path)) {
        const csrfToken = getCsrfToken();
        if (csrfToken) {
            headers["X-CSRF-Token"] = csrfToken;
        }
    }

    let response;
    try {
        response = await fetch(`${API_BASE_URL}${path}`, requestOptions);
    } catch (error) {
        if (error.name === "AbortError") {
            throw error;
        }
        throw new APIError("Cannot reach the EGMA API. Check that the backend is running.", 0);
    }

    const responseText = response.status === 204 ? "" : await response.text();
    let responseData = null;
    if (responseText) {
        try {
            responseData = JSON.parse(responseText);
        } catch {
            responseData = { detail: responseText };
        }
    }

    if (!response.ok) {
        const detail = responseData?.detail;
        const message = Array.isArray(detail)
            ? detail.map(item => item.msg || "Invalid request").join("; ")
            : detail || `Request failed (${response.status})`;
        throw new APIError(message, response.status);
    }

    return responseData;
}
