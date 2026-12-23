(function () {
    "use strict";

    const API_PATH_PREFIX = "/api/v1/";
    const originalFetch = window.fetch.bind(window);
    let tokenPrompt = null;

    function isProtectedApiRequest(input) {
        try {
            const rawUrl = typeof input === "string" ? input : input.url;
            return new URL(rawUrl, window.location.href)
                .pathname.startsWith(API_PATH_PREFIX);
        } catch {
            return false;
        }
    }

    function currentToken() {
        try {
            return sessionStorage.getItem("atul_api_token") || "";
        } catch {
            return "";
        }
    }

    function askForToken() {
        if (!tokenPrompt) {
            tokenPrompt = Promise.resolve().then(() => {
                const entered = window.prompt(
                    "This ATUL API requires an operator bearer token. Enter API_AUTH_TOKEN:"
                );
                const token = (entered || "").trim();
                if (token) {
                    try {
                        sessionStorage.setItem("atul_api_token", token);
                    } catch {
                        // Continue with the token for this page session only.
                    }
                }
                return token;
            }).finally(() => {
                tokenPrompt = null;
            });
        }
        return tokenPrompt;
    }

    window.fetch = async function (input, init) {
        if (!isProtectedApiRequest(input)) {
            return originalFetch(input, init);
        }

        const options = init || {};
        const originalHeaders = options.headers
            || (input instanceof Request ? input.headers : undefined);

        async function send(token) {
            const headers = new Headers(originalHeaders || {});
            if (token) {
                headers.set("Authorization", "Bearer " + token);
            }
            const requestInput = input instanceof Request ? input.clone() : input;
            return originalFetch(requestInput, {
                ...options,
                headers
            });
        }

        let response = await send(currentToken());
        if (response.status !== 401) {
            return response;
        }

        try {
            sessionStorage.removeItem("atul_api_token");
        } catch {
            // No persistent token was available.
        }

        const token = await askForToken();
        if (!token) {
            return response;
        }

        response = await send(token);
        if (response.status === 401) {
            try {
                sessionStorage.removeItem("atul_api_token");
            } catch {
                // Ignore unavailable session storage.
            }
        }
        return response;
    };
})();
