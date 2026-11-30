import React, { useState, useEffect } from "react";
import PlanFeatures from "../pricing/PlanFeatures.jsx";

export default function PlanCard({
  title,
  price,
  per,
  unitNote,
  description,
  features = [],
  loading,
  disabled,
  onCreate,
}) {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    if (!loading) return;
    setProgress(0);
    const timer = window.setInterval(() => setProgress((value) => Math.min(value + 4, 100)), 80);
    return () => window.clearInterval(timer);
  }, [loading]);

  return (
    <article className="card" aria-labelledby={`h-${title}`}>
      <div className="card-body">
        <h3 id={`h-${title}`}>{title}</h3>

        <div className="price-row">
          <strong>{price}</strong>
          <span>/{per}</span>
          {unitNote ? <em> {unitNote}</em> : null}
        </div>

        <p>{description}</p>

        <PlanFeatures features={features} />

        <div className="spacer">
          {loading && (
            <div
              style={{
                position: "relative",
                height: "8px",
                background: "rgba(0,0,0,0.05)",
                borderRadius: "4px",
                overflow: "hidden",
                marginTop: "12px",
              }}
            >
              <div
                style={{
                  width: `${progress}%`,
                  height: "100%",
                  background:
                    "linear-gradient(90deg, #06080aff, #0b191dff, #171819ff)",
                  backgroundSize: "200% 100%",
                  borderRadius: "4px",
                  animation: "shine 1.2s linear infinite",
                  transition: "width 0.1s ease-in-out",
                }}
              ></div>
              <style>
                {`
                  @keyframes shine {
                    0% { background-position: 200% 0; }
                    100% { background-position: -200% 0; }
                  }
                `}
              </style>
            </div>
          )}
        </div>
      </div>

      <div className="planbar" aria-label="Choose a plan">
         
        <button
          type="button"
          className="primary"
          disabled={disabled}
          onClick={onCreate}
          style={{
            opacity: disabled ? 0.6 : 1,
            cursor: disabled ? "not-allowed" : "pointer",
          }}
        >
          {loading ? "Loading..." : "Create"}
        </button>
      </div>
    </article>
  );
}
