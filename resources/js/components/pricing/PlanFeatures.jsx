import React from "react";
import { Check } from "lucide-react";
import "./PlanFeatures.css";

export default function PlanFeatures({ features }) {
  return (
    <ul className="ray-plan-features" aria-label="Included features" role="list">
      {features.map((feature) => (
        <li key={feature}>
          <span className="ray-plan-features__check" aria-hidden="true">
            <Check size={13} strokeWidth={2.5} />
          </span>
          <span>{feature}</span>
        </li>
      ))}
    </ul>
  );
}
