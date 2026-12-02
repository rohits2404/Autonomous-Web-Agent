"use client";

import { taskExportUrl } from "@/lib/agent-api";
import { Button } from "../ui/button";

type ExportResultsProps = {
    taskId: string;
    disabled?: boolean;
};

export function ExportResults({ taskId, disabled }: ExportResultsProps) {
    const formats = [
        { id: "json" as const, label: "JSON" },
        { id: "csv" as const, label: "CSV" },
        { id: "markdown" as const, label: "Markdown" },
    ];

    return (
        <div className="flex flex-wrap gap-2">
            {formats.map((fmt) => (
                <Button
                    key={fmt.id}
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={disabled}
                >
                    <a
                        href={taskExportUrl(taskId, fmt.id)}
                        className={
                            disabled ? "pointer-events-none opacity-50" : ""
                        }
                        download
                        target="_blank"
                        rel="noopener noreferrer"
                    >
                        Download {fmt.label}
                    </a>
                </Button>
            ))}
        </div>
    );
}
