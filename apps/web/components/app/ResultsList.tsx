"use client";

import { RecommendationItem, RunResult } from "@/lib/agent-types";
import { humanizeRunMessage, resultMessages, workspace } from "@/lib/ui-copy";
import {
    Card,
    CardContent,
    CardDescription,
    CardHeader,
    CardTitle,
} from "../ui/card";

type ResultsListProps = {
    items: RecommendationItem[];
    result: RunResult | null;
};

function resultSummary(result: RunResult): string | null {
    if (result.message) {
        return humanizeRunMessage(result.message, resultMessages.done);
    }
    if (result.status === "done") {
        return resultMessages.done;
    }
    if (result.status === "need_human") {
        return resultMessages.needHuman;
    }
    return null;
}

export function ResultsList({ items, result }: ResultsListProps) {
    if (!result && items.length === 0) {
        return (
            <p className="rounded-lg border border-dashed bg-muted/20 px-4 py-10 text-center text-sm leading-relaxed text-muted-foreground">
                {workspace.resultsEmpty}
            </p>
        );
    }

    const summary = result ? resultSummary(result) : null;

    return (
        <div className="space-y-4">
            {summary && (
                <p className="text-sm leading-relaxed text-muted-foreground">
                    {summary}
                </p>
            )}
            <ul className="grid gap-3 sm:grid-cols-2">
                {items.map((item) => (
                    <li key={`${item.url}-${item.title}`}>
                        <Card className="h-full transition-colors hover:border-primary/30">
                            <CardHeader className="pb-2">
                                <CardTitle className="text-base leading-snug">
                                    <a
                                        href={item.url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="text-primary underline-offset-4 hover:underline"
                                    >
                                        {item.title}
                                    </a>
                                </CardTitle>
                                {item.summary && (
                                    <CardDescription>
                                        {item.summary}
                                    </CardDescription>
                                )}
                            </CardHeader>
                            {(item.price || item.source_site) && (
                                <CardContent className="pt-0 text-xs text-muted-foreground">
                                    {item.price && <span>{item.price}</span>}
                                    {item.price && item.source_site && " · "}
                                    {item.source_site && (
                                        <span>{item.source_site}</span>
                                    )}
                                </CardContent>
                            )}
                        </Card>
                    </li>
                ))}
            </ul>
        </div>
    );
}
