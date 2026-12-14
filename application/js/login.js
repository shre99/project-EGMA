const REMEMBERED_USERNAME_KEY = "egmaRememberedUsername";

const loginView = document.getElementById("loginView");
const forgotPasswordView = document.getElementById("forgotPasswordView");
const resetPasswordView = document.getElementById("resetPasswordView");

const loginForm = document.getElementById("loginForm");
const usernameInput = document.getElementById("username");
const passwordInput = document.getElementById("password");
const rememberUsernameCheckbox = document.getElementById("rememberUsername");
const loginNotice = document.getElementById("loginNotice");
const loginError = document.getElementById("loginError");
const loginButton = document.getElementById("loginButton");
const loginCapsWarning = document.getElementById("loginCapsWarning");

const forgotPasswordForm = document.getElementById("forgotPasswordForm");
const forgotUsernameInput = document.getElementById("forgotUsername");
const forgotWhatsappInput = document.getElementById("forgotWhatsapp");
const forgotStatus = document.getElementById("forgotStatus");
const forgotError = document.getElementById("forgotError");
const forgotSubmitButton = document.getElementById("forgotSubmitButton");

const resetPasswordForm = document.getElementById("resetPasswordForm");
const resetTokenInput = document.getElementById("resetToken");
const newPasswordInput = document.getElementById("newPassword");
const confirmPasswordInput = document.getElementById("confirmPassword");
const passwordStrengthHint = document.getElementById("passwordStrengthHint");
const resetCapsWarning = document.getElementById("resetCapsWarning");
const resetError = document.getElementById("resetError");
const resetSubmitButton = document.getElementById("resetSubmitButton");


function setBanner(element, message) {
    element.textContent = message;
    element.hidden = !message;
}


function clearAllMessages() {
    setBanner(loginNotice, "");
    setBanner(loginError, "");
    setBanner(forgotStatus, "");
    setBanner(forgotError, "");
    setBanner(resetError, "");
}


function setPasswordVisibility(input, button, visible) {
    input.type = visible ? "text" : "password";
    button.setAttribute("aria-pressed", String(visible));
    button.setAttribute("aria-label", visible ? "Hide password" : "Show password");

    const openIcon = button.querySelector(".eye-open");
    const closedIcon = button.querySelector(".eye-closed");
    if (openIcon && closedIcon) {
        openIcon.hidden = visible;
        closedIcon.hidden = !visible;
    }
}


function resetAllPasswordToggles() {
    document.querySelectorAll("[data-password-toggle]").forEach(button => {
        const target = document.getElementById(button.dataset.passwordToggle);
        if (target) {
            setPasswordVisibility(target, button, false);
        }
    });
}


function showView(viewToShow, focusTarget) {
    [loginView, forgotPasswordView, resetPasswordView].forEach(view => {
        view.hidden = view !== viewToShow;
    });
    resetAllPasswordToggles();
    loginCapsWarning.hidden = true;
    resetCapsWarning.hidden = true;
    focusTarget?.focus();
}


function clearResetTokenQueryParam() {
    const url = new URL(window.location.href);
    if (url.searchParams.has("reset_token")) {
        url.searchParams.delete("reset_token");
        window.history.replaceState({}, "", url.pathname + url.search);
    }
}


function bindPasswordToggles() {
    document.querySelectorAll("[data-password-toggle]").forEach(button => {
        const target = document.getElementById(button.dataset.passwordToggle);
        if (!target) return;

        button.addEventListener("click", () => {
            const currentlyHidden = target.type === "password";
            setPasswordVisibility(target, button, currentlyHidden);
            target.focus();
        });
    });
}


function bindNoSpacesInPasswordField(input, errorBanner) {
    input.addEventListener("keydown", event => {
        if (event.key === " " || event.code === "Space") {
            event.preventDefault();
            setBanner(errorBanner, "Spaces are not allowed in passwords.");
        } else if (errorBanner.textContent === "Spaces are not allowed in passwords.") {
            setBanner(errorBanner, "");
        }
    });

    input.addEventListener("input", () => {
        if (/\s/.test(input.value)) {
            input.value = input.value.replace(/\s+/g, "");
            setBanner(errorBanner, "Spaces are not allowed in passwords.");
        }
    });
}


function bindCapsLockHint(input, warningElement) {
    const updateHint = event => {
        if (typeof event.getModifierState === "function") {
            warningElement.hidden = !event.getModifierState("CapsLock");
        }
    };
    input.addEventListener("keydown", updateHint);
    input.addEventListener("keyup", updateHint);
    input.addEventListener("blur", () => {
        warningElement.hidden = true;
    });
}


function restoreRememberedUsername() {
    const remembered = localStorage.getItem(REMEMBERED_USERNAME_KEY);
    if (remembered) {
        usernameInput.value = remembered;
        rememberUsernameCheckbox.checked = true;
    }
}


function persistRememberedUsername(username) {
    if (rememberUsernameCheckbox.checked && username) {
        localStorage.setItem(REMEMBERED_USERNAME_KEY, username);
    } else {
        localStorage.removeItem(REMEMBERED_USERNAME_KEY);
    }
}


function updatePasswordLengthHint() {
    const length = newPasswordInput.value.length;
    if (length === 0) {
        passwordStrengthHint.textContent = "Use at least 8 characters with no spaces.";
        passwordStrengthHint.classList.remove("success");
        return;
    }
    if (length < 8) {
        const remaining = 8 - length;
        passwordStrengthHint.textContent = `${remaining} more character${remaining === 1 ? "" : "s"} required.`;
        passwordStrengthHint.classList.remove("success");
        return;
    }
    passwordStrengthHint.textContent = "Minimum length met.";
    passwordStrengthHint.classList.add("success");
}


async function redirectIfAuthenticated() {
    try {
        await apiRequest("/api/auth/me");
        window.location.replace("index.html");
    } catch (error) {
        if (error.statusCode !== 401) {
            setBanner(loginError, error.message);
        }
    }
}


async function initializeResetTokenFromUrl() {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("reset_token")?.trim();
    if (!token) {
        return false;
    }

    resetTokenInput.value = token;
    clearAllMessages();
    showView(resetPasswordView, newPasswordInput);

    try {
        const result = await apiRequest(
            `/api/auth/reset-password/validate?token=${encodeURIComponent(token)}`
        );
        if (!result.valid) {
            setBanner(resetError, "This reset link is invalid or has expired. Request a new token.");
        }
    } catch (error) {
        setBanner(resetError, error.message);
    }
    return true;
}


loginForm.addEventListener("submit", async event => {
    event.preventDefault();
    setBanner(loginError, "");
    setBanner(loginNotice, "");

    const username = usernameInput.value.trim();
    const password = passwordInput.value;

    if (!username) {
        setBanner(loginError, "Username is required.");
        usernameInput.focus();
        return;
    }
    if (!password) {
        setBanner(loginError, "Password is required.");
        passwordInput.focus();
        return;
    }
    if (/\s/.test(password)) {
        setBanner(loginError, "Password cannot contain spaces.");
        passwordInput.focus();
        return;
    }

    loginButton.disabled = true;
    loginButton.textContent = "Signing in...";

    try {
        const result = await apiRequest("/api/auth/login", {
            method: "POST",
            body: { username, password }
        });
        persistRememberedUsername(username);
        sessionStorage.setItem(CSRF_STORAGE_KEY, result.csrfToken);
        window.location.replace("index.html");
    } catch (error) {
        setBanner(
            loginError,
            error.statusCode === 401
                ? "Username or password is incorrect."
                : error.message
        );
    } finally {
        loginButton.disabled = false;
        loginButton.textContent = "Sign in";
    }
});


forgotPasswordForm.addEventListener("submit", async event => {
    event.preventDefault();
    setBanner(forgotError, "");
    setBanner(forgotStatus, "");

    const username = forgotUsernameInput.value.trim();
    if (!username) {
        setBanner(forgotError, "Enter your admin username.");
        forgotUsernameInput.focus();
        return;
    }

    const rawWhatsapp = forgotWhatsappInput.value.trim();
    const cleanedWhatsapp = rawWhatsapp.replace(/[\s().-]+/g, "");
    if (cleanedWhatsapp && !/^\+[1-9]\d{7,14}$/.test(cleanedWhatsapp)) {
        setBanner(
            forgotError,
            "Enter a valid WhatsApp number in international format (e.g. +919876543210)."
        );
        forgotWhatsappInput.focus();
        return;
    }

    forgotSubmitButton.disabled = true;
    forgotSubmitButton.textContent = "Generating token...";

    try {
        const payload = { username };
        if (cleanedWhatsapp) {
            payload.whatsappNumber = cleanedWhatsapp;
        }
        const result = await apiRequest("/api/auth/forgot-password", {
            method: "POST",
            body: payload
        });
        const deliveryHint = cleanedWhatsapp
            ? "Check your WhatsApp messages (or backend terminal in local dev)."
            : "Check the backend console for your reset link or token.";
        setBanner(forgotStatus, `${result.message} ${deliveryHint}`);
    } catch (error) {
        setBanner(forgotError, error.message);
    } finally {
        forgotSubmitButton.disabled = false;
        forgotSubmitButton.textContent = "Send reset token";
    }
});


resetPasswordForm.addEventListener("submit", async event => {
    event.preventDefault();
    setBanner(resetError, "");

    const token = resetTokenInput.value.trim();
    const newPassword = newPasswordInput.value;
    const confirmPassword = confirmPasswordInput.value;

    if (!token) {
        setBanner(resetError, "Reset token is required.");
        resetTokenInput.focus();
        return;
    }
    if (/\s/.test(newPassword)) {
        setBanner(resetError, "Password cannot contain spaces.");
        newPasswordInput.focus();
        return;
    }
    if (newPassword.length < 8 || !newPassword.trim()) {
        setBanner(resetError, "New password must be at least 8 non-space characters.");
        newPasswordInput.focus();
        return;
    }
    if (newPassword !== confirmPassword) {
        setBanner(resetError, "Passwords do not match.");
        confirmPasswordInput.focus();
        return;
    }

    resetSubmitButton.disabled = true;
    resetSubmitButton.textContent = "Updating password...";

    try {
        const result = await apiRequest("/api/auth/reset-password", {
            method: "POST",
            body: { token, newPassword }
        });
        resetPasswordForm.reset();
        updatePasswordLengthHint();
        clearResetTokenQueryParam();
        clearAllMessages();
        showView(loginView, passwordInput);
        setBanner(loginNotice, result.message);
    } catch (error) {
        setBanner(resetError, error.message);
    } finally {
        resetSubmitButton.disabled = false;
        resetSubmitButton.textContent = "Update password";
    }
});


document.getElementById("forgotPasswordTrigger").addEventListener("click", () => {
    clearAllMessages();
    if (!forgotUsernameInput.value && usernameInput.value.trim()) {
        forgotUsernameInput.value = usernameInput.value.trim();
    }
    showView(forgotPasswordView, forgotUsernameInput);
});

document.getElementById("openResetTokenView").addEventListener("click", () => {
    clearAllMessages();
    showView(resetPasswordView, resetTokenInput);
});

document.getElementById("backToLoginFromForgot").addEventListener("click", () => {
    clearAllMessages();
    showView(loginView, usernameInput);
});

document.getElementById("backToLoginFromReset").addEventListener("click", () => {
    clearAllMessages();
    clearResetTokenQueryParam();
    showView(loginView, usernameInput);
});

bindPasswordToggles();
bindNoSpacesInPasswordField(passwordInput, loginError);
bindNoSpacesInPasswordField(newPasswordInput, resetError);
bindNoSpacesInPasswordField(confirmPasswordInput, resetError);
newPasswordInput.addEventListener("input", updatePasswordLengthHint);
bindCapsLockHint(passwordInput, loginCapsWarning);
bindCapsLockHint(newPasswordInput, resetCapsWarning);
bindCapsLockHint(confirmPasswordInput, resetCapsWarning);
restoreRememberedUsername();

void (async () => {
    const openedReset = await initializeResetTokenFromUrl();
    if (!openedReset) {
        await redirectIfAuthenticated();
    }
})();
