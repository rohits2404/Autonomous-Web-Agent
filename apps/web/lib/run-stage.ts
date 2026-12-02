import type { RunPhase, TimelineEntry } from "@/lib/agent-types";
import { runStage as copy } from "@/lib/ui-copy";

export type RunStage = {
    label: string;
    hint?: string;
    progress: number;
};

function lastActionType(timeline: TimelineEntry[]): string | null {
    for (let i = timeline.length - 1; i >= 0; i -= 1) {
        const entry = timeline[i];
        if (entry.kind === "action") {
            return entry.action.action_type;
        }
    }
    return null;
}

function actionCount(timeline: TimelineEntry[]): number {
    return timeline.filter((e) => e.kind === "action").length;
}

function labelForAction(actionType: string | null): string {
    switch (actionType) {
        case "navigate":
            return copy.navigate;
        case "click":
            return copy.click;
        case "scroll":
            return copy.scroll;
        case "type":
            return copy.type;
        case "wait":
            return copy.wait;
        case "extract":
        case "done":
            return copy.gather;
        default:
            return copy.working;
    }
}

function latestStatus(timeline: TimelineEntry[]): string | null {
    for (let i = timeline.length - 1; i >= 0; i -= 1) {
        const entry = timeline[i];
        if (entry.kind === "status") {
            return entry.status;
        }
    }
    return null;
}

export function deriveRunStage(
    phase: RunPhase,
    timeline: TimelineEntry[],
    stopping = false,
): RunStage {
    if (stopping) {
        return {
            label: copy.stopping,
            progress: Math.min(deriveRunStage(phase, timeline).progress, 95),
        };
    }
    if (phase === "idle") {
        return { label: copy.idle, hint: copy.idleHint, progress: 0 };
    }
    if (phase === "starting") {
        return { label: copy.starting, progress: 10 };
    }
    if (phase === "completed") {
        return { label: copy.done, progress: 100 };
    }
    if (phase === "failed") {
        return { label: copy.failed, progress: 100 };
    }
    if (phase === "cancelled") {
        return { label: copy.cancelled, progress: 100 };
    }
    if (phase === "paused") {
        return { label: copy.paused, progress: 100 };
    }

    const status = latestStatus(timeline);
    if (status === "queued") {
        return { label: copy.queued, progress: 15 };
    }

    const actions = actionCount(timeline);
    const last = lastActionType(timeline);
    const progress = Math.min(92, 18 + actions * 8);

    if (actions === 0) {
        return { label: copy.firstPage, progress: 22 };
    }

    return {
        label: labelForAction(last),
        progress,
    };
}
