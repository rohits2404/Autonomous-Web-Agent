"use client";

import { cn } from "@/lib/utils";
import { WorkflowTool } from "@/lib/workflows";
import {
    BookOpen,
    Clapperboard,
    LucideIcon,
    Newspaper,
    Plane,
    Shirt,
    ShoppingBag,
    Sparkles,
    Star,
} from "lucide-react";
import { Badge } from "../ui/badge";

const ICONS: Record<string, LucideIcon> = {
    knowledge: BookOpen,
    news: Newspaper,
    marketplace: ShoppingBag,
    electronics: Sparkles,
    fashion: Shirt,
    travel: Plane,
    entertainment: Clapperboard,
    reviews: Star,
};

type WorkflowPickerProps = {
    tools: WorkflowTool[];
    value: string | null;
    onChange: (id: string) => void;
    disabled?: boolean;
    layout?: "grid" | "sidebar";
};

export function WorkflowPicker({
    tools,
    value,
    onChange,
    disabled,
    layout = "grid",
}: WorkflowPickerProps) {
    const sidebar = layout === "sidebar";

    return (
        <div
            className={cn(
                "gap-2",
                sidebar ? "flex flex-col" : "grid gap-3 sm:grid-cols-2",
            )}
        >
            {tools.map((tool) => {
                const Icon = ICONS[tool.id] ?? Sparkles;
                const selected = value === tool.id;
                return (
                    <button
                        key={tool.id}
                        type="button"
                        disabled={disabled}
                        onClick={() => onChange(tool.id)}
                        className={cn(
                            "rounded-lg border bg-card text-left transition-all",
                            sidebar ? "w-full p-3" : "rounded-xl p-4",
                            "hover:border-primary/40 hover:bg-accent/30",
                            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                            selected &&
                                "border-primary bg-primary/5 shadow-sm ring-1 ring-primary/25",
                            disabled && "pointer-events-none opacity-60",
                        )}
                    >
                        <div className="flex items-center gap-3">
                            <span
                                className={cn(
                                    "flex shrink-0 items-center justify-center rounded-md",
                                    sidebar ? "size-9" : "size-10 rounded-lg",
                                    selected
                                        ? "bg-primary text-primary-foreground"
                                        : "bg-muted text-foreground",
                                )}
                            >
                                <Icon
                                    className={sidebar ? "size-4" : "size-5"}
                                    aria-hidden
                                />
                            </span>
                            <span className="min-w-0 flex-1">
                                <span className="block text-sm font-semibold leading-tight">
                                    {tool.label}
                                </span>
                                {!sidebar && (
                                    <>
                                        <span className="mt-1 block text-xs leading-relaxed text-muted-foreground">
                                            {tool.description}
                                        </span>
                                        <span className="mt-2 flex flex-wrap gap-1">
                                            {tool.sources.map((s) => (
                                                <Badge
                                                    key={s}
                                                    variant="secondary"
                                                    className="text-[10px] font-normal"
                                                >
                                                    {s}
                                                </Badge>
                                            ))}
                                        </span>
                                    </>
                                )}
                                {sidebar && (
                                    <span className="mt-0.5 block truncate text-[11px] text-muted-foreground">
                                        {tool.sources.slice(0, 2).join(" · ")}
                                    </span>
                                )}
                            </span>
                        </div>
                    </button>
                );
            })}
        </div>
    );
}
