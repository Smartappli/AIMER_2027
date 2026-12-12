import {setRefreshInterrupted} from "./refresh-status.js";

// Update the roster without interrupting an owner's dataset form.
async function updateStudy() {
    const current = document.getElementById("study-progress");
    try {
        if (!current || document.hidden) return;
        const response = await fetch(window.location.href, {credentials: "same-origin", cache: "no-store"});
        if (!response.ok || response.redirected) {
            setRefreshInterrupted(true);
            return;
        }
        const page = new DOMParser().parseFromString(await response.text(), "text/html");
        const updated = page.getElementById("study-progress");
        if (!updated) {
            setRefreshInterrupted(true);
            return;
        }
        if (!current.isEqualNode(updated)) {
            const focused = current.contains(document.activeElement) ? document.activeElement.id : null;
            current.replaceWith(updated);
            if (focused) (document.getElementById(focused) || updated).focus({preventScroll: true});
        }
        const form = document.getElementById("study-training");
        const next = page.getElementById("study-training");
        if (form && next && form.dataset.available !== next.dataset.available) form.replaceWith(next);
        setRefreshInterrupted(false);
    } catch (error) {
        if (!(error instanceof TypeError)) throw error;
        setRefreshInterrupted(true);
    } finally {
        window.setTimeout(updateStudy, 5000);
    }
}
window.setTimeout(updateStudy, 5000);
