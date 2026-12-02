export function getAgentBaseUrl(): string {
    const fromEnv = process.env.NEXT_PUBLIC_AGENT_URL?.replace(/\/$/, "");
    if (fromEnv) {
        return fromEnv;
    }
    return "http://localhost:8000";
}
