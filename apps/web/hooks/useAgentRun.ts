"use client";

import { useCallback, useRef, useState } from "react";

import {
    cancelTask,
    createTask,
    resumeTask,
    taskStreamUrl,
} from "@/lib/agent-api";
import type {
    AgentAction,
    RecommendationItem,
    RunPhase,
    RunResult,
    ScreenshotFrame,
    TimelineEntry,
} from "@/lib/agent-types";
import { SSE_EVENT_TYPES } from "@/lib/agent-types";
import { alerts, humanizeRunMessage } from "@/lib/ui-copy";

let entryCounter = 0;
function nextId(): string {
    entryCounter += 1;
    return `e-${entryCounter}-${Date.now()}`;
}

export function useAgentRun() {
    const [phase, setPhase] = useState<RunPhase>("idle");
    const [taskId, setTaskId] = useState<string | null>(null);
    const [timeline, setTimeline] = useState<TimelineEntry[]>([]);
    const [screenshot, setScreenshot] = useState<ScreenshotFrame | null>(null);
    const [items, setItems] = useState<RecommendationItem[]>([]);
    const [runError, setRunError] = useState<string | null>(null);
    const [result, setResult] = useState<RunResult | null>(null);
    const [runMeta, setRunMeta] = useState<{
        workflow?: string;
        startUrl?: string;
    } | null>(null);
    const eventSourceRef = useRef<EventSource | null>(null);

    const closeStream = useCallback(() => {
        eventSourceRef.current?.close();
        eventSourceRef.current = null;
    }, []);

    const reset = useCallback(() => {
        closeStream();
        setPhase("idle");
        setTaskId(null);
        setTimeline([]);
        setScreenshot(null);
        setItems([]);
        setRunError(null);
        setResult(null);
        setRunMeta(null);
    }, [closeStream]);

    const appendTimeline = useCallback((entry: TimelineEntry) => {
        setTimeline((prev) => [...prev, entry]);
    }, []);

    const connectStream = useCallback(
        (id: string) => {
            closeStream();
            const url = taskStreamUrl(id);
            const es = new EventSource(url);
            eventSourceRef.current = es;

            const onStatus = (event: MessageEvent) => {
                const data = JSON.parse(event.data) as { status?: string };
                const status = data.status ?? "unknown";
                appendTimeline({
                    id: nextId(),
                    kind: "status",
                    status,
                    at: Date.now(),
                });
                if (status === "running") {
                    setPhase("running");
                }
                if (status === "failed") {
                    setPhase("failed");
                    closeStream();
                }
                if (
                    status === "completed" ||
                    status === "cancelled" ||
                    status === "paused"
                ) {
                    closeStream();
                }
                if (status === "cancelled") {
                    setPhase("cancelled");
                }
                if (status === "paused") {
                    setPhase("paused");
                }
            };

            const onThought = (event: MessageEvent) => {
                const data = JSON.parse(event.data) as { text?: string };
                appendTimeline({
                    id: nextId(),
                    kind: "thought",
                    text: data.text ?? "",
                    at: Date.now(),
                });
            };

            const onAction = (event: MessageEvent) => {
                const data = JSON.parse(event.data) as { action?: AgentAction };
                if (data.action) {
                    appendTimeline({
                        id: nextId(),
                        kind: "action",
                        action: data.action,
                        at: Date.now(),
                    });
                }
            };

            const onScreenshot = (event: MessageEvent) => {
                const data = JSON.parse(event.data) as {
                    mime?: string;
                    base64?: string;
                    url?: string;
                    title?: string;
                };
                if (data.base64) {
                    setScreenshot({
                        mime: data.mime ?? "image/png",
                        base64: data.base64,
                        url: data.url ?? "",
                        title: data.title ?? "",
                        at: Date.now(),
                    });
                }
            };

            const onResult = (event: MessageEvent) => {
                const data = JSON.parse(event.data) as { result?: RunResult };
                if (data.result) {
                    setResult(data.result);
                    setItems(data.result.items ?? []);
                    const runStatus = data.result.status;
                    if (runStatus === "done") {
                        setPhase("completed");
                    } else if (runStatus === "max_steps_reached") {
                        if ((data.result.items?.length ?? 0) > 0) {
                            setPhase("completed");
                            setRunError(
                                humanizeRunMessage(
                                    data.result.message,
                                    alerts.partialDefault,
                                ),
                            );
                        } else {
                            setRunError(
                                humanizeRunMessage(
                                    data.result.message,
                                    alerts.failedDefault,
                                ),
                            );
                            setPhase("failed");
                        }
                    } else if (runStatus === "cancelled") {
                        setRunError(
                            humanizeRunMessage(
                                data.result.message,
                                alerts.stoppedDefault,
                            ),
                        );
                        setPhase("cancelled");
                    } else if (runStatus === "need_human") {
                        setRunError(
                            humanizeRunMessage(
                                data.result.message,
                                alerts.needHuman,
                            ),
                        );
                        setPhase("paused");
                    } else if (runStatus === "error") {
                        setRunError(
                            humanizeRunMessage(
                                data.result.message,
                                alerts.notASearch,
                            ),
                        );
                        setPhase("failed");
                    }
                }
            };

            const onError = (event: MessageEvent) => {
                const data = JSON.parse(event.data) as { message?: string };
                const message = humanizeRunMessage(
                    data.message,
                    alerts.unknownError,
                );
                setRunError(message);
                setPhase("failed");
                appendTimeline({
                    id: nextId(),
                    kind: "error",
                    message,
                    at: Date.now(),
                });
            };

            es.addEventListener("status", onStatus);
            es.addEventListener("thought", onThought);
            es.addEventListener("action", onAction);
            es.addEventListener("screenshot", onScreenshot);
            es.addEventListener("result", onResult);
            es.addEventListener("error", onError);

            es.onerror = () => {
                if (es.readyState === EventSource.CLOSED) {
                    return;
                }
            };
        },
        [appendTimeline, closeStream],
    );

    const startRun = useCallback(
        async (prompt: string, workflow: string) => {
            reset();
            setPhase("starting");
            setRunError(null);

            try {
                const created = await createTask({
                    prompt,
                    workflow,
                });
                setTaskId(created.task_id);
                setRunMeta({
                    workflow: created.workflow ?? workflow,
                    startUrl: created.start_url ?? undefined,
                });
                connectStream(created.task_id);
                setPhase("running");
            } catch (err) {
                const raw = err instanceof Error ? err.message : String(err);
                setRunError(humanizeRunMessage(raw, alerts.networkError));
                setPhase("failed");
            }
        },
        [connectStream, reset],
    );

    const [stopping, setStopping] = useState(false);

    const resumeRun = useCallback(async () => {
        if (!taskId) {
            return;
        }
        setRunError(null);
        setPhase("running");
        try {
            await resumeTask(taskId);
            connectStream(taskId);
        } catch (err) {
            const raw = err instanceof Error ? err.message : String(err);
            setRunError(humanizeRunMessage(raw, alerts.networkError));
            setPhase("paused");
        }
    }, [connectStream, taskId]);

    const stopRun = useCallback(async () => {
        if (!taskId || stopping) {
            return;
        }
        setStopping(true);
        try {
            await cancelTask(taskId);
        } catch (err) {
            const raw = err instanceof Error ? err.message : String(err);
            setRunError(humanizeRunMessage(raw, alerts.unknownError));
        } finally {
            setStopping(false);
        }
    }, [stopping, taskId]);

    return {
        phase,
        taskId,
        timeline,
        screenshot,
        items,
        runError,
        result,
        runMeta,
        startRun,
        reset,
        stopRun,
        resumeRun,
        stopping,
        sseEventTypes: SSE_EVENT_TYPES,
    };
}
