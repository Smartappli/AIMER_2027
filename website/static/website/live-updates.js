export function startLiveUpdates(update, initialDelay, nextDelay) {
    const toggle = document.getElementById("refresh-toggle");
    const status = document.getElementById("refresh-status");
    const pauseLabel = toggle.textContent;
    let paused = false;
    let lastStatus = "current";
    let activeRequest;
    let timer;

    function showStatus(state, message) {
        if (state !== lastStatus) {
            lastStatus = state;
            status.textContent = message;
        }
    }

    async function poll() {
        const request = new AbortController();
        activeRequest = request;
        const deadline = window.setTimeout(() => request.abort(), 30_000);
        try {
            const updated = await update(request.signal);
            if (updated && !request.signal.aborted) showStatus("current", status.dataset.restored);
        } catch {
            if (activeRequest === request) showStatus("interrupted", status.dataset.interrupted);
        } finally {
            window.clearTimeout(deadline);
            if (activeRequest === request) {
                activeRequest = null;
                timer = window.setTimeout(poll, nextDelay());
            }
        }
    }

    toggle.addEventListener("click", () => {
        paused = !paused;
        toggle.textContent = paused ? toggle.dataset.resume : pauseLabel;
        if (paused) {
            window.clearTimeout(timer);
            activeRequest?.abort();
            activeRequest = null;
            showStatus("paused", "");
        } else {
            void poll();
        }
    });
    toggle.hidden = false;
    timer = window.setTimeout(poll, initialDelay);
}
