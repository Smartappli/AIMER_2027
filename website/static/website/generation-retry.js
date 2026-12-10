// Only the public result is updated. Private KB citations and uploaded profiles stay on the page.
const retryForm = document.getElementById("generation-retry");
const expires = Date.now() + 300_000;

async function resumeGeneration() {
    try {
        const reply = await fetch(retryForm.action, {
            method: "POST",
            body: new FormData(retryForm),
            credentials: "same-origin",
            cache: "no-store",
        });
        if (reply.status === 202 && Date.now() < expires) {
            window.setTimeout(resumeGeneration, 3000);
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
        if (!(error instanceof TypeError)) throw error;
    }
    retryForm.querySelector("[role=status]").textContent = retryForm.dataset.unavailable;
}

if (retryForm) window.setTimeout(resumeGeneration, 3000);
