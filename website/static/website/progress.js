const list = document.getElementById("job-list");
const errorNotice = document.getElementById("jobs-error");
const emptyJobListItem = document.createElement("li");
emptyJobListItem.textContent = list.dataset.empty;

function row(job) {
    const item = document.createElement("li");
    const box = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = job.task;
    const label = document.createElement("small");
    label.textContent = job.total ? `${job.label} · ${job.completed}/${job.total}` : job.label;
    box.append(title, label);
    if (job.resource_label) {
        const resources = document.createElement("small");
        resources.textContent = job.resource_label;
        box.append(resources);
    }
    if (job.state === "running" || job.total) {
        const bar = document.createElement("progress");
        bar.setAttribute("aria-label", job.task);
        if (job.total) { bar.max = job.total; bar.value = job.completed; }
        box.append(bar);
    }
    if (job.download) {
        const link = document.createElement("a");
        link.href = job.download;
        link.textContent = list.dataset.result;
        box.append(link);
    }
    item.append(box);
    return item;
}

async function refresh() {
    try {
        const response = await fetch(list.dataset.url, {cache: "no-store"});
        if (response.status === 403 || response.redirected) { location.reload(); return; }
        if (!response.ok) throw new Error();
        const {jobs, capacity} = await response.json();
        if (capacity) {
            document.getElementById("compute-summary").textContent = capacity.summary;
            const devices = document.getElementById("compute-devices");
            devices.replaceChildren(...(capacity.devices.length ? capacity.devices : [devices.dataset.empty]).map(label => {
                const item = document.createElement("li");
                item.textContent = label;
                return item;
            }));
        }
        list.replaceChildren(...(jobs.length ? jobs.map(row) : [emptyJobListItem]));
        errorNotice.hidden = true;
    } catch { errorNotice.hidden = false; }
    window.setTimeout(refresh, document.hidden ? 15000 : 3000);
}
window.setTimeout(refresh, 1500);
