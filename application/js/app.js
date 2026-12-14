const ORDER_STATUSES = ["New", "Processing", "Dispatched", "Delivered", "Cancelled"];
const LENS_TYPES = ["Single Vision", "Progressive", "Bifocal", "Office"];

const state = {
    page: 1,
    pageSize: 10,
    search: "",
    lensType: "",
    status: "",
    sortBy: "orderId",
    sortOrder: "asc"
};

let listRequestController = null;
let searchDebounceTimer = null;
let activeModal = null;
let modalTrigger = null;
let modalTriggerOrderId = null;
let redirectingToLogin = false;
let noticeTimer = null;


function formatTimestamp(value) {
    return new Date(value).toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        hour12: true
    });
}


function showNotice(message, success = false) {
    const notice = document.getElementById("dashboardError");
    notice.textContent = message;
    notice.classList.toggle("success-notice", success);
    notice.hidden = !message;

    window.clearTimeout(noticeTimer);
    if (message && success) {
        noticeTimer = window.setTimeout(() => {
            notice.hidden = true;
        }, 4000);
    }
}


function showLoginPage() {
    if (redirectingToLogin) {
        return;
    }
    redirectingToLogin = true;
    sessionStorage.removeItem(CSRF_STORAGE_KEY);
    window.location.replace("login.html");
}


function handleAPIError(error) {
    if (error.statusCode === 401) {
        showLoginPage();
        return;
    }
    showNotice(error.message || "The request could not be completed.");
}


function setLoading(isLoading) {
    document.getElementById("tableLoader").hidden = !isLoading;
}


function renderEmptyRow(message) {
    const tableBody = document.getElementById("ordersTableBody");
    tableBody.replaceChildren();

    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 6;
    cell.className = "no-results";
    cell.textContent = message;
    row.appendChild(cell);
    tableBody.appendChild(row);
}


function renderOrders(orders) {
    const tableBody = document.getElementById("ordersTableBody");
    tableBody.replaceChildren();

    if (!orders.length) {
        renderEmptyRow("No orders found");
        return;
    }

    orders.forEach(order => {
        const row = document.createElement("tr");

        const orderIdCell = document.createElement("td");
        orderIdCell.textContent = order.orderId;
        row.appendChild(orderIdCell);

        const lensTypeCell = document.createElement("td");
        lensTypeCell.textContent = order.lensType;
        row.appendChild(lensTypeCell);

        const statusCell = document.createElement("td");
        const statusBadge = document.createElement("span");
        statusBadge.classList.add("status", order.status.toLowerCase());
        statusBadge.textContent = order.status;
        statusCell.appendChild(statusBadge);
        row.appendChild(statusCell);

        const storeCell = document.createElement("td");
        storeCell.textContent = order.store;
        row.appendChild(storeCell);

        const timestampCell = document.createElement("td");
        timestampCell.textContent = formatTimestamp(order.timestamp);
        row.appendChild(timestampCell);

        const actionCell = document.createElement("td");
        const viewButton = document.createElement("button");
        viewButton.type = "button";
        viewButton.className = "view-order-btn";
        viewButton.dataset.orderId = order.orderId;
        viewButton.textContent = "View";
        actionCell.appendChild(viewButton);
        row.appendChild(actionCell);

        tableBody.appendChild(row);
    });
}


function createPageButton(label, page, { disabled = false, active = false } = {}) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.disabled = disabled;
    if (active) {
        button.classList.add("active-page");
        button.setAttribute("aria-current", "page");
    }
    button.addEventListener("click", () => {
        state.page = page;
        void loadOrders();
    });
    return button;
}


function renderPaginationControls(response) {
    const controls = document.getElementById("paginationControls");
    controls.replaceChildren();

    const totalPages = response.totalPages;
    const currentPage = response.page;
    const visiblePages = new Set([
        1,
        totalPages,
        currentPage - 1,
        currentPage,
        currentPage + 1
    ]);
    const pages = [...visiblePages]
        .filter(page => page >= 1 && page <= totalPages)
        .sort((left, right) => left - right);

    controls.appendChild(createPageButton("Previous", currentPage - 1, {
        disabled: currentPage <= 1
    }));

    let previousPage = 0;
    pages.forEach(page => {
        if (previousPage && page - previousPage > 1) {
            const ellipsis = document.createElement("span");
            ellipsis.className = "page-ellipsis";
            ellipsis.textContent = "...";
            controls.appendChild(ellipsis);
        }
        controls.appendChild(createPageButton(String(page), page, {
            active: page === currentPage
        }));
        previousPage = page;
    });

    controls.appendChild(createPageButton("Next", currentPage + 1, {
        disabled: currentPage >= totalPages || totalPages === 0
    }));

    const firstItem = response.total === 0 ? 0 : ((currentPage - 1) * response.pageSize) + 1;
    const lastItem = Math.min(currentPage * response.pageSize, response.total);
    document.getElementById("paginationInfo").textContent =
        response.total === 0
            ? "Showing 0 of 0 orders"
            : `Showing ${firstItem}-${lastItem} of ${response.total} orders`;
}


function updateSortIndicators() {
    document.querySelectorAll(".sort-button").forEach(button => {
        const indicator = button.querySelector("span");
        const selected = button.dataset.sort === state.sortBy;
        indicator.textContent = selected
            ? (state.sortOrder === "asc" ? "▲" : "▼")
            : "";
        button.setAttribute("aria-sort", selected
            ? (state.sortOrder === "asc" ? "ascending" : "descending")
            : "none");
    });
}


async function loadOrders() {
    const searchInput = document.getElementById("searchOrder").value;
    const searchError = document.getElementById("searchError");
    const validationPattern = /^[A-Za-z0-9]*(?: [A-Za-z0-9]*)?$/;
    const validSearch = searchInput.length <= 100 && validationPattern.test(searchInput);

    document.getElementById("clearSearch").hidden = searchInput.length === 0;
    if (!validSearch) {
        listRequestController?.abort();
        listRequestController = null;
        setLoading(false);
        searchError.textContent =
            "Use letters or numbers and at most one space (maximum 100 characters).";
        document.getElementById("orderCount").textContent = "Invalid input";
        document.getElementById("paginationControls").replaceChildren();
        document.getElementById("paginationInfo").textContent = "Showing 0 of 0 orders";
        renderEmptyRow("Invalid search input");
        return;
    }

    searchError.textContent = "";
    state.search = searchInput.trim().replaceAll(" ", "");
    listRequestController?.abort();
    listRequestController = new AbortController();
    const requestController = listRequestController;

    const query = new URLSearchParams({
        page: String(state.page),
        pageSize: String(state.pageSize),
        sortBy: state.sortBy,
        sortOrder: state.sortOrder
    });
    if (state.search) query.set("search", state.search);
    if (state.lensType) query.set("lensType", state.lensType);
    if (state.status) query.set("status", state.status);

    setLoading(true);
    try {
        const response = await apiRequest(`/api/orders?${query}`, {
            signal: requestController.signal
        });
        if (requestController !== listRequestController) return;

        renderOrders(response.items);
        document.getElementById("orderCount").textContent = `${response.total} orders`;
        renderPaginationControls(response);
        updateSortIndicators();
    } catch (error) {
        if (error.name === "AbortError" || requestController !== listRequestController) return;
        renderEmptyRow("Orders could not be loaded");
        handleAPIError(error);
    } finally {
        if (requestController === listRequestController) {
            setLoading(false);
        }
    }
}


async function loadSummary() {
    const summary = await apiRequest("/api/orders/summary");
    document.getElementById("totalOrders").textContent = summary.totalOrders;
    document.getElementById("newOrders").textContent = summary.newOrders;
    document.getElementById("processingOrders").textContent = summary.processingOrders;
    document.getElementById("deliveredOrders").textContent = summary.deliveredOrders;
}


function addDetailItem(container, labelText, value) {
    const item = document.createElement("div");
    item.className = "detail-item";

    const label = document.createElement("span");
    label.className = "detail-label";
    label.textContent = labelText;

    const content = document.createElement("span");
    content.className = "detail-value";
    content.textContent = value;

    item.append(label, content);
    container.appendChild(item);
}


function addSelectField(container, id, labelText, values, selectedValue) {
    const item = document.createElement("div");
    item.className = "detail-item";
    const label = document.createElement("label");
    label.className = "detail-label";
    label.htmlFor = id;
    label.textContent = labelText;

    const select = document.createElement("select");
    select.id = id;
    values.forEach(value => {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;
        option.selected = value === selectedValue;
        select.appendChild(option);
    });

    item.append(label, select);
    container.appendChild(item);
    return select;
}


function addInputField(container, id, labelText, value) {
    const item = document.createElement("div");
    item.className = "detail-item";
    const label = document.createElement("label");
    label.className = "detail-label";
    label.htmlFor = id;
    label.textContent = labelText;

    const input = document.createElement("input");
    input.id = id;
    input.type = "text";
    input.maxLength = 120;
    input.value = value;
    input.required = true;

    item.append(label, input);
    container.appendChild(item);
    return input;
}


function renderOrderDetails(order) {
    const content = document.getElementById("orderDetailsContent");
    content.replaceChildren();

    const fields = document.createElement("div");
    fields.className = "order-details-content";
    addDetailItem(fields, "Order ID", order.orderId);
    const lensSelect = addSelectField(fields, "editLensType", "Lens Type", LENS_TYPES, order.lensType);
    const storeInput = addInputField(fields, "editStore", "Store", order.store);
    const statusSelect = addSelectField(
        fields,
        "editOrderStatus",
        "Order Status",
        ORDER_STATUSES,
        order.status
    );
    addDetailItem(fields, "Timestamp", formatTimestamp(order.timestamp));
    content.appendChild(fields);

    const actions = document.createElement("div");
    actions.className = "modal-actions";
    const saveDetails = document.createElement("button");
    saveDetails.type = "button";
    saveDetails.className = "primary-button";
    saveDetails.textContent = "Save order details";
    saveDetails.addEventListener("click", () => {
        void saveOrderDetails(order.orderId, lensSelect.value, storeInput.value);
    });

    const saveStatus = document.createElement("button");
    saveStatus.type = "button";
    saveStatus.className = "secondary-button";
    saveStatus.textContent = "Update status";
    saveStatus.addEventListener("click", () => {
        void saveOrderStatus(order.orderId, statusSelect.value);
    });
    actions.append(saveDetails, saveStatus);
    content.appendChild(actions);

    const historySection = document.createElement("section");
    historySection.className = "status-history";
    const historyHeading = document.createElement("h3");
    historyHeading.textContent = "Status history";
    historySection.appendChild(historyHeading);

    if (!order.statusHistory.length) {
        const emptyHistory = document.createElement("p");
        emptyHistory.textContent = "No status changes recorded.";
        historySection.appendChild(emptyHistory);
    } else {
        const historyList = document.createElement("ul");
        order.statusHistory.forEach(change => {
            const item = document.createElement("li");
            const transition = change.oldStatus
                ? `${change.oldStatus} → ${change.newStatus}`
                : `Created as ${change.newStatus}`;
            item.textContent = `${transition} · ${formatTimestamp(change.changedAt)} · ${change.changedBy}`;
            historyList.appendChild(item);
        });
        historySection.appendChild(historyList);
    }
    content.appendChild(historySection);
}


function setOrderDetailsError(message) {
    const errorElement = document.getElementById("orderDetailsError");
    errorElement.textContent = message;
    errorElement.hidden = !message;
}


function setCreateOrderError(message) {
    const errorElement = document.getElementById("createOrderError");
    errorElement.textContent = message;
    errorElement.hidden = !message;
}


function showModal(modal, trigger, orderId = null) {
    activeModal = modal;
    modalTrigger = trigger;
    modalTriggerOrderId = orderId;
    modal.hidden = false;
    const firstControl = modal.querySelector("input, select, button");
    firstControl?.focus();
}


function closeModal() {
    if (!activeModal) return;
    const closingModal = activeModal;
    closingModal.hidden = true;

    if (closingModal.id === "createOrderModal") {
        document.getElementById("createOrderForm").reset();
        setCreateOrderError("");
    } else if (closingModal.id === "orderDetailsModal") {
        setOrderDetailsError("");
    }

    if (modalTrigger?.isConnected) {
        modalTrigger.focus();
    } else if (modalTriggerOrderId) {
        const refreshedTrigger = document.querySelector(
            `.view-order-btn[data-order-id="${CSS.escape(modalTriggerOrderId)}"]`
        );
        refreshedTrigger?.focus();
    }
    activeModal = null;
    modalTrigger = null;
    modalTriggerOrderId = null;
}


async function openOrderDetails(orderId, trigger) {
    showNotice("");
    setOrderDetailsError("");
    try {
        const order = await apiRequest(`/api/orders/${encodeURIComponent(orderId)}`);
        renderOrderDetails(order);
        showModal(document.getElementById("orderDetailsModal"), trigger, orderId);
    } catch (error) {
        handleAPIError(error);
    }
}


async function reloadOrderDetails(orderId, { preserveEdits = false, preserveStatus = false } = {}) {
    const previousLens = document.getElementById("editLensType")?.value;
    const previousStore = document.getElementById("editStore")?.value;
    const previousStatus = document.getElementById("editOrderStatus")?.value;

    const order = await apiRequest(`/api/orders/${encodeURIComponent(orderId)}`);
    renderOrderDetails(order);

    if (preserveEdits) {
        const lensSelect = document.getElementById("editLensType");
        const storeInput = document.getElementById("editStore");
        if (lensSelect && previousLens !== undefined) lensSelect.value = previousLens;
        if (storeInput && previousStore !== undefined) storeInput.value = previousStore;
    }
    if (preserveStatus) {
        const statusSelect = document.getElementById("editOrderStatus");
        if (statusSelect && previousStatus !== undefined) statusSelect.value = previousStatus;
    }
}


async function saveOrderDetails(orderId, lensType, store) {
    setOrderDetailsError("");
    if (!store.trim()) {
        setOrderDetailsError("Store is required.");
        document.getElementById("editStore")?.focus();
        return;
    }
    try {
        await apiRequest(`/api/orders/${encodeURIComponent(orderId)}`, {
            method: "PATCH",
            body: { lensType, store: store.trim() }
        });
        await Promise.all([
            reloadOrderDetails(orderId, { preserveStatus: true }),
            loadOrders()
        ]);
        showNotice("Order details saved.", true);
    } catch (error) {
        if (error.statusCode === 401) {
            showLoginPage();
            return;
        }
        setOrderDetailsError(error.message || "The request could not be completed.");
    }
}


async function saveOrderStatus(orderId, status) {
    setOrderDetailsError("");
    try {
        await apiRequest(`/api/orders/${encodeURIComponent(orderId)}/status`, {
            method: "PATCH",
            body: { status }
        });
        await Promise.all([
            reloadOrderDetails(orderId, { preserveEdits: true }),
            loadOrders(),
            loadSummary()
        ]);
        showNotice("Order status updated.", true);
    } catch (error) {
        if (error.statusCode === 401) {
            showLoginPage();
            return;
        }
        setOrderDetailsError(error.message || "The request could not be completed.");
    }
}


async function createOrder(event) {
    event.preventDefault();
    const error = document.getElementById("createOrderError");
    error.hidden = true;

    const form = event.currentTarget;
    const submitButton = form.querySelector("[type='submit']");
    submitButton.disabled = true;
    let order;
    try {
        const store = document.getElementById("createStore").value.trim();
        if (!store) {
            error.textContent = "Store is required.";
            error.hidden = false;
            return;
        }

        order = await apiRequest("/api/orders", {
            method: "POST",
            body: {
                lensType: document.getElementById("createLensType").value,
                store
            }
        });
    } catch (requestError) {
        if (requestError.statusCode === 401) {
            showLoginPage();
        } else {
            error.textContent = requestError.message;
            error.hidden = false;
        }
        return;
    } finally {
        submitButton.disabled = false;
    }

    closeModal();
    form.reset();
    document.getElementById("searchOrder").value = order.orderId;
    document.getElementById("clearSearch").hidden = false;
    document.getElementById("lensFilter").value = "";
    document.getElementById("statusFilter").value = "";
    state.search = order.orderId;
    state.lensType = "";
    state.status = "";
    state.page = 1;
    showNotice(`${order.orderId} created.`, true);
    try {
        await Promise.all([loadOrders(), loadSummary()]);
    } catch (error) {
        handleAPIError(error);
    }
}


function scheduleOrderSearch() {
    state.page = 1;
    document.getElementById("clearSearch").hidden =
        document.getElementById("searchOrder").value.length === 0;
    window.clearTimeout(searchDebounceTimer);
    searchDebounceTimer = window.setTimeout(() => void loadOrders(), 250);
}


function bindEvents() {
    document.getElementById("searchOrder").addEventListener("input", scheduleOrderSearch);
    document.getElementById("clearSearch").addEventListener("click", () => {
        document.getElementById("searchOrder").value = "";
        document.getElementById("searchOrder").focus();
        state.page = 1;
        void loadOrders();
    });

    document.getElementById("lensFilter").addEventListener("change", event => {
        state.lensType = event.target.value;
        state.page = 1;
        void loadOrders();
    });
    document.getElementById("statusFilter").addEventListener("change", event => {
        state.status = event.target.value;
        state.page = 1;
        void loadOrders();
    });
    document.getElementById("pageSize").addEventListener("change", event => {
        state.pageSize = Number(event.target.value);
        state.page = 1;
        void loadOrders();
    });
    document.getElementById("clearFilters").addEventListener("click", () => {
        document.getElementById("searchOrder").value = "";
        document.getElementById("lensFilter").value = "";
        document.getElementById("statusFilter").value = "";
        state.search = "";
        state.lensType = "";
        state.status = "";
        state.page = 1;
        void loadOrders();
    });

    document.querySelectorAll(".sort-button").forEach(button => {
        button.addEventListener("click", () => {
            if (state.sortBy === button.dataset.sort) {
                state.sortOrder = state.sortOrder === "asc" ? "desc" : "asc";
            } else {
                state.sortBy = button.dataset.sort;
                state.sortOrder = "asc";
            }
            state.page = 1;
            void loadOrders();
        });
    });

    document.getElementById("ordersTableBody").addEventListener("click", event => {
        const button = event.target.closest(".view-order-btn");
        if (button) void openOrderDetails(button.dataset.orderId, button);
    });

    document.getElementById("closeModal").addEventListener("click", closeModal);
    document.getElementById("closeCreateOrderModal").addEventListener("click", closeModal);
    document.getElementById("orderDetailsModal").addEventListener("click", event => {
        if (event.target === event.currentTarget) closeModal();
    });
    document.getElementById("createOrderModal").addEventListener("click", event => {
        if (event.target === event.currentTarget) closeModal();
    });

    document.getElementById("createOrderButton").addEventListener("click", event => {
        showNotice("");
        setCreateOrderError("");
        showModal(document.getElementById("createOrderModal"), event.currentTarget);
    });
    document.getElementById("createOrderForm").addEventListener("submit", createOrder);

    document.getElementById("logoutButton").addEventListener("click", async () => {
        try {
            await apiRequest("/api/auth/logout", { method: "POST" });
        } catch (error) {
            if (error.statusCode !== 401) showNotice(error.message);
        } finally {
            sessionStorage.removeItem(CSRF_STORAGE_KEY);
            window.location.replace("login.html");
        }
    });

    document.addEventListener("keydown", event => {
        if (!activeModal) return;
        if (event.key === "Escape") {
            closeModal();
            return;
        }
        if (event.key !== "Tab") return;

        const focusable = [...activeModal.querySelectorAll(
            "button:not(:disabled), input:not(:disabled), select:not(:disabled), [tabindex='0']"
        )].filter(element => !element.hidden);
        if (!focusable.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    });
}


async function initializeDashboard() {
    try {
        const admin = await apiRequest("/api/auth/me");
        document.getElementById("adminName").textContent = admin.username;
        document.body.classList.remove("auth-checking");
        bindEvents();
        await Promise.all([loadSummary(), loadOrders()]);
    } catch (error) {
        if (error.statusCode === 401) {
            showLoginPage();
            return;
        }
        document.body.classList.remove("auth-checking");
        handleAPIError(error);
    }
}


initializeDashboard();
