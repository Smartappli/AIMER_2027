const retryForm = document.getElementById("generation-retry");
const updateButton = retryForm?.querySelector('button[type="button"]');
const retryHint = retryForm?.querySelector(".generation-fallback");
const expires = Date.now() + 300_000;
const pollDelay = 3000;
let failureDelay = pollDelay;

function showUnavailable() {
    retryForm.querySelector("[role=status]").textContent = retryForm.dataset.unavailable;
    if (retryHint) retryHint.hidden = false;
}

function readingContent(result) {
    const snapshot = document.createDocumentFragment();
    for (const child of result.childNodes) {
        if (child.id === "generation-retry") continue;
        if (child.nodeType === Node.TEXT_NODE && !child.textContent.trim()) continue;
        snapshot.append(child.cloneNode(true));
    }
    for (const disclosure of snapshot.querySelectorAll("details[open]")) {
        disclosure.open = false;
    }
    return snapshot;
}

function scheduleRetry(transient = false) {
    const delay = transient ? failureDelay : pollDelay;
    failureDelay = transient ? Math.min(15000, delay * 2) : pollDelay;
    if (Date.now() + delay >= expires) {
        showUnavailable();
        return;
    }
    window.setTimeout(resumeGeneration, delay);
}

async function resumeGeneration() {
    const remaining = expires - Date.now();
    if (remaining <= 0) {
        showUnavailable();
        return;
    }
    try {
        const reply = await fetch(retryForm.action, {
            method: "POST",
            body: new FormData(retryForm),
            credentials: "same-origin",
            cache: "no-store",
            signal: AbortSignal.timeout(remaining),
        });
        if (reply.status === 202 || reply.status >= 500) {
            scheduleRetry(reply.status >= 500);
            return;
        }
        if (reply.ok && !reply.redirected) {
            const page = new DOMParser().parseFromString(await reply.text(), "text/html");
            const result = page.getElementById("public-evidence");
            const heading = result?.querySelector(":scope > h2");
            if (heading && !result.querySelector("#generation-retry")) {
                const current = retryForm.parentElement;
                const status = retryForm.querySelector("[role=status]");
                if (readingContent(current).isEqualNode(readingContent(result))) {
                    current.dataset.generationStatus = result.dataset.generationStatus;
                    current.dataset.route = result.dataset.route;
                    status.textContent = retryForm.dataset.current;
                    return;
                }
                updateButton.addEventListener("click", () => {
                    current.replaceWith(result);
                    heading.tabIndex = -1;
                    heading.focus();
                }, {once: true});
                updateButton.hidden = false;
                status.textContent = retryForm.dataset.ready;
                return;
            }
        }
    } catch (error) {
        if (error instanceof TypeError) {
            scheduleRetry(true);
            return;
        }
        if (error.name !== "TimeoutError") throw error;
    }
    showUnavailable();
}

if (updateButton && retryHint) {
    retryHint.hidden = true;
    scheduleRetry();
} else if (retryForm) {
    showUnavailable();
}
