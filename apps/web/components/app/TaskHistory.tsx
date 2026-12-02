"use client";

import { fetchTask, fetchTaskList } from "@/lib/agent-api";
import { TaskDetailResponse, TaskSummary } from "@/lib/agent-types";
import { useCallback, useEffect, useState } from "react";
import { Button } from "../ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../ui/card";
import {
    formatHistoryDate,
    statusLabel,
    workflowLabel,
} from "@/lib/history-copy";
import { Badge } from "../ui/badge";
import { alerts, humanizeRunMessage } from "@/lib/ui-copy";
import { ExportResults } from "./ExportResults";
import { ResultsList } from "./ResultsList";

function statusVariant(
    status: string,
): "default" | "secondary" | "destructive" | "outline" {
    if (status === "completed") {
        return "secondary";
    }
    if (status === "failed") {
        return "destructive";
    }
    if (status === "running") {
        return "default";
    }
    return "outline";
}

export function TaskHistory() {
    const [tasks, setTasks] = useState<TaskSummary[]>([]);
    const [loadError, setLoadError] = useState<string | null>(null);
    const [loading, setLoading] = useState(true);
    const [expandedId, setExpandedId] = useState<string | null>(null);
    const [detail, setDetail] = useState<TaskDetailResponse | null>(null);
    const [detailLoading, setDetailLoading] = useState(false);

    const refresh = useCallback(() => {
        setLoading(true);
        setLoadError(null);
        void fetchTaskList()
            .then((data) => setTasks(data.tasks))
            .catch((err: unknown) => {
                setLoadError(err instanceof Error ? err.message : String(err));
            })
            .finally(() => setLoading(false));
    }, []);

    useEffect(() => {
        let cancelled = false;
        void fetchTaskList()
            .then((data) => {
                if (!cancelled) {
                    setTasks(data.tasks);
                    setLoadError(null);
                }
            })
            .catch((err: unknown) => {
                if (!cancelled) {
                    setLoadError(
                        err instanceof Error ? err.message : String(err),
                    );
                }
            })
            .finally(() => {
                if (!cancelled) {
                    setLoading(false);
                }
            });
        return () => {
            cancelled = true;
        };
    }, []);

    const toggleExpand = (taskId: string) => {
        if (expandedId === taskId) {
            setExpandedId(null);
            setDetail(null);
            return;
        }
        setExpandedId(taskId);
        setDetailLoading(true);
        void fetchTask(taskId)
            .then(setDetail)
            .catch(() => setDetail(null))
            .finally(() => setDetailLoading(false));
    };

    if (loading) {
        return (
            <p className="text-sm text-muted-foreground">Loading Past Runs…</p>
        );
    }

    if (loadError) {
        return (
            <div className="space-y-3">
                <p className="text-sm text-destructive">{loadError}</p>
                <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={refresh}
                >
                    Try Again
                </Button>
            </div>
        );
    }

    if (tasks.length === 0) {
        return (
            <p className="rounded-lg border border-dashed bg-muted/20 px-4 py-10 text-center text-sm leading-relaxed text-muted-foreground">
                No Saved Runs Yet. Start a Search On The App — It Will Show Up
                Here When Finished.
            </p>
        );
    }

    return (
        <div className="space-y-3">
            <div className="flex justify-end">
                <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={refresh}
                >
                    Refresh
                </Button>
            </div>
            <ul className="space-y-3">
                {tasks.map((task) => {
                    const open = expandedId === task.task_id;
                    return (
                        <li key={task.task_id}>
                            <Card>
                                <CardHeader className="pb-2">
                                    <div className="flex flex-wrap items-start justify-between gap-2">
                                        <div className="min-w-0 flex-1 space-y-1">
                                            <CardTitle className="text-base font-medium leading-snug">
                                                {task.prompt.length > 120
                                                    ? `${task.prompt.slice(0, 120)}…`
                                                    : task.prompt}
                                            </CardTitle>
                                            <p className="text-xs text-muted-foreground">
                                                {formatHistoryDate(
                                                    task.created_at,
                                                )}{" "}
                                                · {workflowLabel(task.workflow)}
                                                {task.link_count > 0
                                                    ? ` · ${task.link_count} links`
                                                    : null}
                                            </p>
                                        </div>
                                        <Badge
                                            variant={statusVariant(task.status)}
                                        >
                                            {statusLabel(task.status)}
                                        </Badge>
                                    </div>
                                </CardHeader>
                                <CardContent className="space-y-3 pt-0">
                                    {task.error && task.status === "failed" && (
                                        <p className="text-sm text-destructive">
                                            {humanizeRunMessage(
                                                task.error,
                                                alerts.failedDefault,
                                            )}
                                        </p>
                                    )}
                                    <Button
                                        type="button"
                                        variant="outline"
                                        size="sm"
                                        onClick={() =>
                                            toggleExpand(task.task_id)
                                        }
                                    >
                                        {open ? "Hide Details" : "View Links"}
                                    </Button>
                                    {open && (
                                        <div className="border-t pt-3">
                                            {detailLoading && (
                                                <p className="text-sm text-muted-foreground">
                                                    Loading details…
                                                </p>
                                            )}
                                            {!detailLoading &&
                                                detail &&
                                                detail.task_id ===
                                                    task.task_id && (
                                                    <div className="space-y-3">
                                                        {(detail.result?.items
                                                            ?.length ?? 0) >
                                                            0 && (
                                                            <ExportResults
                                                                taskId={
                                                                    task.task_id
                                                                }
                                                            />
                                                        )}
                                                        <ResultsList
                                                            items={
                                                                detail.result
                                                                    ?.items ??
                                                                []
                                                            }
                                                            result={
                                                                detail.result
                                                            }
                                                        />
                                                    </div>
                                                )}
                                        </div>
                                    )}
                                </CardContent>
                            </Card>
                        </li>
                    );
                })}
            </ul>
        </div>
    );
}
