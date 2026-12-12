const status = document.getElementById("refresh-status");
let wasInterrupted = false;

export function setRefreshInterrupted(interrupted) {
    if (interrupted === wasInterrupted) return;
    wasInterrupted = interrupted;
    status.textContent = interrupted ? status.dataset.interrupted : status.dataset.restored;
}
