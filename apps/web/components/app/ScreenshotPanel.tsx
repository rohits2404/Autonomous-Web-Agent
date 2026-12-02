"use client";

import { ScreenshotFrame } from "@/lib/agent-types";
import { workspace } from "@/lib/ui-copy";
import { cn } from "@/lib/utils";
import { Globe } from "lucide-react";

type ScreenshotPanelProps = {
    frame: ScreenshotFrame | null;
    variant?: "default" | "hero" | "compact";
    className?: string;
};

export function ScreenshotPanel({
    frame,
    variant = "default",
    className,
}: ScreenshotPanelProps) {
    const compact = variant === "compact";
    const hero = variant === "hero";

    const shellClass = cn(
        "flex w-full flex-col overflow-hidden rounded-lg border bg-zinc-950/5",
        compact && "min-h-[280px] flex-1 lg:min-h-0",
        hero && "min-h-[280px]",
        !compact && !hero && "aspect-video",
        className,
    );

    if (!frame) {
        return (
            <div
                className={cn(
                    shellClass,
                    "items-center justify-center border-dashed bg-linear-to-b from-muted/30 to-muted/10 px-6 py-10 text-center",
                )}
            >
                <div className="flex size-14 items-center justify-center rounded-2xl bg-background shadow-sm ring-1 ring-border/60">
                    <Globe
                        className="size-7 text-muted-foreground"
                        aria-hidden
                    />
                </div>
                <p className="mt-4 text-base font-medium text-foreground">
                    {workspace.previewEmptyTitle}
                </p>
                <p className="mt-2 max-w-md text-sm leading-relaxed text-muted-foreground">
                    {workspace.previewEmptyBody}
                </p>
            </div>
        );
    }

    const src = `data:${frame.mime};base64,${frame.base64}`;

    return (
        <figure
            className={cn(
                shellClass,
                "border-zinc-800 bg-zinc-950 shadow-inner",
            )}
        >
            <img
                src={src}
                alt={frame.title || "Live page preview"}
                className={cn(
                    "w-full object-cover object-top",
                    compact ? "min-h-55 flex-1 lg:min-h-60" : "aspect-video",
                    hero && "max-h-140",
                )}
            />
            <figcaption className="shrink-0 border-t border-zinc-800 bg-zinc-900/95 px-3 py-2.5">
                <p className="truncate text-sm font-medium text-zinc-100">
                    {frame.title || "Current Page"}
                </p>
                <p className="truncate text-xs text-zinc-400">
                    {friendlyUrl(frame.url)}
                </p>
            </figcaption>
        </figure>
    );
}

function friendlyUrl(url: string): string {
    if (!url) {
        return "";
    }
    try {
        const u = new URL(url);
        const path =
            u.pathname.length > 48 ? `${u.pathname.slice(0, 45)}…` : u.pathname;
        return `${u.hostname}${path === "/" ? "" : path}`;
    } catch {
        return url;
    }
}
