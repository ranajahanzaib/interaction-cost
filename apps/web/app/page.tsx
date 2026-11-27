"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

const examples = [
  "What is the capital of France?",
  "Build a responsive portfolio website with projects, an accessible contact form, dark mode, tests, and deployment notes.",
  "Plan a two-week trip to Japan with a daily itinerary, transit options, a $3,000 budget, and rainy-day alternatives.",
];

type Prediction = {
  available: boolean;
  reason?: string;
  expected_user_turns?: number;
  followup_probability?: number;
  predictive_interval?: number[] | null;
  mode?: string;
  domain?: { name: string; method?: string }[];
  language?: { code: string; method?: string };
  explanations?: { feature: string; value: number; direction: string }[];
  limitations?: string[];
  warnings?: string[];
  probability_status?: string;
};

const api = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function Home() {
  const [request, setRequest] = useState("");
  const [result, setResult] = useState<Prediction | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [serviceMode, setServiceMode] = useState("checking local service");

  useEffect(() => {
    fetch(`${api}/api/v1/status`)
      .then((response) => response.json())
      .then((status) => {
        setServiceMode(
          status.artifact_available
            ? "local trained artifact"
            : status.synthetic_demo_available
              ? "synthetic demonstration"
              : "model unavailable",
        );
      })
      .catch(() => setServiceMode("API offline"));
  }, []);

  async function analyze() {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const response = await fetch(`${api}/api/v1/predict`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ text: request }),
      });
      const payload = await response.json();
      if (!response.ok)
        throw new Error(
          payload.detail?.message ?? "The prediction service is unavailable.",
        );
      setResult(payload);
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "Could not reach the local API.",
      );
    } finally {
      setLoading(false);
    }
  }

  const percent = (result?.followup_probability ?? 0) * 100;
  return (
    <main className="site-shell">
      <header className="topbar">
        <Link className="brand" href="/" aria-label="InteractionCost home">
          <span className="brand-mark">ic</span>
          <span>
            Interaction<span className="brand-light">Cost</span>
          </span>
        </Link>
        <nav className="top-nav" aria-label="Main navigation">
          <Link className="active" href="/overview">
            Research
          </Link>
          <Link href="/methodology">Methodology</Link>
          <Link href="/datasets">Datasets</Link>
          <Link href="/models">Models</Link>
        </nav>
        <a className="top-action" href="#lab">
          Open the lab <span aria-hidden="true">↗</span>
        </a>
      </header>

      <section className="hero">
        <div className="hero-copy">
          <div className="eyebrow">
            <span className="pulse" /> CONVERSATIONAL EFFORT INTELLIGENCE
          </div>
          <h1>
            Every conversation
            <br />
            has a <em>cost.</em>
          </h1>
          <p className="hero-lede">
            A research observatory for the patterns behind human–AI interaction.
            Start with a request. Explore the conversation that might follow.
          </p>
          <div className="hero-actions">
            <a className="button button-primary" href="#lab">
              Analyze a request <span aria-hidden="true">↓</span>
            </a>
            <a className="text-link" href="#method">
              Explore the research <span aria-hidden="true">↗</span>
            </a>
          </div>
          <div className="hero-note">
            <span className="note-line" />
            Predictive associations, not measures of task difficulty or human
            effort.
          </div>
        </div>

        <div className="flow-card" aria-label="Illustrative conversation paths">
          <div className="flow-head">
            <span>INTERACTION PATHWAYS</span>
            <span className="demo-tag">ILLUSTRATIVE</span>
          </div>
          <div className="flow-visual">
            <svg
              className="flow-lines"
              viewBox="0 0 540 326"
              role="img"
              aria-label="One request branches into different possible conversation pathways"
            >
              <path d="M110 162 C190 162 180 54 270 54 S340 54 405 54" />
              <path d="M110 162 C190 162 190 130 270 130 S340 130 405 130" />
              <path d="M110 162 C190 162 190 204 270 204 S340 204 405 204" />
              <path d="M110 162 C190 162 180 278 270 278 S340 278 405 278" />
              <circle cx="270" cy="54" r="4" />
              <circle cx="270" cy="130" r="4" />
              <circle cx="270" cy="204" r="4" />
              <circle cx="270" cy="278" r="4" />
            </svg>
            <div className="origin-node">
              <span className="node-icon">↗</span>
              <span>Initial request</span>
            </div>
            <div className="path-label p1">
              <i className="path-dot cyan" />
              Single exchange
            </div>
            <div className="path-label p2">
              <i className="path-dot violet" />
              Follow-up
            </div>
            <div className="path-label p3">
              <i className="path-dot amber" />
              Clarification
            </div>
            <div className="path-label p4">
              <i className="path-dot green" />
              Multi-stage
            </div>
          </div>
          <div className="flow-foot">
            <span>Observed patterns vary by request and context.</span>
            <span>FIG 01</span>
          </div>
        </div>
      </section>

      <section className="signal-strip" aria-label="Research focus">
        <div>
          <span className="strip-index">01</span>
          <span>REQUEST STRUCTURE</span>
        </div>
        <div>
          <span className="strip-index">02</span>
          <span>OBSERVED INTERACTION</span>
        </div>
        <div>
          <span className="strip-index">03</span>
          <span>PREDICTIVE UNCERTAINTY</span>
        </div>
        <div className="strip-status">
          <span className="status-dot" /> {serviceMode.toUpperCase()}
        </div>
      </section>

      <section className="lab-section" id="lab">
        <div className="section-intro">
          <div className="eyebrow">
            THE PREDICTION LABORATORY{" "}
            <span className="section-number">/ 01</span>
          </div>
          <h2>Begin with the first message.</h2>
          <p>
            Explore how its structure relates to observed conversation patterns.
            Your request stays in this browser session and is not stored by
            default.
          </p>
        </div>
        <div className="lab-grid">
          <div className="editor-panel">
            <div className="panel-heading">
              <span>INITIAL REQUEST</span>
              <span className="live-label">
                <i /> READY
              </span>
            </div>
            <label className="sr-only" htmlFor="request">
              Enter an initial request
            </label>
            <textarea
              id="request"
              maxLength={12000}
              placeholder="What would you like to understand about a conversation?"
              value={request}
              onChange={(event) => setRequest(event.target.value)}
            />
            <div className="editor-bottom">
              <span>{request.length.toLocaleString()} / 12,000 characters</span>
              <button
                className="clear-button"
                onClick={() => {
                  setRequest("");
                  setResult(null);
                  setError("");
                }}
                type="button"
              >
                Clear
              </button>
            </div>
            <div className="example-group">
              <div className="panel-heading small">
                <span>TRY AN EXAMPLE</span>
                <span>ORIGINAL PROMPTS</span>
              </div>
              {examples.map((example, index) => (
                <button
                  key={example}
                  className="example-button"
                  onClick={() => {
                    setRequest(example);
                    setResult(null);
                  }}
                  type="button"
                >
                  <span className="example-index">0{index + 1}</span>
                  <span>{example}</span>
                  <span className="example-arrow">↗</span>
                </button>
              ))}
            </div>
            <button
              className="button button-primary analyze-button"
              disabled={!request.trim() || loading}
              onClick={analyze}
              type="button"
            >
              {loading ? "Analyzing…" : "Analyze request"}
              <span aria-hidden="true">→</span>
            </button>
            {error && (
              <p className="error-box" role="alert">
                {error}{" "}
                <span>Check that the local API is running on port 8000.</span>
              </p>
            )}
          </div>
          <div className="results-panel" aria-live="polite">
            {!result ? (
              <div className="empty-result">
                <div className="empty-orbit">
                  <span>ic</span>
                  <i />
                  <b />
                </div>
                <div className="eyebrow">AWAITING A REQUEST</div>
                <p>
                  Predictions and feature signals will appear here after
                  analysis.
                </p>
                <div className="empty-hint">
                  <span>↳</span> Select an example or write your own
                </div>
              </div>
            ) : result.available ? (
              <>
                <div className="result-top">
                  <div className="eyebrow">
                    MODEL OUTPUT{" "}
                    <span className="section-number">
                      / {result.mode === "synthetic-demo" ? "DEMO" : "RESEARCH"}
                    </span>
                  </div>
                  <span className="model-pill">
                    {result.mode === "synthetic-demo"
                      ? "SYNTHETIC MODEL"
                      : "LOCAL ARTIFACT"}
                  </span>
                </div>
                {result.mode === "synthetic-demo" && (
                  <div className="demo-warning">
                    Demonstration only · trained on synthetic examples, not
                    validated against real conversations.
                  </div>
                )}
                <div className="metric-row">
                  <div>
                    <span className="metric-label">
                      EXPECTED OBSERVED TURNS
                    </span>
                    <strong>{result.expected_user_turns?.toFixed(1)}</strong>
                    <span className="metric-sub">
                      user messages, including the initial request
                    </span>
                  </div>
                  <div className="interval">
                    <span className="metric-label">PREDICTION RANGE</span>
                    <strong>
                      {result.predictive_interval
                        ? `${result.predictive_interval[0].toFixed(0)}–${result.predictive_interval[1].toFixed(0)}`
                        : "—"}
                    </strong>
                    <span className="metric-sub">
                      not estimated for this model
                    </span>
                  </div>
                </div>
                <div className="probability-block">
                  <div className="probability-heading">
                    <span>
                      FOLLOW-UP SCORE ·{" "}
                      {result.probability_status?.toUpperCase()}
                    </span>
                    <strong>{Math.round(percent)}%</strong>
                  </div>
                  <div className="probability-track">
                    <span style={{ width: `${percent}%` }} />
                  </div>
                  <div className="probability-caption">
                    <span>Initial request only</span>
                    <span>Subsequent user message</span>
                  </div>
                </div>
                <div className="result-details">
                  <div>
                    <span className="detail-label">LIKELY DOMAIN</span>
                    <strong>
                      {result.domain?.[0]?.name ?? "Unclassified"}
                    </strong>
                    <span className="metric-sub">keyword heuristic</span>
                  </div>
                  <div>
                    <span className="detail-label">LANGUAGE SIGNAL</span>
                    <strong>
                      {result.language?.code === "und"
                        ? "Unknown"
                        : result.language?.code}
                    </strong>
                    <span className="metric-sub">
                      identification unavailable
                    </span>
                  </div>
                </div>
                <div className="explain-block">
                  <div className="panel-heading small">
                    <span>VISIBLE INPUT SIGNALS</span>
                    <span>RAW FEATURE VALUES</span>
                  </div>
                  {result.explanations?.slice(0, 3).map((item) => (
                    <div className="signal-row" key={item.feature}>
                      <span>{item.feature.replaceAll("_", " ")}</span>
                      <div>
                        <i
                          style={{
                            width: `${Math.min(100, item.value * 12 + 8)}%`,
                          }}
                        />
                      </div>
                      <b>{item.value.toFixed(0)}</b>
                    </div>
                  ))}
                </div>
                <p className="result-limitation">
                  Conversation length does not measure task success,
                  satisfaction, or human effort. Associations do not establish
                  causality.
                </p>
              </>
            ) : (
              <div className="empty-result">
                <div className="eyebrow">MODEL UNAVAILABLE</div>
                <p>{result.reason}</p>
                <a href="#method" className="text-link">
                  Set up a research model ↗
                </a>
              </div>
            )}
          </div>
        </div>
      </section>

      <section className="method-section" id="method">
        <div className="method-copy">
          <div className="eyebrow">
            A DIFFERENT LENS <span className="section-number">/ 02</span>
          </div>
          <h2>
            Conversation length is an observation. Human effort is something
            else.
          </h2>
          <p>
            A long exchange can reflect curiosity, collaboration, a correction,
            or a model’s mistake. A short one doesn’t prove a task was
            completed. InteractionCost studies what was observed, and keeps
            those boundaries visible.
          </p>
        </div>
        <div className="method-points">
          <div>
            <span>01</span>
            <p>
              <b>Initial-message inputs</b>Only information available at the
              start is used to make a prediction.
            </p>
          </div>
          <div>
            <span>02</span>
            <p>
              <b>Observed outcomes</b>Targets describe messages and interaction
              patterns in recorded conversations.
            </p>
          </div>
          <div>
            <span>03</span>
            <p>
              <b>Visible uncertainty</b>Predictions are associations, with
              limitations and provenance beside them.
            </p>
          </div>
        </div>
      </section>

      <footer className="footer">
        <Link className="brand" href="/">
          <span className="brand-mark">ic</span>
          <span>
            Interaction<span className="brand-light">Cost</span>
          </span>
        </Link>
        <span>Understanding the effort behind every conversation.</span>
        <span>Research observatory · Local-first</span>
      </footer>
    </main>
  );
}
