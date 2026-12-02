export function formatHistoryDate(iso: string): string {
    try {
        return new Intl.DateTimeFormat(undefined, {
            dateStyle: "medium",
            timeStyle: "short",
        }).format(new Date(iso));
    } catch {
        return iso;
    }
}

export function statusLabel(status: string): string {
    switch (status) {
        case "completed":
            return "Finished";
        case "failed":
            return "Failed";
        case "running":
            return "Running";
        case "queued":
            return "Queued";
        case "cancelled":
            return "Stopped";
        case "paused":
            return "Needs you";
        default:
            return status;
    }
}

export function workflowLabel(workflow: string | null): string {
    if (!workflow) {
        return "Custom";
    }
    return workflow.replace(/_/g, " ");
}
