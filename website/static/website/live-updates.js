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
        try {
            const updated = await update(request.signal);
            if (updated && !request.signal.aborted) showStatus("current", status.dataset.restored);
        } catch {
            if (!request.signal.aborted) showStatus("interrupted", status.dataset.interrupted);
        } finally {
            if (!request.signal.aborted) timer = window.setTimeout(poll, nextDelay());
        }
    }

    toggle.addEventListener("click", () => {
        paused = !paused;
        toggle.textContent = paused ? toggle.dataset.resume : pauseLabel;
        if (paused) {
            window.clearTimeout(timer);
            activeRequest?.abort();
            showStatus("paused", "");
        } else {
            void poll();
        }
    });
    toggle.hidden = false;
    timer = window.setTimeout(poll, initialDelay);
}
