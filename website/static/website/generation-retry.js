// Only the public result is updated. Private KB citations and uploaded profiles stay on the page.
const retryForm = document.getElementById("generation-retry");
const expires = Date.now() + 300_000;
const pollDelay = 3000;
let failureDelay = pollDelay;

function showUnavailable() {
    retryForm.querySelector("[role=status]").textContent = retryForm.dataset.unavailable;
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
            if (result) {
                document.getElementById("public-evidence").replaceWith(result);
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

if (retryForm) scheduleRetry();
