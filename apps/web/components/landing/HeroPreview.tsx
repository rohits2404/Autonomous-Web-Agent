export function HeroPreview() {
    return (
        <div className="relative mx-auto w-full max-w-md lg:max-w-lg lg:flex-1">
            <div className="overflow-hidden rounded-xl border border-zinc-800 bg-zinc-900 shadow-xl shadow-black/40">
                <div className="flex items-center gap-2 border-b border-zinc-800 px-4 py-2.5">
                    <span className="size-2 rounded-full bg-zinc-600" />
                    <span className="size-2 rounded-full bg-zinc-600" />
                    <span className="size-2 rounded-full bg-zinc-600" />
                    <span className="ml-2 text-xs text-zinc-500">
                        Workspace
                    </span>
                </div>
                <div className="space-y-4 p-5">
                    <div className="rounded-lg border border-zinc-800 bg-zinc-950/80 p-3.5">
                        <p className="text-[11px] font-medium text-zinc-500">
                            Prompt
                        </p>
                        <p className="mt-1.5 text-sm leading-relaxed text-zinc-300">
                            Wireless Headphones Under $200 On Allowed Stores —
                            Links Only.
                        </p>
                    </div>
                    <div className="space-y-2">
                        <div className="flex flex-wrap gap-2">
                            <span className="rounded-md bg-zinc-800 px-2 py-0.5 text-[11px] font-medium text-zinc-300">
                                Searching
                            </span>
                            <span className="rounded-md border border-zinc-700 px-2 py-0.5 text-[11px] text-zinc-400">
                                Step 3 · Best Buy
                            </span>
                        </div>
                        <p className="text-xs leading-relaxed text-zinc-500">
                            Collecting Product Titles And Outbound Links…
                        </p>
                    </div>
                    <ul className="space-y-2 border-t border-zinc-800 pt-3">
                        {[
                            { title: "Sony WH-CH720N", site: "bestbuy.com" },
                            { title: "JBL Tune 770NC", site: "newegg.com" },
                        ].map((item) => (
                            <li
                                key={item.title}
                                className="flex items-center justify-between gap-3 rounded-md border border-zinc-800/80 bg-zinc-950 px-3 py-2"
                            >
                                <span className="truncate text-sm text-zinc-200">
                                    {item.title}
                                </span>
                                <span className="shrink-0 font-mono text-[10px] text-zinc-500">
                                    {item.site}
                                </span>
                            </li>
                        ))}
                    </ul>
                </div>
            </div>
        </div>
    );
}
