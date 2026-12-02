"use client";

import { AgentAction, TimelineEntry } from "@/lib/agent-types";
import { ScrollArea } from "../ui/scroll-area";
import { Badge } from "../ui/badge";

type AgentTimelineProps = {
    entries: TimelineEntry[];
};

function formatAction(a: AgentAction): string {
    const parts = [a.action_type];
    if (a.ref != null) {
        parts.push(`ref ${a.ref}`);
    }
    if (a.url) {
        parts.push(a.url);
    }
    if (a.text) {
        parts.push(`"${a.text.slice(0, 40)}${a.text.length > 40 ? "…" : ""}"`);
    }
    return parts.join(" · ");
}

export function AgentTimeline({ entries }: AgentTimelineProps) {
    if (entries.length === 0) {
        return (
            <p className="rounded-lg border border-dashed bg-muted/40 px-4 py-10 text-center text-sm text-muted-foreground">
                Run a Task To See Thoughts, Actions, And Status Updates Here.
            </p>
        );
    }

    return (
        <ScrollArea className="h-105 pr-3">
            <ol className="space-y-2">
                {entries.map((entry) => (
                    <li
                        key={entry.id}
                        className="rounded-lg border bg-card p-3 text-sm shadow-sm"
                    >
                        {entry.kind === "thought" && (
                            <>
                                <Badge variant="secondary" className="mb-2">
                                    Thought
                                </Badge>
                                <p className="leading-relaxed text-foreground/90">
                                    {entry.text}
                                </p>
                            </>
                        )}
                        {entry.kind === "action" && (
                            <>
                                <Badge className="mb-2">Action</Badge>
                                <p className="font-mono text-xs">
                                    {formatAction(entry.action)}
                                </p>
                            </>
                        )}
                        {entry.kind === "status" && (
                            <p className="text-muted-foreground">
                                Status:{" "}
                                <span className="font-medium text-foreground">
                                    {entry.status}
                                </span>
                            </p>
                        )}
                        {entry.kind === "error" && (
                            <>
                                <Badge variant="destructive" className="mb-2">
                                    Error
                                </Badge>
                                <p className="text-destructive">
                                    {entry.message}
                                </p>
                            </>
                        )}
                    </li>
                ))}
            </ol>
        </ScrollArea>
    );
}
