// Local development runs the API on port 8000. Deployed environments use
// the same origin and route /api to the backend service.
const localHosts = ["localhost", "127.0.0.1"];
const apiBaseUrl = localHosts.includes(window.location.hostname)
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : window.location.origin;

window.EGMA_CONFIG = {
    API_BASE_URL: apiBaseUrl
};
