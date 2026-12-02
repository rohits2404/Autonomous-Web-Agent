import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import { HeroPreview } from "@/components/landing/HeroPreview";
import { CORE_SOURCE_DOMAINS, EXTENDED_SOURCE_HINT } from "@/lib/sources";
import Link from "next/link";
import React from "react";

const STEPS = [
    {
        title: "Ask In Plain Language",
        body: "Pick A Category — News, Products, Travel, References — And Describe What You Need.",
    },
    {
        title: "Watch The Browser Work",
        body: "The Agent Opens Real Pages On Allowlisted Sites And Streams Progress To Your Dashboard.",
    },
    {
        title: "Open Links You Trust",
        body: "You Get Titles, Short Notes, And URLs. No Cart, Checkout, Or Payments In The Agent.",
    },
];

const TRUST = [
    {
        title: "Allowlist Only",
        body: "Navigation Stays On Approved Hosts — Not The Open Web.",
    },
    {
        title: "Links, Not Purchases",
        body: "The Agent Never Checks Out. You Decide What To Open Elsewhere.",
    },
    {
        title: "Pause When Needed",
        body: "Sign-In Walls And CAPTCHA Pause The Run Until You Continue.",
    },
];

const Home = () => {
    return (
        <div className="min-h-screen bg-zinc-950 text-zinc-100">
            <Header tone="dark" />

            <main>
                <section className="relative overflow-hidden border-b border-zinc-800/80">
                    <div
                        aria-hidden
                        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_80%_50%_at_50%_-20%,rgba(120,113,108,0.18),transparent)]"
                    />
                    <div
                        className="landing-grid absolute inset-0 opacity-[0.12]"
                        aria-hidden
                    />

                    <div className="relative mx-auto flex max-w-6xl flex-col gap-14 px-4 py-14 sm:px-6 sm:py-20 lg:flex-row lg:items-center lg:gap-16 lg:py-24">
                        <div className="max-w-xl lg:flex-1">
                            <p className="text-sm font-medium text-zinc-400">
                                Browser Agent · Curated Sources
                            </p>
                            <h1 className="mt-4 text-4xl font-semibold leading-[1.1] tracking-tight text-white sm:text-5xl lg:text-[3rem]">
                                Research On Trusted Sites.
                                <span className="mt-2 block text-zinc-400">
                                    Bring Back Links, Not Checkout.
                                </span>
                            </h1>
                            <p className="mt-6 max-w-lg text-base leading-relaxed text-zinc-400">
                                An Autonomous Assistant That Browses Allowlisted
                                Stores And Publishers, Then Returns
                                Recommendation Links With Clear Limits Built In.
                            </p>
                            <div className="mt-9 flex flex-wrap items-center gap-3">
                                <Link
                                    href="/app"
                                    className="inline-flex items-center justify-center rounded-lg bg-zinc-100 px-5 py-2.5 text-sm font-semibold text-zinc-900 transition hover:bg-white"
                                >
                                    Open Workspace
                                </Link>
                                <a
                                    href="#sources"
                                    className="inline-flex items-center justify-center rounded-lg border border-zinc-700 px-5 py-2.5 text-sm font-medium text-zinc-200 transition hover:border-zinc-500 hover:bg-zinc-900"
                                >
                                    View Allowlist
                                </a>
                            </div>
                            <dl className="mt-12 flex flex-wrap gap-x-10 gap-y-4 border-t border-zinc-800 pt-8">
                                <div>
                                    <dt className="text-xs text-zinc-500">
                                        Core Domains
                                    </dt>
                                    <dd className="mt-0.5 text-lg font-semibold tabular-nums text-zinc-100">
                                        5
                                    </dd>
                                </div>
                                <div>
                                    <dt className="text-xs text-zinc-500">
                                        Output
                                    </dt>
                                    <dd className="mt-0.5 text-lg font-semibold text-zinc-100">
                                        Links
                                    </dd>
                                </div>
                                <div>
                                    <dt className="text-xs text-zinc-500">
                                        Checkout
                                    </dt>
                                    <dd className="mt-0.5 text-lg font-semibold text-zinc-100">
                                        Never
                                    </dd>
                                </div>
                            </dl>
                        </div>
                        <HeroPreview />
                    </div>
                </section>

                <section className="border-b border-zinc-800/80 bg-zinc-900/40 py-16 sm:py-20">
                    <div className="mx-auto max-w-6xl px-4 sm:px-6">
                        <h2 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
                            How It Works
                        </h2>
                        <p className="mt-2 max-w-xl text-sm text-zinc-400">
                            Three Steps From Question To a Link List You Can
                            Verify Yourself.
                        </p>
                        <ol className="mt-10 grid gap-8 md:grid-cols-3">
                            {STEPS.map((step, index) => (
                                <li
                                    key={step.title}
                                    className="border-l border-zinc-700 pl-5"
                                >
                                    <span className="text-xs font-medium tabular-nums text-zinc-500">
                                        {String(index + 1).padStart(2, "0")}
                                    </span>
                                    <h3 className="mt-2 text-base font-semibold text-zinc-100">
                                        {step.title}
                                    </h3>
                                    <p className="mt-2 text-sm leading-relaxed text-zinc-400">
                                        {step.body}
                                    </p>
                                </li>
                            ))}
                        </ol>
                    </div>
                </section>

                <section
                    id="sources"
                    className="bg-zinc-50 py-16 text-zinc-900 sm:py-20"
                >
                    <div className="mx-auto max-w-6xl px-4 sm:px-6">
                        <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">
                            Allowlisted Sources
                        </h2>
                        <p className="mt-2 max-w-2xl text-sm text-zinc-600">
                            Five core domains from the product spec — two
                            trusted sites each. Extended categories use the same
                            allowlist model.
                        </p>
                        <ul className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                            {CORE_SOURCE_DOMAINS.map((domain) => (
                                <li
                                    key={domain.id}
                                    className="rounded-xl border border-zinc-200 bg-white p-5 shadow-sm"
                                >
                                    <p className="text-xs font-medium text-zinc-500">
                                        {domain.label}
                                    </p>
                                    <h3 className="mt-1 text-base font-semibold text-zinc-900">
                                        {domain.description}
                                    </h3>
                                    <p className="mt-3 font-mono text-xs text-zinc-500">
                                        {domain.primary}
                                        <span className="text-zinc-300">
                                            {" "}
                                            ·{" "}
                                        </span>
                                        {domain.secondary}
                                    </p>
                                </li>
                            ))}
                            <li className="flex flex-col justify-center rounded-xl border border-dashed border-zinc-300 bg-zinc-100/80 p-5">
                                <h3 className="text-base font-semibold text-zinc-800">
                                    Extended
                                </h3>
                                <p className="mt-2 text-sm leading-relaxed text-zinc-600">
                                    {EXTENDED_SOURCE_HINT}
                                </p>
                            </li>
                        </ul>
                    </div>
                </section>

                <section className="border-t border-zinc-800/80 py-16 sm:py-20">
                    <div className="mx-auto max-w-6xl px-4 sm:px-6">
                        <h2 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
                            Built With Clear Boundaries
                        </h2>
                        <ul className="mt-10 grid gap-4 md:grid-cols-3">
                            {TRUST.map((item) => (
                                <li
                                    key={item.title}
                                    className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-5"
                                >
                                    <h3 className="text-base font-semibold text-zinc-100">
                                        {item.title}
                                    </h3>
                                    <p className="mt-2 text-sm leading-relaxed text-zinc-400">
                                        {item.body}
                                    </p>
                                </li>
                            ))}
                        </ul>
                        <div className="mt-14 flex flex-col items-start justify-between gap-6 rounded-xl border border-zinc-800 bg-zinc-900 p-8 sm:flex-row sm:items-center">
                            <div>
                                <p className="text-lg font-semibold text-white">
                                    Try a Search
                                </p>
                                <p className="mt-1 text-sm text-zinc-400">
                                    Live Preview, History, Exports, And Run
                                    Settings — All In The Workspace.
                                </p>
                            </div>
                            <Link
                                href="/app"
                                className="inline-flex shrink-0 rounded-lg bg-zinc-100 px-5 py-2.5 text-sm font-semibold text-zinc-900 transition hover:bg-white"
                            >
                                Go To App
                            </Link>
                        </div>
                    </div>
                </section>
            </main>

            <Footer tone="dark" />
        </div>
    );
};

export default Home;
