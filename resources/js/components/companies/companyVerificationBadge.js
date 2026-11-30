import { Badge, BadgeAlert, BadgeCheck, BadgeX, Clock, ShieldCheck } from "lucide-react";

const VERIFICATION_BADGES = new Map([
  ["verified", [BadgeCheck, "Verified", "#466a56"]],
  ["unverified", [BadgeAlert, "Unverified", "#9c6648"]],
  ["rejected", [BadgeX, "Verification rejected", "#a63d35"]],
  ["verification rejected", [BadgeX, "Verification rejected", "#a63d35"]],
  ["not yet verified", [Badge, "Not yet verified", "#746b64"]],
  ["pending", [Clock, "Pending verification", "#89601f"]],
  ["pending verification", [Clock, "Pending verification", "#89601f"]],
  ["trusted", [ShieldCheck, "Trusted business", "#466a56"]],
  ["trusted business", [ShieldCheck, "Trusted business", "#466a56"]],
]);

export function companyVerificationBadge(value) {
  const status = String(value ?? "").trim();
  const key = status.toLowerCase().replace(/[_-]+/g, " ").replace(/\s+/g, " ");
  return VERIFICATION_BADGES.get(key) ?? [Badge, status || "Verification status unavailable", "#746b64"];
}
