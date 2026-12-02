export type AgentAction = {
    thought: string;
    action_type: string;
    ref?: number | null;
    text?: string | null;
    url?: string | null;
    reason?: string | null;
};

export type RecommendationItem = {
    title: string;
    url: string;
    summary?: string | null;
    price?: string | null;
    image_url?: string | null;
    source_site?: string | null;
};

export type RunResult = {
    status: string;
    prompt: string;
    start_url: string;
    final_url: string;
    final_title: string;
    message?: string | null;
    items: RecommendationItem[];
    sources_used: string[];
    steps_count: number;
};

export type TimelineEntry =
    | { id: string; kind: "thought"; text: string; at: number }
    | { id: string; kind: "action"; action: AgentAction; at: number }
    | { id: string; kind: "error"; message: string; at: number }
    | { id: string; kind: "status"; status: string; at: number };

export type ScreenshotFrame = {
    mime: string;
    base64: string;
    url: string;
    title: string;
    at: number;
};

export type RuntimeSettings = {
    agent_max_steps: number;
    headless: boolean;
    env_defaults: boolean;
    api_keys_in_env: boolean;
};

export type RunPhase =
    | "idle"
    | "starting"
    | "running"
    | "completed"
    | "failed"
    | "cancelled"
    | "paused";

export type TaskSummary = {
    task_id: string;
    status: string;
    created_at: string;
    workflow: string | null;
    prompt: string;
    start_url: string | null;
    link_count: number;
    error: string | null;
};

export type TaskListResponse = {
    tasks: TaskSummary[];
};

export type TaskDetailResponse = {
    task_id: string;
    status: string;
    created_at: string;
    workflow: string | null;
    prompt: string | null;
    start_url: string | null;
    result: RunResult | null;
    error: string | null;
};

export type SuggestStartUrlResponse = {
    suggestion: null | {
        label: string;
        start_url: string;
        matched_keywords: string[];
    };
};

export const SSE_EVENT_TYPES = [
    "status",
    "thought",
    "action",
    "screenshot",
    "result",
    "error",
] as const;

export type SseEventType = (typeof SSE_EVENT_TYPES)[number];
