"use client";

import { RunPhase, ScreenshotFrame } from "@/lib/agent-types";
import { RunStage } from "@/lib/run-stage";
import { workspace } from "@/lib/ui-copy";
import { RunProgress } from "./RunProgress";
import { ScreenshotPanel } from "./ScreenshotPanel";

type LivePreviewProps = {
    frame: ScreenshotFrame | null;
    stage: RunStage;
    phase: RunPhase;
    size?: "hero" | "compact";
};

export function LivePreview({
    frame,
    stage,
    phase,
    size = "compact",
}: LivePreviewProps) {
    return (
        <section className="flex min-h-80 flex-1 flex-col overflow-hidden rounded-xl border bg-card shadow-sm lg:min-h-95">
            <div className="flex items-center justify-between gap-2 border-b border-border/50 px-4 py-2.5 sm:px-5">
                <div>
                    <h2 className="text-sm font-semibold">
                        {workspace.previewTitle}
                    </h2>
                    <p className="text-xs text-muted-foreground">
                        {workspace.previewHint}
                    </p>
                </div>
            </div>
            <RunProgress stage={stage} phase={phase} />
            <div className="flex min-h-0 flex-1 flex-col p-3 sm:p-4">
                <ScreenshotPanel
                    frame={frame}
                    variant={size}
                    className="min-h-0 flex-1"
                />
            </div>
        </section>
    );
}
