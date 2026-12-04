import { useEffect, useState } from "react";
import { API_BASE } from "../apiConfig";
import "./ServerWakeBanner.css";

// The free-tier backend sleeps when idle and takes up to a minute or two to boot.
// This checks /api/health on load and, only if it is slow or failing, shows a
// small banner and keeps polling until the server answers.
const SLOW_MS = 2500;       // show the banner if the first check takes longer than this
const POLL_MS = 5000;       // retry interval while waking
const REQUEST_MS = 15000;   // per-request timeout
const LONG_MS = 180000;     // after this, say it is taking longer than usual

async function serverIsUp() {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), REQUEST_MS);
  try {
    const res = await fetch(`${API_BASE}/api/health`, { signal: ctrl.signal, cache: "no-store" });
    if (!res.ok) return false;
    const data = await res.json();  // a sleeping Space answers with an HTML page, not JSON
    return typeof data?.status === "string";
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

export default function ServerWakeBanner() {
  // checking -> hidden (fast)  |  checking -> waking -> (slow) -> ready -> hidden
  const [state, setState] = useState("checking");

  useEffect(() => {
    let cancelled = false;
    let retry;
    const started = Date.now();
    const slow = setTimeout(() => {
      if (!cancelled) setState((s) => (s === "checking" ? "waking" : s));
    }, SLOW_MS);

    const check = async () => {
      const up = await serverIsUp();
      if (cancelled) return;
      if (up) {
        clearTimeout(slow);
        setState((s) => (s === "checking" ? "hidden" : "ready"));
        return;
      }
      setState(Date.now() - started > LONG_MS ? "slow" : "waking");
      retry = setTimeout(check, POLL_MS);
    };
    check();

    return () => {
      cancelled = true;
      clearTimeout(slow);
      clearTimeout(retry);
    };
  }, []);

  useEffect(() => {
    if (state !== "ready") return undefined;
    const t = setTimeout(() => setState("hidden"), 3000);
    return () => clearTimeout(t);
  }, [state]);

  if (state === "checking" || state === "hidden") return null;

  const text = {
    waking: "Waking up the server… this can take up to a minute after a quiet spell.",
    slow: "The server is taking longer than usual to start. Still trying…",
    ready: "Server is ready.",
  }[state];

  return (
    <div className={`server-wake-banner server-wake-banner--${state}`} role="status" aria-live="polite">
      {state !== "ready" && <span className="server-wake-spinner" aria-hidden="true" />}
      <span>{text}</span>
    </div>
  );
}
