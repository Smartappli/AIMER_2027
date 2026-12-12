// Update the roster without interrupting an owner's dataset form.
async function updateStudy() {
    const current = document.getElementById("study-progress");
    try {
        if (!current || document.hidden) return;
        const response = await fetch(window.location.href, {credentials: "same-origin", cache: "no-store"});
        if (!response.ok || response.redirected) return;
        const page = new DOMParser().parseFromString(await response.text(), "text/html");
        const updated = page.getElementById("study-progress");
        const csrfField = 'input[type="hidden"][name="csrfmiddlewaretoken"]';
        const csrf = updated?.querySelector(csrfField);
        if (csrf) {
            // Django masks the same page token anew on each render. Keep forms current in place.
            for (const field of current.querySelectorAll(csrfField)) field.value = csrf.value;
        }
        if (updated && !current.isEqualNode(updated)) {
            const focused = current.contains(document.activeElement) ? document.activeElement.id : null;
            current.replaceWith(updated);
            if (focused) (document.getElementById(focused) || updated).focus({preventScroll: true});
        }
        const form = document.getElementById("study-training");
        const next = page.getElementById("study-training");
        if (form && next && form.dataset.available !== next.dataset.available) form.replaceWith(next);
    } catch (error) {
        if (!(error instanceof TypeError)) throw error;
    } finally {
        window.setTimeout(updateStudy, 5000);
    }
}
window.setTimeout(updateStudy, 5000);
