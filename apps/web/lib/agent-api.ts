import { getAgentBaseUrl } from "@/lib/agent-config";

/** Extract FastAPI `detail` message from error JSON or raw text. */
export function parseAgentErrorBody(raw: string): string {
    const trimmed = raw.trim();
    if (!trimmed) {
        return "";
    }
    try {
        const parsed = JSON.parse(trimmed) as { detail?: unknown };
        const detail = parsed.detail;
        if (typeof detail === "string") {
            return detail;
        }
        if (detail && typeof detail === "object" && "message" in detail) {
            const msg = (detail as { message?: string }).message;
            if (typeof msg === "string") {
                return msg;
            }
        }
    } catch {
        /* plain text */
    }
    return trimmed;
}
import type {
    RuntimeSettings,
    TaskDetailResponse,
    TaskListResponse,
} from "@/lib/agent-types";
import type { WorkflowListResponse } from "@/lib/workflows";

export type CreateTaskPayload = {
    prompt: string;
    workflow: string;
};

export type CreateTaskResponse = {
    task_id: string;
    status: string;
    workflow?: string | null;
    start_url?: string | null;
};

export async function fetchRuntimeSettings(): Promise<RuntimeSettings> {
    const res = await fetch(`${getAgentBaseUrl()}/settings`, {
        cache: "no-store",
    });
    if (!res.ok) {
        throw new Error(`Failed to load settings (${res.status})`);
    }
    return res.json() as Promise<RuntimeSettings>;
}

export async function updateRuntimeSettings(partial: {
    agent_max_steps?: number;
    headless?: boolean;
}): Promise<RuntimeSettings> {
    const res = await fetch(`${getAgentBaseUrl()}/settings`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(partial),
    });
    if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `Failed to update settings (${res.status})`);
    }
    return res.json() as Promise<RuntimeSettings>;
}

export async function fetchWorkflows(): Promise<WorkflowListResponse> {
    const res = await fetch(`${getAgentBaseUrl()}/workflows`, {
        cache: "no-store",
    });
    if (!res.ok) {
        throw new Error(`Failed to load workflows (${res.status})`);
    }
    return res.json() as Promise<WorkflowListResponse>;
}

export async function createTask(
    payload: CreateTaskPayload,
): Promise<CreateTaskResponse> {
    const res = await fetch(`${getAgentBaseUrl()}/tasks`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    if (!res.ok) {
        const text = await res.text();
        throw new Error(
            parseAgentErrorBody(text) ||
                `Failed to create task (${res.status})`,
        );
    }
    return res.json() as Promise<CreateTaskResponse>;
}

export function taskStreamUrl(taskId: string): string {
    return `${getAgentBaseUrl()}/tasks/${taskId}/stream`;
}

export function taskExportUrl(
    taskId: string,
    format: "json" | "csv" | "markdown",
): string {
    return `${getAgentBaseUrl()}/tasks/${taskId}/export?format=${format}`;
}

export async function resumeTask(
    taskId: string,
): Promise<{ task_id: string; status: string }> {
    const res = await fetch(`${getAgentBaseUrl()}/tasks/${taskId}/resume`, {
        method: "POST",
    });
    if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `Failed to resume task (${res.status})`);
    }
    return res.json() as Promise<{ task_id: string; status: string }>;
}

export async function fetchTaskList(limit = 50): Promise<TaskListResponse> {
    const res = await fetch(`${getAgentBaseUrl()}/tasks?limit=${limit}`, {
        cache: "no-store",
    });
    if (!res.ok) {
        throw new Error(`Failed to load task history (${res.status})`);
    }
    return res.json() as Promise<TaskListResponse>;
}

export async function cancelTask(
    taskId: string,
): Promise<{ task_id: string; status: string }> {
    const res = await fetch(`${getAgentBaseUrl()}/tasks/${taskId}/cancel`, {
        method: "POST",
    });
    if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `Failed to stop task (${res.status})`);
    }
    return res.json() as Promise<{ task_id: string; status: string }>;
}

export async function fetchTask(taskId: string): Promise<TaskDetailResponse> {
    const res = await fetch(`${getAgentBaseUrl()}/tasks/${taskId}`, {
        cache: "no-store",
    });
    if (!res.ok) {
        throw new Error(`Failed to load task (${res.status})`);
    }
    return res.json() as Promise<TaskDetailResponse>;
}
