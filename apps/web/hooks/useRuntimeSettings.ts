"use client";

import { useCallback, useEffect, useState } from "react";

import { fetchRuntimeSettings, updateRuntimeSettings } from "@/lib/agent-api";
import type { RuntimeSettings } from "@/lib/agent-types";
import { humanizeRunMessage, alerts } from "@/lib/ui-copy";

export function useRuntimeSettings(disabled?: boolean) {
    const [settings, setSettings] = useState<RuntimeSettings | null>(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const reload = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const data = await fetchRuntimeSettings();
            setSettings(data);
        } catch (err) {
            const raw = err instanceof Error ? err.message : String(err);
            setError(humanizeRunMessage(raw, alerts.networkError));
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        let cancelled = false;
        const load = async () => {
            try {
                const data = await fetchRuntimeSettings();
                if (!cancelled) {
                    setSettings(data);
                    setError(null);
                }
            } catch (err) {
                if (!cancelled) {
                    const raw =
                        err instanceof Error ? err.message : String(err);
                    setError(humanizeRunMessage(raw, alerts.networkError));
                }
            } finally {
                if (!cancelled) {
                    setLoading(false);
                }
            }
        };
        void load();
        return () => {
            cancelled = true;
        };
    }, []);

    const patch = useCallback(
        async (partial: { agent_max_steps?: number; headless?: boolean }) => {
            if (disabled) {
                return;
            }
            setSaving(true);
            setError(null);
            try {
                const data = await updateRuntimeSettings(partial);
                setSettings(data);
            } catch (err) {
                const raw = err instanceof Error ? err.message : String(err);
                setError(humanizeRunMessage(raw, alerts.networkError));
                throw err;
            } finally {
                setSaving(false);
            }
        },
        [disabled],
    );

    return { settings, loading, saving, error, reload, patch };
}
