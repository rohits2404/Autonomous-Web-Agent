"use client";

import { useAgentRun } from "@/hooks/useAgentRun";
import { fetchWorkflows } from "@/lib/agent-api";
import { deriveRunStage } from "@/lib/run-stage";
import { alerts, humanizeRunMessage, runPhase, workspace } from "@/lib/ui-copy";
import { FALLBACK_WORKFLOWS, WorkflowTool } from "@/lib/workflows";
import { useEffect, useMemo, useState } from "react";
import { Badge } from "../ui/badge";
import { Label } from "../ui/label";
import { Textarea } from "../ui/textarea";
import { Button } from "../ui/button";
import { Alert, AlertDescription, AlertTitle } from "../ui/alert";
import { ScrollArea } from "../ui/scroll-area";
import { WorkflowPicker } from "./WorkflowPicker";
import { RuntimeSettingsPanel } from "./RuntimeSettingsPanel";
import { LivePreview } from "./LivePreview";
import { ResultsList } from "./ResultsList";
import { ExportResults } from "./ExportResults";

function phaseVariant(
    phase: string,
): "default" | "secondary" | "destructive" | "outline" {
    if (phase === "running" || phase === "starting") {
        return "default";
    }
    if (phase === "completed") {
        return "secondary";
    }
    if (phase === "failed") {
        return "destructive";
    }
    return "outline";
}

function phaseBadgeLabel(phase: string): string {
    switch (phase) {
        case "running":
            return runPhase.running;
        case "starting":
            return runPhase.starting;
        case "completed":
            return runPhase.completed;
        case "failed":
            return runPhase.failed;
        case "cancelled":
            return runPhase.cancelled;
        case "paused":
            return runPhase.paused;
        default:
            return runPhase.idle;
    }
}

export function AgentDashboard() {
    const [tools, setTools] = useState<WorkflowTool[]>(FALLBACK_WORKFLOWS);
    const [workflowId, setWorkflowId] = useState<string | null>("knowledge");
    const [prompt, setPrompt] = useState(
        () =>
            FALLBACK_WORKFLOWS.find((t) => t.id === "knowledge")
                ?.example_prompt ?? "",
    );

    const {
        phase,
        taskId,
        timeline,
        screenshot,
        items,
        runError,
        result,
        startRun,
        reset,
        stopRun,
        resumeRun,
        stopping,
    } = useAgentRun();

    const runStage = useMemo(
        () => deriveRunStage(phase, timeline, stopping),
        [phase, timeline, stopping],
    );

    const selectedTool = useMemo(
        () => tools.find((t) => t.id === workflowId) ?? null,
        [tools, workflowId],
    );

    useEffect(() => {
        void fetchWorkflows()
            .then((data) => {
                if (data.tools.length > 0) {
                    setTools(data.tools);
                }
            })
            .catch(() => {
                /* keep FALLBACK_WORKFLOWS */
            });
    }, []);

    const selectWorkflow = (id: string) => {
        setWorkflowId(id);
        const tool = tools.find((t) => t.id === id);
        if (!tool) {
            return;
        }
        setPrompt((current) =>
            current.trim() ? current : tool.example_prompt,
        );
    };

    const isBusy = phase === "starting" || phase === "running" || stopping;

    const onSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!prompt.trim() || !workflowId || isBusy) {
            return;
        }
        void startRun(prompt.trim(), workflowId);
    };

    const showWarning = runError && phase === "completed";
    const showFailure = runError && phase === "failed";
    const showStopped = phase === "cancelled";
    const showPaused = phase === "paused";
    const canExport = Boolean(
        taskId && (items.length > 0 || (result?.items?.length ?? 0) > 0),
    );
    const friendlyError = runError
        ? humanizeRunMessage(
              runError,
              showWarning
                  ? alerts.partialDefault
                  : showFailure
                    ? alerts.notASearch
                    : alerts.failedDefault,
          )
        : null;

    return (
        <div className="flex min-h-[calc(100vh-12rem)] flex-col gap-5 lg:gap-6">
            <header className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
                <div>
                    <h1 className="font-display text-3xl tracking-tight">
                        {workspace.title}
                    </h1>
                    <p className="mt-1 max-w-2xl text-sm leading-relaxed text-muted-foreground">
                        {workspace.subtitle}
                    </p>
                </div>
                <Badge
                    variant={phaseVariant(phase)}
                    className="w-fit font-normal"
                >
                    {phaseBadgeLabel(phase)}
                </Badge>
            </header>

            <section className="rounded-xl border bg-card p-4 shadow-sm sm:p-5">
                <form
                    onSubmit={onSubmit}
                    autoComplete="off"
                    className="space-y-3"
                    data-1p-ignore
                    data-lpignore="true"
                >
                    <Label
                        htmlFor="agent-prompt"
                        className="text-sm font-medium"
                    >
                        {workspace.questionLabel}
                    </Label>
                    <Textarea
                        id="agent-prompt"
                        name="agent-question"
                        rows={3}
                        value={prompt}
                        onChange={(e) => setPrompt(e.target.value)}
                        autoComplete="off"
                        data-1p-ignore
                        placeholder={workspace.questionPlaceholder}
                        className="min-h-22 resize-none text-base"
                        disabled={!workflowId || isBusy}
                    />
                    <div className="flex flex-col gap-3 border-t border-border/60 pt-3 sm:flex-row sm:items-center sm:justify-between">
                        {selectedTool ? (
                            <p className="text-xs text-muted-foreground">
                                {workspace.sourcesPrefix}{" "}
                                <span className="text-foreground">
                                    {selectedTool.sources.join(", ")}
                                </span>
                            </p>
                        ) : (
                            <span className="hidden sm:block" />
                        )}
                        <div className="flex flex-col-reverse gap-2 sm:flex-row sm:items-center sm:justify-end">
                            {phase === "paused" && (
                                <Button
                                    type="button"
                                    size="default"
                                    onClick={() => void resumeRun()}
                                >
                                    {workspace.continueSearch}
                                </Button>
                            )}
                            {(phase === "completed" ||
                                phase === "failed" ||
                                phase === "cancelled") && (
                                <Button
                                    type="button"
                                    variant="outline"
                                    size="default"
                                    onClick={reset}
                                >
                                    {workspace.newRun}
                                </Button>
                            )}
                            {(phase === "starting" || phase === "running") && (
                                <Button
                                    type="button"
                                    variant="destructive"
                                    size="default"
                                    disabled={stopping}
                                    onClick={() => void stopRun()}
                                >
                                    {stopping
                                        ? "Stopping…"
                                        : workspace.stopSearch}
                                </Button>
                            )}
                            <Button
                                type="submit"
                                disabled={
                                    !workflowId || isBusy || !prompt.trim()
                                }
                                size="default"
                                className="w-full sm:w-auto sm:min-w-38"
                            >
                                {isBusy
                                    ? workspace.runningButton
                                    : workspace.runButton}
                            </Button>
                        </div>
                    </div>
                </form>
            </section>

            {showFailure && friendlyError && (
                <Alert variant="destructive">
                    <AlertTitle>{alerts.failedTitle}</AlertTitle>
                    <AlertDescription className="wrap-break-word">
                        {friendlyError}
                    </AlertDescription>
                </Alert>
            )}
            {showStopped && (
                <Alert>
                    <AlertTitle>{alerts.stoppedTitle}</AlertTitle>
                    <AlertDescription className="wrap-break-word">
                        {runError ?? alerts.stoppedDefault}
                    </AlertDescription>
                </Alert>
            )}
            {showPaused && (
                <Alert>
                    <AlertTitle>{runPhase.paused}</AlertTitle>
                    <AlertDescription className="wrap-break-word">
                        {runError ?? alerts.needHuman}
                    </AlertDescription>
                </Alert>
            )}

            <div className="flex flex-col gap-5 lg:flex-row lg:items-stretch">
                <aside className="w-full shrink-0 lg:w-60 xl:w-64">
                    <div className="flex h-full min-h-80 flex-col rounded-xl border bg-card shadow-sm lg:min-h-95">
                        <div className="border-b px-3 py-2.5">
                            <h2 className="text-sm font-semibold">
                                {workspace.toolsTitle}
                            </h2>
                            <p className="text-xs text-muted-foreground">
                                {workspace.toolsHint}
                            </p>
                        </div>
                        <ScrollArea className="flex-1">
                            <div className="p-2">
                                <WorkflowPicker
                                    tools={tools}
                                    value={workflowId}
                                    onChange={selectWorkflow}
                                    disabled={isBusy}
                                    layout="sidebar"
                                />
                            </div>
                        </ScrollArea>
                        <RuntimeSettingsPanel disabled={isBusy} />
                    </div>
                </aside>

                <LivePreview
                    frame={screenshot}
                    stage={runStage}
                    phase={phase}
                    size="compact"
                />
            </div>

            <div className="space-y-4">
                {showWarning && friendlyError && (
                    <Alert>
                        <AlertTitle>{alerts.partialTitle}</AlertTitle>
                        <AlertDescription className="wrap-break-word">
                            {friendlyError}
                        </AlertDescription>
                    </Alert>
                )}

                <div className="rounded-xl border bg-card p-4 shadow-sm sm:p-6">
                    <div className="mb-4">
                        <h2 className="text-lg font-semibold tracking-tight">
                            {workspace.resultsTitle}
                        </h2>
                        <p className="text-sm leading-relaxed text-muted-foreground">
                            {workspace.resultsHint}
                        </p>
                    </div>
                    <ResultsList items={items} result={result} />
                    {canExport && taskId && (
                        <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 border-t pt-4">
                            <span className="text-sm text-muted-foreground">
                                {workspace.exportLabel}
                            </span>
                            <ExportResults taskId={taskId} />
                        </div>
                    )}
                </div>
            </div>

            <p className="pb-2 text-center text-xs text-muted-foreground">
                {workspace.footer}
            </p>
        </div>
    );
}
