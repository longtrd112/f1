import { useEffect, useState } from "react";

// Generic data-fetching hook: encapsulates the loading, error, data
export interface FetchState<T> {
    data: T | null;
    loading: boolean;
    error: string | null;
}

export function useFetch<T>(
    fetcher: () => Promise<T>,
    deps: ReadonlyArray<unknown>,
): FetchState<T> {
    const [state, setState] = useState<FetchState<T>>({
        data: null,
        loading: true,
        error: null,
    });

    useEffect(() => {
        let cancelled = false;
        setState({ data: null, loading: true, error: null });

        fetcher()
            .then((data) => {
                // Guard against a stale request resolving after a newer one:
                // if the deps changed (component re-fetched), ignore this late response.
                if (!cancelled) setState({ data, loading: false, error: null });
            })
            .catch((e) => {
                if (!cancelled) {
                    setState({ data: null, loading: false, error: String(e) });
                }
            });

        return () => {
            cancelled = true;
        };
    }, deps);

    return state;
}
