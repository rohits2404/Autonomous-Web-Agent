export const workspace = {
    title: "Research Assistant",
    subtitle:
        "Pick What You Need, Ask A Question, And We’ll Browse Trusted Sites For You.",
    questionLabel: "What Should We Look For?",
    questionPlaceholder:
        "For Example: Best Books To Learn JavaScript, Or Headphones Under $150…",
    runButton: "Start Search",
    runningButton: "Searching…",
    newRun: "Start Over",
    stopSearch: "Stop Search",
    continueSearch: "Continue Search",
    exportLabel: "Download Results",
    toolsTitle: "Category",
    toolsHint: "Where We Usually Search",
    previewTitle: "Live Preview",
    previewHint: "Pages Open Here As We Search — You Stay In Control.",
    previewEmptyTitle: "Nothing Playing Yet",
    previewEmptyBody:
        "Press Start Search And You’ll See The Page Here In Real Time.",
    resultsTitle: "Your Links",
    resultsHint:
        "Tap A Link To Open It In A New Tab. We Never Check Out Or Pay For You.",
    resultsEmpty: "Links Will Show Up Here When The Search Finishes.",
    footer: "Trusted Sites Only · We Pause If A Sign-In Or Verification Is Needed",
    sourcesPrefix: "We May Use",
} as const;

export const settingsCopy = {
    title: "Run Settings",
    hint: "Applies To The Next Search On This Machine.",
    loading: "Loading Settings…",
    saving: "Saving…",
    maxStepsLabel: "Max Steps",
    maxStepsHint: "1–50 Browser Actions Per Search. Use 25 For Longer Demos.",
    showBrowserLabel: "Show Browser Window",
    showBrowserHint: "Off = Headless (Faster). On = Visible In Live Preview.",
    keysNote:
        "API Keys (Groq, LangSmith) Stay In Server .env — Not Editable Here.",
} as const;

export const runPhase = {
    idle: "Ready",
    starting: "Getting Ready",
    running: "Searching",
    completed: "Finished",
    failed: "Couldn’t Finish",
    cancelled: "Stopped",
    paused: "Needs You",
} as const;

export const runStage = {
    idle: "Ready When You Are",
    idleHint: "Choose A Category And Ask Your Question Above.",
    starting: "Connecting…",
    queued: "Opening A Fresh Browser Tab…",
    firstPage: "Loading The First Page…",
    navigate: "Opening A Helpful Page…",
    click: "Reading What’s On The Page…",
    scroll: "Looking For Good Links…",
    type: "Typing Your Search…",
    wait: "Waiting For The Page…",
    gather: "Putting Your Link List Together…",
    working: "Still Searching…",
    done: "All Set — Check Your Links Below",
    failed: "Something Went Wrong — Try Again Or Rephrase Your Question",
    stopping: "Stopping Search…",
    cancelled: "Search Stopped",
    paused: "Waiting For You — Finish Sign-In Or CAPTCHA, Then Continue",
} as const;

export const alerts = {
    partialTitle: "Here’s What We Found So Far",
    partialDefault:
        "We Stopped Early But Saved Useful Links From The Last Page. You Can Run Again For More.",
    failedTitle: "Search Didn’t Complete",
    failedDefault:
        "We Couldn’t Find Solid Links This Time. Try A Shorter Question Or Pick A Different Category.",
    stoppedTitle: "Search Stopped",
    stoppedDefault:
        "You Stopped This Search. Start Again Whenever You’re Ready.",
    needHuman:
        "This Site Needs You For A Moment (Sign-In Or Verification). Complete It In The Browser, Then Try Again.",
    networkError:
        "We Lost Connection To The Server. Check That The App Is Running And Try Again.",
    unknownError: "Something Unexpected Happened. Please Try Once More.",
    notASearch:
        "That Looks Like Chat, Not A Search. Ask What To Find — For Example: Headphones Under $50 With Links.",
} as const;

export const resultMessages = {
    done: "Here Are The Links We Picked For You.",
    needHuman: alerts.needHuman,
} as const;

/** Turn Backend/API Text Into Something Readable; Fall Back When Empty. */
export function humanizeRunMessage(
    raw: string | null | undefined,
    fallback: string,
): string {
    if (!raw?.trim()) {
        return fallback;
    }
    const lower = raw.toLowerCase();
    if (
        lower.includes("prompt_not_actionable") ||
        lower.includes("not a search request")
    ) {
        return alerts.notASearch;
    }
    if (lower.includes("pulling links") || lower.includes("last page")) {
        return alerts.partialDefault;
    }
    if (lower.includes("stopped after") && lower.includes("step")) {
        return alerts.partialDefault;
    }
    if (lower.includes("allowlist") || lower.includes("blocked url")) {
        return "That Link Isn’t On Our Trusted List, So We Skipped It.";
    }
    if (
        lower.includes("rate limit") ||
        lower.includes("429") ||
        lower.includes("rate_limit_exceeded")
    ) {
        if (lower.includes("tokens per day") || lower.includes("tpd")) {
            return "Daily AI Quota Is Used Up — Try Again In A Few Minutes Or Tomorrow.";
        }
        return "Too Many Requests At Once — Wait A Minute And Try Again.";
    }
    if (lower.includes("structured output failed") && lower.includes("429")) {
        return "Daily AI Quota Is Used Up — Try Again In A Few Minutes Or Tomorrow.";
    }
    if (
        lower.includes("groq") ||
        lower.includes("llm structured output failed")
    ) {
        return "Our AI Service Is Busy. Wait A Moment And Try Again.";
    }
    if (lower.includes("tool_use") || lower.includes("tool choice")) {
        return "The AI Hiccuped — Please Run Your Search Again.";
    }
    if (
        lower.includes("need_human") ||
        lower.includes("captcha") ||
        lower.includes("login")
    ) {
        return alerts.needHuman;
    }
    if (
        lower.includes("elementhandle.fill") ||
        lower.includes("not an <input>") ||
        lower.includes("element is not an")
    ) {
        return "We Hit A Snag With That Site’s Search Box. Please Try Again Or Pick Another Category.";
    }
    if (lower.includes("timeout") || lower.includes("timed out")) {
        return "The Page Took Too Long To Load. Try Again In A Moment.";
    }
    if (
        lower.includes("execution context was destroyed") ||
        lower.includes("context was destroyed")
    ) {
        return "The Page Changed While We Were Working. Please Run Your Search Again.";
    }
    return raw.length > 120 ? alerts.unknownError : raw;
}
