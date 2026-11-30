import React from "react";
import Tooltip from "@mui/material/Tooltip";
import { Badge, Check, Clock, Shield } from "lucide-react";
import "./trustTierIcon.css";

const clean = (value, fallback = "") => String(value ?? "").trim() || fallback;

export const TRUST_TIERS = ["Platinum", "Gold", "Bronze", "Silver", "In progress", "Not tiered"];
const TRUST_TIER_DESCRIPTIONS = new Map([
  ["Platinum", "This badge identifies companies assigned the Platinum trust tier."],
  ["Gold", "This badge identifies companies assigned the Gold trust tier."],
  ["Bronze", "This badge identifies companies assigned the Bronze trust tier."],
  ["Silver", "This badge identifies companies assigned the Silver trust tier."],
  ["In progress", "A trust tier assessment is pending. A final tier has not been assigned."],
  ["Not tiered", "Raymoch has no trust tier recorded for this company."],
]);

export function trustTierLabel(value) {
  const label = clean(value, "Not tiered");
  const key = label.toLowerCase().replace(/[_-]+/g, " ").replace(/\s+/g, " ");
  if (key === "pending") return "In progress";
  return TRUST_TIERS.find((tier) => tier.toLowerCase() === key) ?? label;
}

export default function TrustTierIcon({ tier }) {
  const label = trustTierLabel(tier);
  const key = label.toLowerCase();
  const earned = TRUST_TIERS.slice(0, 4).includes(label);
  const Icon = earned ? Badge : key === "in progress" ? Clock : Shield;
  const description = TRUST_TIER_DESCRIPTIONS.get(label) ?? "This is the trust tier recorded in Raymoch.";
  return (
    <Tooltip
      describeChild
      title={`${label} — ${description}`}
      slotProps={{ tooltip: { sx: {
        bgcolor: "#271b15",
        color: "#fffdf9",
        borderRadius: "6px",
        fontSize: ".82rem",
        lineHeight: 1.35,
        px: 1.25,
        py: 0.75,
      } } }}
    >
      <span
        className={`atlas-tier-badge ${earned ? `is-${key} is-earned` : ""}`}
        role="img"
        tabIndex={0}
        aria-label={`Trust tier: ${label}`}
      >
        <Icon aria-hidden="true" />
        {earned && <Check className="atlas-tier-check" aria-hidden="true" />}
      </span>
    </Tooltip>
  );
}
