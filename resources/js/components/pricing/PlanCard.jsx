import React from "react";
import { ArrowLeft } from "lucide-react";
import Tooltip from "@mui/material/Tooltip";
import PlanFeatures from "./PlanFeatures.jsx";

export default function PlanCard({
  id,
  title,
  badge,
  price,
  per,
  desc,
  features = [],
  primaryHref,
  onPrimaryClick,
  primaryLabel = "Continue",
  backHref,
  selected = false,
}) {
  return (
    <article className="plan" id ={id} data-plan={id} data-selected={String(selected)} aria-labelledby={`h-${id}`}>
      <h2 id={`h-${id}`}>
        {title} {badge ? <span className="badge">{badge}</span> : null}
      </h2>

      <div className="price">
        <strong>{price}</strong>
        <span>/mo</span>
        <em> {per}</em>
      </div>

      <p className="desc">{desc}</p>

      <PlanFeatures features={features} />

      <div className="actions">
        <Tooltip describeChild title="Return to account type selection.">
          <a className="back" href={backHref} aria-label="Back to account type selection">
            <ArrowLeft size={20} aria-hidden="true" />
          </a>
        </Tooltip>
        {onPrimaryClick ? (
          <button type="button" className="primary" onClick={onPrimaryClick}>{primaryLabel}</button>
        ) : (
          <a className="primary" href={primaryHref}>{primaryLabel}</a>
        )}
      </div>
    </article>
  );
}
