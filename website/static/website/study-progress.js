import {startLiveUpdates} from "./live-updates.js";

// Update the roster without interrupting an owner's dataset form.
async function updateStudy(signal) {
    const current = document.getElementById("study-progress");
    if (!current || document.hidden) return;
    const response = await fetch(window.location.href, {credentials: "same-origin", cache: "no-store", signal});
    if (!response.ok || response.redirected) throw new Error("Study update failed");
    const html = await response.text();
    signal.throwIfAborted();
    const page = new DOMParser().parseFromString(html, "text/html");
    const updated = page.getElementById("study-progress");
    if (!updated) throw new Error("Missing study progress");
    // Django masks the CSRF token on each render. A new mask alone should leave the table intact.
    const csrfField = 'input[type="hidden"][name="csrfmiddlewaretoken"]';
    const csrf = updated.querySelector(csrfField);
    if (csrf) {
        for (const field of current.querySelectorAll(csrfField)) field.value = csrf.value;
    }
    if (!current.isEqualNode(updated)) {
        const focused = current.contains(document.activeElement) ? document.activeElement.id : null;
        current.replaceWith(updated);
        if (focused) (document.getElementById(focused) || updated).focus({preventScroll: true});
    }
    const form = document.getElementById("study-training");
    const next = page.getElementById("study-training");
    if (form && next && form.dataset.available !== next.dataset.available) form.replaceWith(next);
    return true;
}
startLiveUpdates(updateStudy, 5000, () => 5000);
