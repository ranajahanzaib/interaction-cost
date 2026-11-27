"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import type { FormEvent } from "react";
import { useEffect, useState } from "react";

const api = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const pages: Record<
  string,
  {
    title: string;
    eyebrow: string;
    description: string;
    endpoint?: string;
    links?: string[];
  }
> = {
  overview: {
    title: "Research overview",
    eyebrow: "OBSERVATORY / 01",
    description:
      "Observed summaries from the locally registered dataset. No dataset means no research statistics.",
    endpoint: "/api/v1/analytics/overview",
  },
  predict: {
    title: "Prediction laboratory",
    eyebrow: "INFERENCE / 01",
    description:
      "Predictions use only an initial request. Submit text in the lab, and review the mode and limitations with every result.",
    links: ["Open the request lab"],
  },
  explorer: {
    title: "Conversation explorer",
    eyebrow: "OBSERVATORY / 02",
    description:
      "Explore observed turn distributions without exposing transcript text.",
    endpoint: "/api/v1/analytics/distributions",
  },
  conversations: {
    title: "Conversation records",
    eyebrow: "DATA / 01",
    description:
      "Paginated, privacy-safe record summaries. Transcript contents are never returned.",
    endpoint: "/api/v1/conversations",
  },
  features: {
    title: "Feature intelligence",
    eyebrow: "METHOD / 01",
    description:
      "Inspect the deterministic initial-message feature registry and its limitations.",
    endpoint: "/api/v1/features",
  },
  explainability: {
    title: "Explainability",
    eyebrow: "METHOD / 02",
    description:
      "Local and global explanations are shown only when compatible artifacts exist. No importance values are fabricated.",
    endpoint: "/api/v1/models/interactioncost-local/importance",
  },
  models: {
    title: "Model registry",
    eyebrow: "MODELS / 01",
    description:
      "Registered model modes and the evaluation artifacts available for inspection.",
    endpoint: "/api/v1/models",
  },
  experiments: {
    title: "Experiments",
    eyebrow: "RESEARCH / 01",
    description:
      "Completed run manifests only. No synthetic experiment histories are generated.",
    endpoint: "/api/v1/experiments",
  },
  calibration: {
    title: "Calibration laboratory",
    eyebrow: "RELIABILITY / 01",
    description:
      "Calibration outputs require held-out predictions. This view reports unavailable when they have not been generated.",
    endpoint: "/api/v1/models/interactioncost-local/calibration",
  },
  ablation: {
    title: "Feature ablation",
    eyebrow: "RESEARCH / 02",
    description:
      "Comparable ablation runs require training artifacts and matched data partitions.",
    endpoint: "/api/v1/ablation",
  },
  compare: {
    title: "Request comparison",
    eyebrow: "INFERENCE / 02",
    description:
      "Compare two or more initial requests using the active model. Differences are associations, not causal effects.",
    links: ["Open the request lab"],
  },
  datasets: {
    title: "Dataset catalog",
    eyebrow: "DATA / 02",
    description:
      "Source access and terms are documented before acquisition. Gated data remains subject to user authorization.",
    endpoint: "/api/v1/datasets",
  },
  annotations: {
    title: "Annotation review",
    eyebrow: "LABEL QUALITY / 01",
    description:
      "Annotation storage and review workflows are not enabled in this build. Weak labels are not verified ground truth.",
  },
  methodology: {
    title: "Research methodology",
    eyebrow: "METHOD / 03",
    description:
      "Targets describe observed conversation patterns. They do not measure task completion, satisfaction, correctness, or human effort.",
    links: ["Read methodology", "Read labeling protocol"],
  },
  reports: {
    title: "Research reports",
    eyebrow: "RESEARCH / 03",
    description:
      "Reports appear only when generated from completed experiment artifacts.",
    endpoint: "/api/v1/reports",
  },
  about: {
    title: "About InteractionCost",
    eyebrow: "PROJECT / 01",
    description:
      "An open research platform for studying how initial requests relate to observed human–AI conversation patterns.",
    links: ["Read architecture", "Read limitations"],
  },
};

export default function WorkspacePage() {
  const params = useParams<{ workspace: string }>();
  const page = pages[params.workspace];
  const [data, setData] = useState<unknown>(null);
  const [error, setError] = useState("");
  const [requestA, setRequestA] = useState("");
  const [requestB, setRequestB] = useState("");
  const [comparison, setComparison] = useState<Record<string, unknown> | null>(
    null,
  );
  const [comparing, setComparing] = useState(false);
  useEffect(() => {
    if (!page?.endpoint) return;
    const controller = new AbortController();
    fetch(`${api}${page.endpoint}`, { signal: controller.signal })
      .then(async (response) => {
        const body = await response.json();
        if (!response.ok)
          throw new Error(
            body.detail?.message ?? "This data is currently unavailable.",
          );
        return body;
      })
      .then(setData)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted)
          setError(
            reason instanceof Error
              ? reason.message
              : "Could not reach the local API.",
          );
      });
    return () => controller.abort();
  }, [page]);
  async function compareRequests(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setComparing(true);
    setError("");
    setComparison(null);
    try {
      const response = await fetch(`${api}/api/v1/predict/compare`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          requests: [{ text: requestA }, { text: requestB }],
        }),
      });
      const body = await response.json();
      if (!response.ok)
        throw new Error(
          body.detail?.message ?? "The comparison model is unavailable.",
        );
      setComparison(body);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Could not reach the local API.",
      );
    } finally {
      setComparing(false);
    }
  }
  if (!page)
    return (
      <main className="workspace">
        <Link href="/">← InteractionCost</Link>
        <h1>Workspace not found</h1>
        <p>This route is not part of the research interface.</p>
      </main>
    );
  return (
    <main className="workspace">
      <header className="workspace-header">
        <Link className="brand" href="/">
          <span className="brand-mark">ic</span>
          <span>
            Interaction<span className="brand-light">Cost</span>
          </span>
        </Link>
        <nav aria-label="Research navigation">
          {Object.keys(pages).map((slug) => (
            <Link key={slug} href={`/${slug}`}>
              {pages[slug].title}
            </Link>
          ))}
        </nav>
      </header>
      <section className="workspace-content">
        <div className="eyebrow">{page.eyebrow}</div>
        <h1>{page.title}</h1>
        <p className="workspace-description">{page.description}</p>
        {page.links?.map((label) => (
          <p key={label}>
            <Link
              className="text-link"
              href={label === "Open the request lab" ? "/#lab" : "/#method"}
            >
              {label} ↗
            </Link>
          </p>
        ))}
        {params.workspace === "compare" && (
          <form className="compare-form" onSubmit={compareRequests}>
            <label>
              Request A
              <textarea
                required
                maxLength={12000}
                value={requestA}
                onChange={(event) => setRequestA(event.target.value)}
                placeholder="Describe the first initial request"
              />
            </label>
            <label>
              Request B
              <textarea
                required
                maxLength={12000}
                value={requestB}
                onChange={(event) => setRequestB(event.target.value)}
                placeholder="Describe an alternative formulation"
              />
            </label>
            <button
              className="button button-primary"
              type="submit"
              disabled={comparing || !requestA.trim() || !requestB.trim()}
            >
              {comparing ? "Comparing…" : "Compare with active model"} →
            </button>
            {error && <p role="alert">{error}</p>}
            {comparison && (
              <>
                <div className="workspace-data">
                  <div className="panel-heading">
                    <span>MODEL COMPARISON</span>
                    <span>ASSOCIATION ONLY</span>
                  </div>
                  <pre>{JSON.stringify(comparison, null, 2)}</pre>
                </div>
                <p className="workspace-description">
                  Prediction differences do not show that rewording causes a
                  different conversation outcome.
                </p>
              </>
            )}
          </form>
        )}
        {page.endpoint && (
          <section className="workspace-data" aria-live="polite">
            <div className="panel-heading">
              <span>LIVE LOCAL DATA</span>
              <span>{error ? "UNAVAILABLE" : data ? "LOADED" : "LOADING"}</span>
            </div>
            {error ? (
              <p role="status">{error}</p>
            ) : data ? (
              <pre>{JSON.stringify(data, null, 2)}</pre>
            ) : (
              <p>Loading registered research data…</p>
            )}
          </section>
        )}
        <aside className="workspace-note">
          Observed association only · Conversation length does not measure
          effort or success.
        </aside>
      </section>
    </main>
  );
}
