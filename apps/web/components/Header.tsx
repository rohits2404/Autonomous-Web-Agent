import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const nav = [
    { href: "/", label: "Home" },
    { href: "/app", label: "App" },
    { href: "/history", label: "History" },
];

type HeaderProps = {
    tone?: "dark" | "light";
    className?: string;
};

export function Header({ tone = "light", className }: HeaderProps) {
    const isDark = tone === "dark";

    return (
        <header
            className={cn(
                "sticky top-0 z-50 border-b backdrop-blur-md supports-backdrop-filter:bg-opacity-80",
                isDark
                    ? "border-zinc-800/80 bg-zinc-950/85"
                    : "border-border bg-background/90",
                className,
            )}
        >
            <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
                <Link
                    href="/"
                    className={cn(
                        "flex items-center gap-2 font-semibold tracking-tight",
                        isDark ? "text-white" : "text-foreground",
                    )}
                >
                    <span
                        className={cn(
                            "flex size-8 items-center justify-center rounded-md border text-xs font-semibold tracking-tight",
                            isDark
                                ? "border-zinc-700 bg-zinc-900 text-zinc-100"
                                : "border-border bg-primary text-primary-foreground",
                        )}
                    >
                        AW
                    </span>
                    <span className="hidden font-medium sm:inline">
                        Autonomous Web Agent
                    </span>
                </Link>
                <nav className="flex items-center gap-1" aria-label="Main">
                    {nav.map((item) => (
                        <Link
                            key={item.href}
                            href={item.href}
                            className={cn(
                                buttonVariants({
                                    variant: "ghost",
                                    size: "sm",
                                }),
                                isDark &&
                                    "text-zinc-300 hover:bg-white/10 hover:text-white",
                            )}
                        >
                            {item.label}
                        </Link>
                    ))}
                    <Link
                        href="/app"
                        className={cn(
                            buttonVariants({
                                size: "sm",
                                variant: isDark ? "secondary" : "default",
                            }),
                            "ml-1 hidden sm:inline-flex",
                            isDark &&
                                "border border-zinc-700 bg-zinc-100 text-zinc-900 hover:bg-white",
                        )}
                    >
                        Open App
                    </Link>
                </nav>
            </div>
        </header>
    );
}
