import React, {useEffect,useMemo,useRef,useState,} from "react";

import Header from "../HorizontalNavigation.jsx";
import Footer from "../layout_master/Footer.jsx";

import "./matching-page.css";

const TYPE_LABELS = {
  business: "Business",
  investor: "Investor",
  founder: "Founder / Entrepreneur",
};

const GOALS = {
  business: [
    { value: "seek_investment", label: "Seek investment" },
    { value: "find_investor", label: "Find investors" },
  ],
  investor: [
    { value: "find_business", label: "Find businesses" },
    { value: "find_founder", label: "Find founders / ventures" },
    { value: "find_opportunity", label: "Find investment opportunities" },
  ],
  founder: [
    { value: "seek_investment", label: "Seek investment" },
    { value: "find_investor", label: "Find investors" },
  ],
};

// ------------------------------------------------------------
// Human-facing Matching goal presentation
// ------------------------------------------------------------
//
// GOALS above remains the canonical action vocabulary used
// against backend access.allowed_actions.
//
// GOAL_META only controls how those allowed actions are
// presented in the gateway UI.
// ------------------------------------------------------------

const GOAL_META = {
  seek_investment: {
    title: "Seek investment",
    description:
      "Prepare this profile to participate as an investment-seeking candidate.",
  },

  find_investor: {
    title: "Find investors",
    description:
      "Search for investors aligned with this funding request.",
  },

  find_business: {
    title: "Find businesses",
    description:
      "Discover businesses seeking investment that fit your investment mandate.",
  },

  find_founder: {
    title: "Find founders / ventures",
    description:
      "Discover founders and new ventures seeking capital.",
  },

  find_opportunity: {
    title: "Find investment opportunities",
    description:
      "Search structured Investment Opportunities.",
    deferred: true,
  },
};


// ------------------------------------------------------------
// UI stage
// ------------------------------------------------------------
//
// This controls presentation only.
//
// EXPLORE:
//   Human-facing entry cards.
// SETUP:
//   Confirm the acting profile and the path selected on Explore.
// APPLICATION:
//   Complete the path-specific source-input application.
//
// Engine execution paths remain backend-derived.
// ------------------------------------------------------------

const UI_STAGE = Object.freeze({
  EXPLORE: "explore",
  SETUP: "setup",
  APPLICATION: "application",
});


// ------------------------------------------------------------
// Explore card presentation
// ------------------------------------------------------------
//
// These cards are human-facing entry points. They select the
// user intent only; they never hard-code engine execution paths.
// ------------------------------------------------------------

const EXPLORE_CARD_META = {
  seek_investment: {
    eyebrow: "YOUR NEXT RAISE",
    title: "Put your opportunity in front of the right capital.",
    description:
      "Prepare the funding context investors need to understand what you are building and what you need next.",
    cta: "Seek investment",
    tone: "cream",
  },

  find_investor: {
    eyebrow: "YOUR NEXT INVESTOR",
    title: "Find capital that fits where you are going.",
    description:
      "Discover investors aligned with your market, stage, funding needs, and financing structure.",
    cta: "Find investors",
    tone: "bronze",
  },

  find_business: {
    eyebrow: "YOUR NEXT BUSINESS",
    title: "Find businesses worth backing.",
    description:
      "Discover businesses aligned with your sectors, markets, stage, and investment mandate.",
    cta: "Find businesses",
    tone: "amber",
  },

  find_founder: {
    eyebrow: "YOUR NEXT VENTURE",
    title: "Meet what is being built next.",
    description:
      "Discover founders and emerging ventures aligned with your investment interests.",
    cta: "Find ventures",
    tone: "espresso",
  },

  find_opportunity: {
    eyebrow: "YOUR NEXT OPPORTUNITY",
    title: "Explore structured opportunities.",
    description:
      "Discover structured investment opportunities across the Raymoch network.",
    cta: "Find opportunities",
    tone: "muted",
    deferred: true,
  },
};


// ------------------------------------------------------------
// Human-facing Investor classification labels
// ------------------------------------------------------------
//
// Canonical backend values are preserved.
// These mappings are display-only.
// ------------------------------------------------------------

const INVESTOR_CLASS_LABELS = {
  individual_personal:
    "Individual / Personal",

  business_corporate:
    "Business / Corporate",

  institutional:
    "Professional / Institutional",

  professional_institutional:
    "Professional / Institutional",
};


const INVESTOR_SUBTYPE_LABELS = {
  personal_investor:
    "Personal Investor",

  corporate_investor:
    "Corporate Investor",

  venture_capital:
    "Venture Capital",

  fund:
    "Investment Fund",
};






// ------------------------------------------------------------
// Investor Matching type catalog
// ------------------------------------------------------------
//
// This is descriptive Matching context.
//
// It does NOT determine:
//   - authentication;
//   - account ownership;
//   - active role;
//   - execution path.
//
// The broad owned Investor profile remains authoritative for
// access/routing. This value can later be persisted as historical
// application context for adaptive evidence.
// ------------------------------------------------------------

const INVESTOR_MATCHING_TYPES = {
  individual_personal: [
    {
      value: "personal_investor",
      label: "Personal Investor",
      description:
        "Investing personal capital according to individual interests and preferences.",
    },
    {
      value: "angel_investor",
      label: "Angel Investor",
      description:
        "Providing personal capital to founders, ventures, or early-stage businesses.",
    },
  ],

  professional_institutional: [
    {
      value: "corporate_investor",
      label: "Corporate Investor",
      description:
        "A company investing strategically or financially in businesses or ventures.",
    },
    {
      value: "venture_capital",
      label: "Venture Capital",
      description:
        "Professional investment focused on high-growth companies and emerging ventures.",
    },
    {
      value: "private_equity",
      label: "Private Equity",
      description:
        "Professional capital investing in established or growth-stage companies.",
    },
    {
      value: "investment_fund",
      label: "Investment Fund",
      description:
        "Pooled capital deployed according to a defined investment mandate.",
    },
    {
      value: "bank_financial_institution",
      label: "Bank / Financial Institution",
      description:
        "A regulated financial institution providing investment or structured capital.",
    },
    {
      value: "family_office",
      label: "Family Office",
      description:
        "Private investment activity conducted for a family or family investment office.",
    },
    {
      value: "investment_syndicate",
      label: "Investment Syndicate",
      description:
        "A coordinated group of investors participating in shared investment activity.",
    },
    {
      value: "crowdfunding_crowdsourcing",
      label: "Crowdfunding / Crowdsourcing",
      description:
        "Capital formation through a distributed network, platform, or investor community.",
    },
    {
      value: "development_finance_institution",
      label: "Development Finance Institution",
      description:
        "Institutional capital deployed with commercial and development objectives.",
    },
    {
      value: "government_sovereign_investor",
      label: "Government / Sovereign Investor",
      description:
        "Public or sovereign investment capital deployed through an institutional mandate.",
    },
    {
      value: "accelerator_incubator",
      label: "Accelerator / Incubator",
      description:
        "Investment or capital support associated with venture development programs.",
    },
    {
      value: "other_institutional_investor",
      label: "Other Institutional Investor",
      description:
        "Another professional or institutional investment structure.",
    },
  ],
};


const STEPS = {
  business: [
    {
      key: "business_profile",
      title: "Business matching profile",
      subtitle:
        "Select the Business attributes used to construct Sector, Geography and Stage Fit.",
    },
    {
      key: "business_request",
      title: "Funding request",
      subtitle:
        "Describe this matching request and select its target market context.",
    },
    {
      key: "business_capital",
      title: "Capital requirement",
      subtitle:
        "Enter the amount and currency used downstream for Ticket Fit.",
    },
    {
      key: "business_financing",
      title: "Financing preferences",
      subtitle:
        "Select the financing instruments and investor classes this request will consider.",
    },
    {
      key: "business_review",
      title: "Review",
      subtitle:
        "Confirm the source information that will be sent to the backend matching pipeline.",
    },
  ],
  investor: [
    {
      key: "investor_focus",
      title: "Investment criteria",
      subtitle:
        "Define the sectors, markets, industries, and stages you want to explore.",
    },
    {
      key: "investor_ticket",
      title: "Investment ticket",
      subtitle:
        "Enter the ticket range and currency used downstream for Ticket Fit.",
    },
    {
      key: "investor_financing",
      title: "Financing & mandate",
      subtitle:
        "Select supported financing instruments and add current mandate context.",
    },
    {
      key: "investor_review",
      title: "Review",
      subtitle:
        "Confirm the Investor source information that will feed the matching pipeline.",
    },
  ],
  founder: [
    {
      key: "founder_venture",
      title: "Venture profile",
      subtitle:
        "Select the venture sector, industry, intended markets and stage.",
    },
    {
      key: "founder_capital",
      title: "Capital requirement",
      subtitle: "Enter requested capital, currency and intended use.",
    },
    {
      key: "founder_financing",
      title: "Financing preferences",
      subtitle:
        "Select acceptable financing instruments and describe the current objective.",
    },
    {
      key: "founder_review",
      title: "Review",
      subtitle: "Confirm the Founder / Entrepreneur source information.",
    },
  ],
};

const EMPTY_REFS = {
  sectors: [],
  industries: [],
  countries: [],
  african_countries: [],
  regions: [],
  stages: [],
  currencies: [],
  funding_instruments: [],
  funding_objectives: [],
};


const INITIAL_BUSINESS = {
  sectorIds: [],
  industryIds: [],
  operatingCountryIds: [],
  stageId: "",
  fundingPurpose: "",
  projectObjective: "",
  targetCountryIds: [],
  amountMode: "specific",
  capitalRequested: "",
  capitalMin: "",
  capitalMax: "",
  currencyId: "",
  useOfFunds: "",
  instrumentIds: [],
  objectiveIds: [],
};


const INITIAL_INVESTOR = {
  declaredInvestorType: "",
  preferenceName: "",
  targetSectorIds: [],
  targetIndustryIds: [],
  targetCountryIds: [],
  targetStageIds: [],
  ticketMin: "",
  ticketMax: "",
  currencyId: "",
  instrumentIds: [],
  supportedObjectiveIds: [],
  mandate: "",
  objectives: "",
  restrictions: "",
  verifiedOnly: false,
};

const INITIAL_FOUNDER = {
  ventureConcept: "",
  sectorId: "",
  industryId: "",
  targetCountryIds: [],
  stageId: "",
  capitalRequested: "",
  currencyId: "",
  useOfCapital: "",
  instrumentIds: [],
  projectObjective: "",
};

async function request(path, options = {}) {
  const {
    method = "GET",
    body,
    credentials = "include",
    cache,
  } = options;

  const fetchOptions = {
    method,
    credentials,
    cache,
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      "X-CSRF-TOKEN": document.querySelector('meta[name="csrf-token"]')?.content || "",
    },
  };

  if (body !== undefined) {
    fetchOptions.body = JSON.stringify(body);
  }

  const response = await fetch(
    path,
    fetchOptions
  );

  const text = await response.text();
  let responseBody = null;

  if (text) {
    try {
      responseBody = JSON.parse(text);
    } catch {
      responseBody = { detail: text };
    }
  }

  if (!response.ok) {
    let detail =
      responseBody?.detail ||
      responseBody?.message ||
      `Request failed (${response.status})`;

    if (Array.isArray(detail)) {
      detail = detail
        .map((item) => item?.msg || String(item))
        .join("; ");
    }

    throw new Error(detail);
  }

  return responseBody;
}

function Field({ label, help, full = false, children }) {
  return (
    <div className={`matching-field${full ? " matching-field--full" : ""}`}>
      <label>{label}</label>

      {children}

      {help ? (
        <div className="matching-help">
          {help}
        </div>
      ) : null}
    </div>
  );
}


function SearchMultiSelect({
  label,
  source,
  help,
  items,
  selected,
  onChange,
  labelFn,
  metaFn,
  placeholder,
  full = true,
  single = false,
  onOpen,
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const [refreshError, setRefreshError] = useState("");
  const pickerRef = useRef(null);

  const handleToggle = async (event) => {
    const nextOpen = event.currentTarget.open;
    setOpen(nextOpen);
    if (!nextOpen || !onOpen || refreshing) return;

    setRefreshing(true);
    setRefreshError("");
    try {
      await onOpen();
    } catch {
      setRefreshError("Could not refresh options. Close and reopen to try again.");
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    if (!open) return;

    const closeOutside = (event) => {
      if (!pickerRef.current?.contains(event.target)) {
        setOpen(false);
      }
    };

    document.addEventListener("pointerdown", closeOutside, true);
    document.addEventListener("focusin", closeOutside);
    return () => {
      document.removeEventListener("pointerdown", closeOutside, true);
      document.removeEventListener("focusin", closeOutside);
    };
  }, [open]);

  const selectedSet = useMemo(
    () => new Set((selected || []).map(String)),
    [selected]
  );

  const selectedLabels = useMemo(
    () =>
      items
        .filter((item) => selectedSet.has(String(item.id)))
        .map(labelFn),
    [items, selectedSet, labelFn]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter((item) => {
      const haystack = `${labelFn(item)} ${metaFn?.(item) || ""}`.toLowerCase();
      return haystack.includes(q);
    });
  }, [items, query, labelFn, metaFn]);

  const toggle = (id) => {
    const key = String(id);
    if (single) {
      onChange([key]);
      pickerRef.current?.querySelector("summary")?.focus();
      setOpen(false);
      setQuery("");
      return;
    }
    const next = new Set(selectedSet);
    if (next.has(key)) next.delete(key);
    else next.add(key);
    onChange([...next]);
  };

  const summary = selectedLabels.length
    ? `${selectedLabels.slice(0, 3).join(", ")}${
        selectedLabels.length > 3 ? ` +${selectedLabels.length - 3}` : ""
      }`
    : placeholder;

  return (
    <Field label={label} source={source} help={help} full={full}>
      <details
        ref={pickerRef}
        className="matching-picker"
        open={open}
        onToggle={handleToggle}
      >
        <summary>
          <span className="matching-picker-summary">{summary}</span>
          <span className="matching-picker-count">{selectedSet.size}</span>
        </summary>

        <div className="matching-picker-menu">
          <input
            className="matching-picker-search"
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search…"
          />

          <div className="matching-picker-options">
            {refreshing || refreshError ? (
              <div className="matching-picker-empty" role="status">
                {refreshing ? "Loading options…" : refreshError}
              </div>
            ) : filtered.length ? (
              filtered.map((item) => (
                <label className="matching-picker-option" key={item.id}>
                  <input
                    type={single ? "radio" : "checkbox"}
                    checked={selectedSet.has(String(item.id))}
                    onClick={single ? () => toggle(item.id) : undefined}
                    onChange={single ? () => {} : () => toggle(item.id)}
                  />
                  <span>
                    <strong>{labelFn(item)}</strong>
                    {metaFn?.(item) ? <small>{metaFn(item)}</small> : null}
                  </span>
                </label>
              ))
            ) : (
              <div className="matching-picker-empty">No options available.</div>
            )}
          </div>
        </div>
      </details>
    </Field>
  );
}

function Choice({
  title,
  copy,
  checked,
  onChange,
}) {
  return (
    <label className={`matching-choice${checked ? " selected" : ""}`}>
      <input type="checkbox" checked={checked} onChange={onChange} />
      <div className="matching-choice-title">{title}</div>
      <div className="matching-choice-copy">{copy}</div>
    </label>
  );
}

function ReviewCard({
  label,
  value,
  onEdit,
}) {
  return (
    <div className="matching-review-card">
      <div className="matching-review-head">
        <div className="matching-review-key">
          {label}
        </div>

        {onEdit ? (
          <button
            type="button"
            className="matching-review-edit"
            onClick={onEdit}
          >
            Edit
          </button>
        ) : null}
      </div>

      <div className="matching-review-value">
        {value || "—"}
      </div>
    </div>
  );
}

function money(value) {
  const number = Number(value);
  return Number.isFinite(number) && number > 0
    ? new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(number)
    : "—";
}

function numberOrNull(value) {
  const text = String(value ?? "").trim();

  if (!text) {
    return null;
  }

  const number = Number(text);

  return Number.isFinite(number)
    ? number
    : null;
}


function textOrNull(value) {
  const text = String(value ?? "").trim();

  return text || null;
}


function buildBusinessPersistencePayload(
  business,
  businessProfileId
) {
  const specific =
    business.amountMode === "specific";

  return {
    business_profile_id: businessProfileId ? Number(businessProfileId) : null,

    amount_mode: business.amountMode,

    capital_requested: specific
      ? numberOrNull(
          business.capitalRequested
        )
      : null,

    capital_min: !specific
      ? numberOrNull(
          business.capitalMin
        )
      : null,

    capital_max: !specific
      ? numberOrNull(
          business.capitalMax
        )
      : null,

    currency_id: business.currencyId
      ? Number(business.currencyId)
      : null,

    funding_purpose: textOrNull(
      business.fundingPurpose
    ),

    use_of_funds: textOrNull(
      business.useOfFunds
    ),

    project_objective: textOrNull(
      business.projectObjective
    ),

    target_market: null,

    target_country_ids:
      business.targetCountryIds.map(Number),

    funding_instrument_ids:
      business.instrumentIds.map(Number),

    funding_objective_ids:
      business.objectiveIds.map(Number),
  };
}

function buildInvestorPersistencePayload(
  investor,
  goal,
  investorProfileId
) {
  return {
    investor_profile_id: investorProfileId ? Number(investorProfileId) : null,

    declared_investor_type: textOrNull(
      investor.declaredInvestorType
    ),

    matching_action: goal,

    ticket_min: numberOrNull(
      investor.ticketMin
    ),

    ticket_max: numberOrNull(
      investor.ticketMax
    ),

    ticket_currency_id: investor.currencyId
      ? Number(investor.currencyId)
      : null,

    investment_objective: textOrNull(
      investor.objectives
    ),

    investment_mandate: textOrNull(
      investor.mandate
    ),

    investment_restrictions: textOrNull(
      investor.restrictions
    ),

    verified_companies_only: Boolean(
      investor.verifiedOnly
    ),

    sector_ids:
      investor.targetSectorIds.map(Number),

    target_country_ids:
      investor.targetCountryIds.map(Number),

    target_industry_ids:
      investor.targetIndustryIds.map(Number),

    target_stage_ids:
      investor.targetStageIds.map(Number),

    funding_instrument_ids:
      investor.instrumentIds.map(Number),

    
    supported_objective_ids:
      investor.supportedObjectiveIds.map(Number),
  };
}




function buildFounderPersistencePayload(
  founder,
  goal,
  founderProfileId
) {
  return {
    founder_profile_id: founderProfileId ? Number(founderProfileId) : null,

    matching_action: goal,

    amount_mode: "specific",

    capital_requested: numberOrNull(
      founder.capitalRequested
    ),

    capital_min: null,
    capital_max: null,

    currency_id: founder.currencyId
      ? Number(founder.currencyId)
      : null,

    venture_stage_id: founder.stageId
      ? Number(founder.stageId)
      : null,

    // Current UI does not collect a separate venture name.
    venture_name: null,

    venture_summary: textOrNull(
      founder.ventureConcept
    ),

    // Current Founder UI has no separate structured
    // funding-purpose field.
    funding_purpose: null,

    use_of_funds: textOrNull(
      founder.useOfCapital
    ),

    project_objective: textOrNull(
      founder.projectObjective
    ),

    // Markets are already supplied structurally below.
    target_market: null,

    sector_ids: founder.sectorId
      ? [Number(founder.sectorId)]
      : [],

    industry_ids: founder.industryId
      ? [Number(founder.industryId)]
      : [],

    target_country_ids:
      founder.targetCountryIds.map(Number),

    funding_instrument_ids:
      founder.instrumentIds.map(Number),

    // The current Founder form does not collect a
    // Founder-specific objective taxonomy selection.
    funding_objective_ids: [],
  };
}


function formatMatchScore(value) {
  const number = Number(value);

  if (!Number.isFinite(number)) {
    return "—";
  }

  return number.toFixed(1);
}


function matchDisplayName(match) {
  if (match?.business_name) {
    return match.business_name;
  }

  if (match?.candidate?.name) {
    return match.candidate.name;
  }

  if (match?.business_profile_id != null) {
    return `Business profile #${match.business_profile_id}`;
  }

  if (match?.investor_profile_id != null) {
    return `Investor profile #${match.investor_profile_id}`;
  }

  if (
    match?.candidate_profile?.profile_id != null
  ) {
    const kind =
      match.candidate_profile.kind;

    const label =
      kind === "founder"
        ? "Founder / Entrepreneur"
        : kind === "investor"
        ? "Investor"
        : kind === "business"
        ? "Business"
        : "Candidate";

    return (
      `${label} profile #` +
      match.candidate_profile.profile_id
    );
  }

  if (match?.candidate?.entity_id) {
    return match.candidate.entity_id;
  }

  return "Matching candidate";
}


function PopulationMatchCard({ match }) {
  const reasons = Array.isArray(match?.reasons)
    ? match.reasons
    : [];

  return (
    <div
      style={{
        padding: "18px",
        marginTop: "14px",
        border: "1px solid #d9dee7",
        borderRadius: "14px",
        background: "#ffffff",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          gap: "20px",
          alignItems: "flex-start",
        }}
      >
        <div>
          <div
            style={{
              fontSize: "0.82rem",
              fontWeight: 800,
              letterSpacing: "0.04em",
              textTransform: "uppercase",
              color: "#667085",
            }}
          >
            Rank #{match?.rank ?? "—"}
          </div>

          <div
            style={{
              marginTop: "4px",
              fontSize: "1.05rem",
              fontWeight: 800,
            }}
          >
            {matchDisplayName(match)}
          </div>

          <div
            style={{
              marginTop: "5px",
              color: "#667085",
            }}
          >
            Candidate application #{match?.candidate_id ?? "—"}
          </div>
        </div>

        <div
          style={{
            textAlign: "right",
            minWidth: "110px",
          }}
        >
          <div
            style={{
              fontSize: "1.8rem",
              fontWeight: 900,
              lineHeight: 1,
            }}
          >
            {formatMatchScore(match?.score)}
          </div>

          <div
            style={{
              marginTop: "6px",
              fontWeight: 700,
            }}
          >
            {match?.band?.label || "Match"}
          </div>
        </div>
      </div>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: "8px 18px",
          marginTop: "14px",
          paddingTop: "14px",
          borderTop: "1px solid #e6e9ef",
          color: "#667085",
          fontSize: "0.92rem",
        }}
      >
        <span>
          Confidence:{" "}
          {match?.confidence == null
            ? "Not available"
            : match.confidence}
        </span>

        <span>
          Treatment qualified:{" "}
          {match?.qualified ? "Yes" : "No"}
        </span>
      </div>

      {reasons.length ? (
        <ul
          style={{
            margin: "12px 0 0",
            paddingLeft: "20px",
          }}
        >
          {reasons.map((reason, index) => (
            <li
              key={`${match?.candidate_id ?? "candidate"}-${index}`}
            >
              {reason}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}


function PopulationMatchSection({
  title,
  copy,
  matches,
}) {
  const items = Array.isArray(matches)
    ? matches
    : [];

  return (
    <section style={{ marginTop: "26px" }}>
      <h3 style={{ marginBottom: "6px" }}>
        {title}
      </h3>

      {copy ? (
        <p
          style={{
            marginTop: 0,
            color: "#667085",
          }}
        >
          {copy}
        </p>
      ) : null}

      {items.length ? (
        items.map((match) => (
          <PopulationMatchCard
            key={`${title}-${match.rank}-${match.candidate_id}`}
            match={match}
          />
        ))
      ) : (
        <div
          style={{
            marginTop: "12px",
            padding: "16px",
            border: "1px solid #e6e9ef",
            borderRadius: "12px",
            color: "#667085",
          }}
        >
          No matches are currently available in this section.
        </div>
      )}
    </section>
  );
}

export default function MatchingPage() {

  const [refs, setRefs] = useState(EMPTY_REFS);

  const [counts, setCounts] = useState({});

  const [access, setAccess] = useState(null);

  const [profileOptions, setProfileOptions] =
    useState(null);

  const [selectedProfileIds, setSelectedProfileIds] =
    useState({
      business: "",
      investor: "",
      founder: "",
    });

  const [type, setType] = useState("business");
  const [businessDraftPending, setBusinessDraftPending] = useState(false);


  // ------------------------------------------------------------
  // Matching goal
  // ------------------------------------------------------------
  //
  // Do NOT preselect a Matching action.
  //
  // The backend determines which actions are allowed for the
  // selected profile. The user then explicitly chooses one.
  // ------------------------------------------------------------

  const [goal, setGoal] = useState("");


  // ------------------------------------------------------------
  // Presentation stage
  // ------------------------------------------------------------
  //
  // This controls which UI surface is visible.
  // It does not select or override any backend engine path.
  // ------------------------------------------------------------

  const [uiStage, setUiStage] =
    useState(UI_STAGE.EXPLORE);


  // ------------------------------------------------------------
  // Path-specific application step
  // ------------------------------------------------------------

  const [step, setStep] = useState(0);


  const [business, setBusiness] =
    useState(INITIAL_BUSINESS);

  const [investor, setInvestor] =
    useState(INITIAL_INVESTOR);

  const [founder, setFounder] =
    useState(INITIAL_FOUNDER);


  const [loading, setLoading] = useState(true);

  const [loadError, setLoadError] =
    useState("");

  const [message, setMessage] =
    useState("");

  const [applicationId, setApplicationId] =
    useState(null);

  const [completed, setCompleted] =
    useState(false);


  // ------------------------------------------------------------
  // Available authoritative profiles
  // ------------------------------------------------------------

  const businessProfiles =
    profileOptions?.available_profiles?.business || [];

  const investorProfiles =
    profileOptions?.available_profiles?.investor || [];

  const founderProfiles =
    profileOptions?.available_profiles?.founder || [];


  // ------------------------------------------------------------
  // Current acting profile
  // ------------------------------------------------------------

  const selectedProfileId =
    selectedProfileIds[type] || "";


  const activeInvestorProfile =
    investorProfiles.find(
      (profile) =>
        String(profile.profile_id) ===
        String(selectedProfileIds.investor)
    ) || null;


  const activeBusinessProfile =
    businessProfiles.find(
      (profile) =>
        String(profile.profile_id) ===
        String(selectedProfileIds.business)
    ) || null;


  const activeFounderProfile =
    founderProfiles.find(
      (profile) =>
        String(profile.profile_id) ===
        String(selectedProfileIds.founder)
    ) || null;
  

  // ------------------------------------------------------------
  // Population Matching result state
  // ------------------------------------------------------------
  //
  // Investor submissions now use the population-ranking endpoint.
  //
  // The backend is authoritative for:
  //
  //   - candidate discovery;
  //   - Path A execution;
  //   - Match Scores;
  //   - ranking;
  //   - Top Matches;
  //   - Suggested Matches;
  //   - S14 treatment qualification.
  //
  // The UI only renders the returned population result.
  // ------------------------------------------------------------

  const [populationMatches, setPopulationMatches] =
    useState(null);

  const [matchesLoading, setMatchesLoading] =
    useState(false);

  const [matchError, setMatchError] =
    useState("");

  const businessDraftBaselineRef =
    useRef(null);

  const businessDraftSaveTimerRef =
    useRef(null);

  const businessDraftSaveChainRef =
    useRef(Promise.resolve());

  const businessAutosaveEnabledRef =
    useRef(true);

  const applyBusinessDraft = (
    draftData
  ) => {
    businessDraftBaselineRef.current =
      null;

    if (
      draftData?.status !== "found" ||
      !draftData?.business_input
    ) {
      setBusiness(INITIAL_BUSINESS);
      setApplicationId(null);
      return;
    }

    const saved =
      draftData.business_input;

    const restoredApplicationId =
      draftData?.application_id ??
      draftData?.application?.application_id ??
      saved?.application_id ??
      null;

    setApplicationId(
      restoredApplicationId
    );

    setBusiness((current) => ({
      ...current,

      amountMode:
        saved.amount_mode || "specific",

      capitalRequested:
        saved.capital_requested != null
          ? String(saved.capital_requested)
          : "",

      capitalMin:
        saved.capital_min != null
          ? String(saved.capital_min)
          : "",

      capitalMax:
        saved.capital_max != null
          ? String(saved.capital_max)
          : "",

      currencyId:
        saved.currency_id != null
          ? String(saved.currency_id)
          : "",

      fundingPurpose:
        saved.funding_purpose || "",

      useOfFunds:
        saved.use_of_funds || "",

      projectObjective:
        saved.project_objective || "",

      targetCountryIds: (
        saved.target_country_ids || []
      ).map(String),

      instrumentIds: (
        saved.funding_instrument_ids || []
      ).map(String),

      objectiveIds: (
        saved.funding_objective_ids || []
      ).map(String),
    }));
  };


  const buildAccessPath = (
    profileType,
    profileId
  ) => {
    const encoded =
      encodeURIComponent(profileId);

    if (profileType === "business") {
      return (
        "/api/matching/access"
        + `?business_profile_id=${encoded}`
      );
    }

    if (profileType === "investor") {
      return (
        "/api/matching/access"
        + `?investor_profile_id=${encoded}`
      );
    }

    if (profileType === "founder") {
      return (
        "/api/matching/access"
        + `?founder_profile_id=${encoded}`
      );
    }

    return null;
  };


  const resolveSelectedProfile = async (
    profileType,
    profileId
  ) => {
    if (!profileId) {
      setAccess(null);
      setGoal("");
      return;
    }

    const accessPath =
      buildAccessPath(
        profileType,
        profileId
      );

    if (!accessPath) {
      setAccess(null);
      setGoal("");
      return;
    }

    const accessData =
      await request(accessPath);

    setAccess(accessData);

    // ------------------------------------------------------------
    // Access resolution is authoritative for allowed actions only.
    //
    // Presentation state (Explore / Setup / Application) and the
    // user's selected human-facing intent are controlled by the
    // caller. Resolving a profile must not silently redirect the UI.
    // ------------------------------------------------------------

    if (profileType === "business") {
      const draftData = await request(
        (
          "/api/matching/applications/"
          + "business/draft"
          + "?business_profile_id="
          + encodeURIComponent(profileId)
        )
      );

      applyBusinessDraft(
        draftData
      );

    } else {
      setApplicationId(null);
    }

    return accessData;
  };


  useEffect(() => {
    let cancelled = false;

    async function bootstrap() {
      try {
        setLoading(true);
        setLoadError("");

        const [
          profileData,
          referenceData,
        ] = await Promise.all([
          request(
            "/api/matching/profile-options"
          ).catch(() => null),
          request(
            "/api/matching/reference-data"
          ),
        ]);

        if (cancelled) {
          return;
        }

        setProfileOptions(
          profileData
        );

        const nextRefs = {
          sectors:
            referenceData.sectors || [],

          industries:
            referenceData.industries || [],

          countries:
            referenceData.countries || [],

          african_countries:
            referenceData
              .african_countries || [],

          regions:
            referenceData.regions || [],

          stages:
            referenceData.stages || [],

          currencies:
            referenceData.currencies || [],

          funding_instruments:
            referenceData
              .funding_instruments || [],

          funding_objectives:
            referenceData
              .funding_objectives || [],
        };

        setRefs(
          nextRefs
        );

        setCounts(
          referenceData.counts || {}
        );

        const profiles =
          profileData?.available_profiles || {};

        const availableTypes = [
          "business",
          "investor",
          "founder",
        ].filter(
          (profileType) =>
            Array.isArray(
              profiles[profileType]
            ) &&
            profiles[profileType].length > 0
        );

        if (!availableTypes.length) {
          return;
        }

        const primary =
          profileData
            ?.primary_account_class;

        const initialType =
          availableTypes.includes(primary)
            ? primary
            : availableTypes[0];

        const initialProfiles =
          profiles[initialType] || [];

        const initialProfileId =
          initialProfiles.length === 1
            ? String(
                initialProfiles[0]
                  .profile_id
              )
            : "";

        setType(
          initialType
        );

        setSelectedProfileIds(
          (current) => ({
            ...current,
            [initialType]:
              initialProfileId,
          })
        );

        if (initialProfileId) {
          await resolveSelectedProfile(
            initialType,
            initialProfileId
          ).catch(() => setAccess(null));

        } else {
          setAccess(null);
          setGoal("");
        }

      } catch (error) {
        if (!cancelled) {
          setLoadError(
            error.message ||
              "Unable to initialize Matching application."
          );
        }

      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    bootstrap();

    return () => {
      cancelled = true;
    };
  }, []);


  const steps = STEPS[type] || [];
  const currentStep = steps[step];
  const editStep = (stepKey) => {
    const nextStep = steps.findIndex(
      (item) => item.key === stepKey
    );

    if (nextStep >= 0) {
      setMessage("");
      setStep(nextStep);
    }
  };
  const progress = steps.length ? ((step + 1) / steps.length) * 100 : 0;

  const allowedActionSet = new Set(
    access?.allowed_actions || []
  );

  // Explore actions are public presentation choices. Backend access
  // resolution remains authoritative when a user continues with a
  // profile-specific Matching application.
  const goalOptions =
    type === "investor" ? [...GOALS.business, ...GOALS.investor] : GOALS[type];

  // ------------------------------------------------------------
  // Matching gateway directions
  // ------------------------------------------------------------
  //
  // This is intentionally narrower than GOALS.
  //
  // GOALS continues to support the wider application vocabulary
  // used elsewhere, including Explore.
  //
  // The gateway exposes only live evaluator/search directions:
  //
  // Business -> Investor population        C-I / C-IP
  // Investor -> Business                   A / B
  // Investor -> Founder                    E
  // Founder -> Investor                    F
  //
  // D1 / D2 remain deferred.
  // seek_investment is not a gateway search direction.
  // ------------------------------------------------------------

  const gatewayGoalValues =
    type === "business"
      ? new Set([
          "find_investor",
        ])
      : type === "investor"
      ? new Set([
          "find_business",
          "find_founder",
        ])
      : type === "founder"
      ? new Set([
          "find_investor",
        ])
      : new Set();


  const gatewayGoalOptions =
    goalOptions
      .filter(
        (item) =>
          gatewayGoalValues.has(
            item.value
          ) &&
          !GOAL_META[item.value]?.deferred
      )
      .map(
        (item) =>
          type === "business" &&
          item.value === "find_investor"
            ? {
                ...item,
                label:
                  "Find investors for my business",
              }
            : item
      );


  const goalLabel =
    goalOptions.find(
      (item) =>
        item.value === goal
    )?.label || goal;


  // ------------------------------------------------------------
  // Gateway presentation state
  // ------------------------------------------------------------

  const availableProfileTypes = [
    {
      value: "business",
      label: "Business",
      profiles: businessProfiles,
    },
    {
      value: "investor",
      label: "Investor",
      profiles: investorProfiles,
    },
    {
      value: "founder",
      label: "Founder / Entrepreneur",
      profiles: founderProfiles,
    },
  ].filter(
    (item) =>
      Array.isArray(item.profiles) &&
      item.profiles.length > 0
  );


  const currentProfiles =
    type === "business"
      ? businessProfiles
      : type === "investor"
      ? investorProfiles
      : founderProfiles;


  // ------------------------------------------------------------
  // Investor hierarchy for Application Setup
  // ------------------------------------------------------------

  const investorGroupForClass = (
    investorClass
  ) =>
    investorClass === "individual_personal"
      ? "individual_personal"
      : "professional_institutional";


  const investorGroupOptions =
    Array.from(
      new Set(
        investorProfiles.map(
          (profile) =>
            investorGroupForClass(
              profile.investor_class
            )
        )
      )
    );


  const selectedInvestorGroup =
    activeInvestorProfile
      ? investorGroupForClass(
          activeInvestorProfile
            .investor_class
        )
      : "";


  const investorProfilesForGroup =
    selectedInvestorGroup
      ? investorProfiles.filter(
          (profile) =>
            investorGroupForClass(
              profile.investor_class
            ) ===
            selectedInvestorGroup
        )
      : [];


  const investorTypeOptions =
    INVESTOR_MATCHING_TYPES[
      selectedInvestorGroup
    ] || [];


  const selectedInvestorType =
    investor.declaredInvestorType ||
    (
      investorTypeOptions.some(
        (item) =>
          item.value ===
          activeInvestorProfile
            ?.investor_subtype
      )
        ? activeInvestorProfile
            .investor_subtype
        : investorTypeOptions[0]
            ?.value || ""
    );


  const selectedInvestorTypeMeta =
    investorTypeOptions.find(
      (item) =>
        item.value ===
        selectedInvestorType
    ) || null;


  const activeProfileTitle =
    selectedProfileId
      ? type === "business"
        ? `Business profile #${selectedProfileId}`
        : type === "investor"
        ? `Investor profile #${selectedProfileId}`
        : `Founder / Entrepreneur profile #${selectedProfileId}`
      : "No profile selected";


  const selectedGoalMeta =
    goal ? GOAL_META[goal] || null : null;


  const canEnterApplication =
    Boolean(
      selectedProfileId &&
      access &&
      goal &&
      allowedActionSet.has(goal) &&
      gatewayGoalOptions.some(
        (item) =>
          item.value === goal
      ) &&
      !selectedGoalMeta?.deferred
    );


  const handleExploreSelect = (nextGoal) => {
    if (nextGoal === "seek_investment" || nextGoal === "find_investor") {
      setBusinessDraftPending(false);
      try {
        const draft = JSON.parse(sessionStorage.getItem("matching-business-pending"));
        if (type !== "founder" && draft?.goal === nextGoal && draft.business) {
          setBusiness(draft.business);
        }
      } catch {
        // The form still works when browser storage is unavailable.
      }
      if (type === "investor") {
        setType("business");
        setAccess(null);
      }
      setGoal(nextGoal);
      setMessage("");
      setStep(0);
      setUiStage(UI_STAGE.APPLICATION);
      return;
    }

    const cardMeta =
      EXPLORE_CARD_META[nextGoal] || null;

    if (cardMeta?.deferred) {
      setMessage(
        "Investment Opportunity matching is not available in the current live routing pass."
      );
      return;
    }

    if (!selectedProfileId || !access) {
      setMessage(
        "Select an active profile before starting."
      );
      return;
    }

    if (!allowedActionSet.has(nextGoal)) {
      setMessage(
        "This action is not available for the selected profile."
      );
      return;
    }

    setGoal(nextGoal);
    setMessage("");
    setStep(0);
    setUiStage(UI_STAGE.SETUP);
  };


  const handleGatewayContinue = () => {
    if (!selectedProfileId) {
      setMessage(
        "Select an active Matching profile before continuing."
      );
      return;
    }

    if (!goal) {
      setMessage(
        "Choose what you want to do with this Matching application."
      );
      return;
    }

    if (selectedGoalMeta?.deferred) {
      setMessage(
        "Investment Opportunity matching is not available in the current live routing pass."
      );
      return;
    }

    if (!allowedActionSet.has(goal)) {
      setMessage(
        "This action is not available for the selected profile."
      );
      return;
    }

    setMessage("");
    setStep(0);
    setUiStage(UI_STAGE.APPLICATION);
  };

  const filteredBusinessIndustries = useMemo(() => {
    const selected = new Set(business.sectorIds.map(String));
    if (!selected.size) return [];
    return refs.industries.filter((industry) =>
      selected.has(String(industry.sector_id))
    );
  }, [business.sectorIds, refs.industries]);

  const filteredInvestorIndustries = useMemo(() => {
    const selected = new Set(investor.targetSectorIds.map(String));
    if (!selected.size) return [];
    return refs.industries.filter((industry) =>
      selected.has(String(industry.sector_id))
    );
  }, [investor.targetSectorIds, refs.industries]);

  const filteredFounderIndustries = useMemo(() => {
    if (!founder.sectorId) return [];
    return refs.industries.filter(
      (industry) => String(industry.sector_id) === String(founder.sectorId)
    );
  }, [founder.sectorId, refs.industries]);

  useEffect(() => {
    setBusiness((current) => ({
      ...current,
      industryIds: current.industryIds.filter((id) =>
        filteredBusinessIndustries.some(
          (industry) => String(industry.id) === String(id)
        )
      ),
    }));
  }, [filteredBusinessIndustries]);

  useEffect(() => {
    setInvestor((current) => ({
      ...current,
      targetIndustryIds: current.targetIndustryIds.filter((id) =>
        filteredInvestorIndustries.some(
          (industry) => String(industry.id) === String(id)
        )
      ),
    }));
  }, [filteredInvestorIndustries]);

  useEffect(() => {
    setFounder((current) => {
      if (
        current.industryId &&
        !filteredFounderIndustries.some(
          (industry) => String(industry.id) === String(current.industryId)
        )
      ) {
        return { ...current, industryId: "" };
      }
      return current;
    });
  }, [filteredFounderIndustries]);


  useEffect(() => {
    // Autosave only the live Business seek-investment path.
    if (
      loading ||
      completed ||
      type !== "business" ||
      goal !== "seek_investment" ||
      !businessAutosaveEnabledRef.current
    ) {
      return;
    }

    const payload =
      buildBusinessPersistencePayload(
        business,
        selectedProfileIds.business
      );

    const signature =
      JSON.stringify(payload);

    // ------------------------------------------------------------
    // Establish the loaded state as the baseline.
    //
    // This prevents:
    //   - clean page load from creating a blank draft;
    //   - restored draft from immediately saving itself again;
    //   - default currency initialization from creating a draft.
    // ------------------------------------------------------------

    if (
      businessDraftBaselineRef.current === null
    ) {
      businessDraftBaselineRef.current =
        signature;

      return;
    }

    // Nothing application-owned changed.
    if (
      signature ===
      businessDraftBaselineRef.current
    ) {
      return;
    }

    // ------------------------------------------------------------
    // Debounce user edits
    // ------------------------------------------------------------

    if (
      businessDraftSaveTimerRef.current
    ) {
      clearTimeout(
        businessDraftSaveTimerRef.current
      );
    }

    businessDraftSaveTimerRef.current =
      setTimeout(() => {
        const savePayload = payload;
        const saveSignature = signature;

        // Serialize saves so an older network request cannot
        // finish after a newer one and overwrite newer state.
        businessDraftSaveChainRef.current =
          businessDraftSaveChainRef.current
            .catch(() => undefined)
            .then(async () => {
              if (
                !businessAutosaveEnabledRef.current
              ) {
                return;
              }

              await request(
                "/api/matching/applications/business/draft",
                {
                  method: "POST",
                  body: savePayload,
                }
              );

              businessDraftBaselineRef.current =
                saveSignature;
            })
            .catch((error) => {
              console.error(
                "Unable to autosave Business draft:",
                error
              );
            });
      }, 700);

    return () => {
      if (
        businessDraftSaveTimerRef.current
      ) {
        clearTimeout(
          businessDraftSaveTimerRef.current
        );
      }
    };
  }, [
    loading,
    completed,
    type,
    goal,
    selectedProfileIds.business,

    business.amountMode,
    business.capitalRequested,
    business.capitalMin,
    business.capitalMax,
    business.currencyId,

    business.fundingPurpose,
    business.useOfFunds,
    business.projectObjective,

    business.targetCountryIds,
    business.instrumentIds,
    business.objectiveIds,
  ]);

  const referenceStatus = useMemo(() => {
    const bits = [];
    if (counts.sectors != null) bits.push(`${counts.sectors} sectors`);
    if (counts.industries != null) bits.push(`${counts.industries} industries`);
    if (counts.countries != null) bits.push(`${counts.countries} countries`);
    if (counts.stages != null) bits.push(`${counts.stages} stages`);
    if (counts.funding_instruments != null) {
      bits.push(`${counts.funding_instruments} instruments`);
    }
    return bits.length
      ? `Connected · ${bits.join(" · ")}`
      : "Connected to Raymoch reference data";
  }, [counts]);

  const selectedLabels = (items, ids, labelFn) => {
    const set = new Set((ids || []).map(String));
    return items
      .filter((item) => set.has(String(item.id)))
      .map(labelFn)
      .join(", ");
  };

  const validateCurrentStep = () => {
    setMessage("");

    switch (currentStep?.key) {
      case "business_profile":
        if (!business.sectorIds.length)
          return "Select at least one Business sector.";
        if (!business.operatingCountryIds.length)
          return "Select at least one operating country.";
        if (!business.stageId) return "Select the Business stage.";
        return "";

      case "business_request":
        if (!business.fundingPurpose.trim())
          return "Enter the funding purpose.";
        return "";

      case "business_capital":
        if (!business.currencyId) return "Choose a currency.";
        if (
          business.amountMode === "specific" &&
          !(Number(business.capitalRequested) > 0)
        ) {
          return "Enter a valid capital amount.";
        }
        if (
          business.amountMode === "range" &&
          (!(Number(business.capitalMin) > 0) ||
            !(Number(business.capitalMax) > 0) ||
            Number(business.capitalMin) > Number(business.capitalMax))
        ) {
          return "Enter a valid capital range.";
        }
        if (!business.useOfFunds.trim()) return "Describe the use of funds.";
        return "";

      case "business_financing":
        if (!business.instrumentIds.length)
          return "Select at least one financing instrument.";

        if (!business.objectiveIds.length)
          return "Select at least one funding objective.";

        return "";

      case "investor_focus":
        if (!investor.targetSectorIds.length)
          return "Select at least one target sector.";
        if (!investor.targetCountryIds.length)
          return "Select at least one target country.";
        if (!investor.targetStageIds.length)
          return "Select at least one target stage.";
        return "";

      case "investor_ticket":
        if (
          !(Number(investor.ticketMin) >= 0) ||
          !(Number(investor.ticketMax) > 0) ||
          Number(investor.ticketMin) > Number(investor.ticketMax)
        ) {
          return "Enter a valid Investor ticket range.";
        }
        if (!investor.currencyId) return "Choose a ticket currency.";
        return "";

      case "investor_financing":
        if (!investor.instrumentIds.length)
          return "Select at least one supported financing instrument.";

        if (!investor.supportedObjectiveIds.length)
          return "Select at least one supported funding objective.";

        return "";

      case "founder_venture":
        if (!founder.ventureConcept.trim())
          return "Describe the venture concept.";
        if (!founder.sectorId) return "Select the proposed sector.";
        if (!founder.targetCountryIds.length)
          return "Select at least one intended market.";
        if (!founder.stageId) return "Select the venture stage.";
        return "";

      case "founder_capital":
        if (!(Number(founder.capitalRequested) > 0))
          return "Enter a valid requested capital amount.";
        if (!founder.currencyId) return "Choose a currency.";
        if (!founder.useOfCapital.trim())
          return "Describe the intended use of capital.";
        return "";

      case "founder_financing":
        if (!founder.instrumentIds.length)
          return "Select at least one financing instrument.";
        return "";

      default:
        return "";
    }
  };

  const handleTypeChange = async (
    nextType
  ) => {
    setType(
      nextType
    );

    // Changing the acting profile class invalidates
    // the previously selected Matching context.
    setUiStage(UI_STAGE.EXPLORE);
    setGoal("");

    setStep(0);
    setMessage("");
    setCompleted(false);

    setPopulationMatches(null);
    setMatchesLoading(false);
    setMatchError("");

    const profiles =
      profileOptions
        ?.available_profiles
        ?.[nextType] || [];

    const nextProfileId =
      profiles.length === 1
        ? String(
            profiles[0].profile_id
          )
        : (
            selectedProfileIds[
              nextType
            ] || ""
          );

    setSelectedProfileIds(
      (current) => ({
        ...current,
        [nextType]:
          nextProfileId,
      })
    );

    if (!nextProfileId) {
      setAccess(null);
      setGoal("");
      return;
    }

    try {
      setLoading(true);
      setLoadError("");

      await resolveSelectedProfile(
        nextType,
        nextProfileId
      );

    } catch (error) {
      setAccess(null);
      setGoal("");

      setLoadError(
        error.message ||
          "Unable to resolve the selected Matching profile."
      );

    } finally {
      setLoading(false);
    }
  };


  const handleProfileChange = async (
    nextProfileId
  ) => {
    const pendingGoal = goal;

    setSelectedProfileIds(
      (current) => ({
        ...current,
        [type]:
          nextProfileId,
      })
    );

    setStep(0);
    setMessage("");
    setCompleted(false);

    setPopulationMatches(null);
    setMatchesLoading(false);
    setMatchError("");

    if (!nextProfileId) {
      setAccess(null);
      setGoal("");
      setUiStage(UI_STAGE.EXPLORE);

      if (type === "business") {
        setBusiness(
          INITIAL_BUSINESS
        );

        businessDraftBaselineRef.current =
          null;
      }

      return;
    }

    try {
      setLoading(true);
      setLoadError("");

      const accessData =
        await resolveSelectedProfile(
          type,
          nextProfileId
        );

      const nextAllowedActions =
        new Set(
          accessData?.allowed_actions || []
        );

      if (
        pendingGoal &&
        nextAllowedActions.has(pendingGoal)
      ) {
        setGoal(pendingGoal);
        setUiStage(UI_STAGE.SETUP);
      } else {
        setGoal("");
        setUiStage(UI_STAGE.EXPLORE);
      }

    } catch (error) {
      setAccess(null);
      setGoal("");
      setUiStage(UI_STAGE.EXPLORE);

      setLoadError(
        error.message ||
          "Unable to resolve the selected Matching profile."
      );

    } finally {
      setLoading(false);
    }
  };


  // ------------------------------------------------------------
  // Setup-only human-facing gateway helpers
  // ------------------------------------------------------------

  const gatewayValuesForType = (
    profileType
  ) => {
    if (profileType === "business") {
      return [
        "find_investor",
      ];
    }

    if (profileType === "investor") {
      return [
        "find_business",
        "find_founder",
      ];
    }

    if (profileType === "founder") {
      return [
        "find_investor",
      ];
    }

    return [];
  };


  const chooseGatewayGoal = (
    profileType,
    accessData,
    pendingGoal = ""
  ) => {
    const allowed =
      new Set(
        accessData?.allowed_actions || []
      );

    const values =
      gatewayValuesForType(
        profileType
      ).filter(
        (value) =>
          allowed.has(value)
      );

    if (
      pendingGoal &&
      values.includes(
        pendingGoal
      )
    ) {
      return pendingGoal;
    }

    if (values.length === 1) {
      return values[0];
    }

    return "";
  };


  const handleSetupTypeChange = async (
    nextType
  ) => {
    const pendingGoal = goal;

    setType(nextType);
    setMessage("");
    setStep(0);
    setCompleted(false);

    setPopulationMatches(null);
    setMatchesLoading(false);
    setMatchError("");

    const profiles =
      profileOptions
        ?.available_profiles
        ?.[nextType] || [];

    const rememberedId =
      selectedProfileIds[
        nextType
      ] || "";

    const rememberedExists =
      profiles.some(
        (profile) =>
          String(
            profile.profile_id
          ) ===
          String(
            rememberedId
          )
      );

    const nextProfileId =
      rememberedExists
        ? String(
            rememberedId
          )
        : profiles.length
        ? String(
            profiles[0].profile_id
          )
        : "";

    setSelectedProfileIds(
      (current) => ({
        ...current,
        [nextType]:
          nextProfileId,
      })
    );

    setUiStage(
      UI_STAGE.SETUP
    );

    if (!nextProfileId) {
      setAccess(null);
      setGoal("");
      return;
    }

    try {
      setLoading(true);
      setLoadError("");

      const accessData =
        await resolveSelectedProfile(
          nextType,
          nextProfileId
        );

      setGoal(
        chooseGatewayGoal(
          nextType,
          accessData,
          pendingGoal
        )
      );

      if (
        nextType === "investor"
      ) {
        const profile =
          profiles.find(
            (item) =>
              String(
                item.profile_id
              ) ===
              String(
                nextProfileId
              )
          );

        const group =
          investorGroupForClass(
            profile?.investor_class
          );

        const options =
          INVESTOR_MATCHING_TYPES[
            group
          ] || [];

        const defaultType =
          options.some(
            (item) =>
              item.value ===
              profile?.investor_subtype
          )
            ? profile
                ?.investor_subtype
            : options[0]
                ?.value || "";

        setInvestor(
          (current) => ({
            ...current,
            declaredInvestorType:
              defaultType,
          })
        );
      }

    } catch (error) {
      setAccess(null);
      setGoal("");

      setLoadError(
        error.message ||
          "Unable to resolve the selected Matching profile."
      );

    } finally {
      setLoading(false);
    }
  };


  const handleSetupInvestorGroupChange =
    async (
      nextGroup
    ) => {
      const pendingGoal = goal;

      const profiles =
        investorProfiles.filter(
          (profile) =>
            investorGroupForClass(
              profile.investor_class
            ) ===
            nextGroup
        );

      const nextProfile =
        profiles[0] || null;

      if (!nextProfile) {
        return;
      }

      const nextProfileId =
        String(
          nextProfile.profile_id
        );

      setSelectedProfileIds(
        (current) => ({
          ...current,
          investor:
            nextProfileId,
        })
      );

      const options =
        INVESTOR_MATCHING_TYPES[
          nextGroup
        ] || [];

      const defaultType =
        options.some(
          (item) =>
            item.value ===
            nextProfile.investor_subtype
        )
          ? nextProfile
              .investor_subtype
          : options[0]
              ?.value || "";

      setInvestor(
        (current) => ({
          ...current,
          declaredInvestorType:
            defaultType,
        })
      );

      setMessage("");
      setPopulationMatches(null);
      setMatchesLoading(false);
      setMatchError("");

      try {
        setLoading(true);
        setLoadError("");

        const accessData =
          await resolveSelectedProfile(
            "investor",
            nextProfileId
          );

        setGoal(
          chooseGatewayGoal(
            "investor",
            accessData,
            pendingGoal
          )
        );

      } catch (error) {
        setAccess(null);
        setGoal("");

        setLoadError(
          error.message ||
            "Unable to resolve the selected Investor context."
        );

      } finally {
        setLoading(false);
      }
    };


  const handleSetupInvestorTypeChange =
    (
      nextInvestorType
    ) => {
      setInvestor(
        (current) => ({
          ...current,
          declaredInvestorType:
            nextInvestorType,
        })
      );

      setMessage("");
    };


  // ------------------------------------------------------------
  // Setup: change the active profile across owned profile classes
  // ------------------------------------------------------------
  //
  // This is UI orchestration only. It preserves the existing
  // /api/matching/access contract and asks the backend to resolve
  // allowed_actions for the newly selected profile.
  // ------------------------------------------------------------

  const handleActiveProfileSelection = async (selection) => {
    // The empty select entry is presentation-only. Do not destroy
    // the already-resolved active profile/access state if it is hit.
    if (!selection) {
      setMessage("");
      return;
    }

    const separatorIndex = selection.indexOf(":");

    if (separatorIndex < 0) {
      setMessage("Unable to resolve the selected profile.");
      return;
    }

    const nextType = selection.slice(0, separatorIndex);
    const nextProfileId = selection.slice(separatorIndex + 1);
    const pendingGoal = goal;

    setType(nextType);

    setSelectedProfileIds((current) => ({
      ...current,
      [nextType]: nextProfileId,
    }));

    setStep(0);
    setMessage("");
    setCompleted(false);

    setPopulationMatches(null);
    setMatchesLoading(false);
    setMatchError("");

    try {
      setLoading(true);
      setLoadError("");

      const accessData = await resolveSelectedProfile(
        nextType,
        nextProfileId
      );

      const nextAllowedActions = new Set(
        accessData?.allowed_actions || []
      );

      const pendingGoalStillAllowed =
        Boolean(
          pendingGoal &&
          nextAllowedActions.has(pendingGoal) &&
          !GOAL_META[pendingGoal]?.deferred
        );

      if (pendingGoalStillAllowed) {
        setGoal(pendingGoal);
        setMessage("");
      } else {
        setGoal("");

        if (pendingGoal) {
          setMessage(
            "The selected profile cannot use the previous direction. Choose an available direction below."
          );
        }
      }

      // Stay on Application Setup. The user should not be pushed
      // back to Explore simply because the acting profile changed.
      setUiStage(UI_STAGE.SETUP);

    } catch (error) {
      setAccess(null);
      setGoal("");
      setUiStage(UI_STAGE.SETUP);

      setLoadError(
        error.message ||
          "Unable to resolve the selected Matching profile."
      );

    } finally {
      setLoading(false);
    }
  };


  const handleSetupGoalChange = (nextGoal) => {
    if (!nextGoal) {
      setGoal("");
      setMessage("");
      setStep(0);
      return;
    }

    const meta = GOAL_META[nextGoal] || null;

    if (meta?.deferred || !allowedActionSet.has(nextGoal)) {
      setMessage(
        "This direction is not available for the selected profile."
      );
      return;
    }

    setGoal(nextGoal);
    setMessage("");
    setStep(0);
  };


  // ------------------------------------------------------------
  // Population endpoint routing
  // ------------------------------------------------------------
  //
  // The browser selects only the API surface associated with the
  // submitted role/action.
  //
  // The backend remains authoritative for actual execution-path
  // selection, candidate discovery, scoring, qualification and
  // ranking.
  //
  // Current live population routes:
  //
  //   A:
  //     Individual Investor -> Business
  //
  //   B:
  //     Professional / Institutional Investor -> Business
  //
  //   C-I / C-IP:
  //     Business -> Investor
  //
  //   E:
  //     Investor -> Founder / Entrepreneur
  //
  //   F:
  //     Founder / Entrepreneur -> Investor
  //
  // D1 / D2 remain intentionally deferred.
  // ------------------------------------------------------------

  const resolvePopulationEndpoint = ({
    submittedApplicationId,
    submissionType,
    matchingGoal,
    activeRole,
  }) => {
    if (submittedApplicationId == null) {
      return null;
    }

    const base =
      `/api/matching/applications/${submittedApplicationId}`;

    if (
      submissionType === "investor" &&
      matchingGoal === "find_business"
    ) {
      if (
        activeRole === "individual_investor"
      ) {
        return `${base}/matches`;
      }

      if (
        activeRole ===
        "professional_institutional_investor"
      ) {
        return (
          `${base}/professional-business-matches`
        );
      }

      return null;
    }

    if (
      submissionType === "business" &&
      matchingGoal === "find_investor"
    ) {
      return `${base}/investor-matches`;
    }

    if (
      submissionType === "investor" &&
      matchingGoal === "find_founder"
    ) {
      return `${base}/founder-matches`;
    }

    if (
      submissionType === "founder" &&
      matchingGoal === "find_investor"
    ) {
      return `${base}/founder-matches`;
    }

    return null;
  };


  const loadPopulationMatches = async ({
    submittedApplicationId,
    submissionType,
    matchingGoal,
    activeRole = null,
  }) => {
    const endpoint =
      resolvePopulationEndpoint({
        submittedApplicationId,
        submissionType,
        matchingGoal,
        activeRole,
      });

    if (!endpoint) {
      setPopulationMatches(null);
      setMatchesLoading(false);
      setMatchError("");
      return;
    }

    try {
      setMatchesLoading(true);
      setMatchError("");
      setPopulationMatches(null);

      const separator =
        endpoint.includes("?")
          ? "&"
          : "?";

      const result = await request(
        `${endpoint}${separator}candidate_limit=100`
      );

      setPopulationMatches(
        result || null
      );

    } catch (error) {
      console.error(
        "POPULATION MATCHING FAILURE:",
        error
      );

      setMatchError(
        error.message ||
          "Unable to load ranked Matching results."
      );

    } finally {
      setMatchesLoading(false);
    }
  };


  const handleSubmit = async (event) => {
    event.preventDefault();

    const error = validateCurrentStep();

    if (error) {
      setMessage(error);
      return;
    }

    if (step < steps.length - 1) {
      setStep((current) => current + 1);
      return;
    }

    const submissionProfileId =
      selectedProfileId ||
      (type === "business" && businessProfiles.length === 1
        ? String(businessProfiles[0].profile_id)
        : "");

    if (type === "business" && !submissionProfileId) {
      try {
        sessionStorage.setItem(
          "matching-business-pending",
          JSON.stringify({ goal, business })
        );
        setMessage("");
        setBusinessDraftPending(true);
      } catch {
        setMessage("This browser could not save your draft. Keep this tab open to retain your entries.");
      }
      return;
    }

    if (!submissionProfileId) {
      setMessage(`Select an active ${type} profile to submit this application.`);
      return;
    }

    // ------------------------------------------------------------
    // Business final submission
    // ------------------------------------------------------------

    if (type === "business") {
      try {
        setMessage("");

        const payload =
          buildBusinessPersistencePayload(
            business,
            submissionProfileId
          );

        businessAutosaveEnabledRef.current =
          false;

        if (
          businessDraftSaveTimerRef.current
        ) {
          clearTimeout(
            businessDraftSaveTimerRef.current
          );

          businessDraftSaveTimerRef.current =
            null;
        }

        await businessDraftSaveChainRef.current;

        const endpoint =
          goal === "find_investor"
            ? (
                "/api/matching/applications/"
                + "business/find-investor"
              )
            : "/api/matching/applications/business";

        const result = await request(
          endpoint,
          {
            method: "POST",
            body: payload,
          }
        );

        try {
          sessionStorage.removeItem("matching-business-pending");
        } catch {
          // Storage access does not affect a successful submission.
        }
        setBusinessDraftPending(false);

        if (result?.application_id != null) {
          const submittedApplicationId =
            result.application_id;

          setApplicationId(
            submittedApplicationId
          );

          setCompleted(true);

          void loadPopulationMatches({
            submittedApplicationId,
            submissionType: "business",
            matchingGoal: goal,
            activeRole:
              result?.active_role || "business",
          });

        } else {
          setCompleted(true);
        }

      } catch (error) {
        businessAutosaveEnabledRef.current =
          true;

        setMessage(
          error.message ||
            "Unable to save the Business Matching application."
        );
      }

      return;
    }

    // ------------------------------------------------------------
    // Investor final submission
    // ------------------------------------------------------------

    if (type === "investor") {
      try {
        setMessage("");

        const payload =
          buildInvestorPersistencePayload(
            investor,
            goal,
            selectedProfileIds.investor
          );

        const result = await request(
          "/api/matching/applications/investor",
          {
            method: "POST",
            body: payload,
          }
        );

        if (result?.application_id != null) {
          const submittedApplicationId =
            result.application_id;

          setApplicationId(
            submittedApplicationId
          );

          setCompleted(true);

          void loadPopulationMatches({
            submittedApplicationId,
            submissionType: "investor",
            matchingGoal: goal,
            activeRole:
              result?.active_role || null,
          });

        } else {
          setCompleted(true);
        }

      } catch (error) {
        setMessage(
          error.message ||
            "Unable to save the Investor Matching application."
        );
      }

      return;
    }

    // ------------------------------------------------------------
    // Founder / Entrepreneur final submission
    // ------------------------------------------------------------

    if (type === "founder") {
      try {
        setMessage("");

        const payload =
          buildFounderPersistencePayload(
            founder,
            goal,
            selectedProfileIds.founder
          );

        const result = await request(
          "/api/matching/applications/founder",
          {
            method: "POST",
            body: payload,
          }
        );

        if (result?.application_id != null) {
          const submittedApplicationId =
            result.application_id;

          setApplicationId(
            submittedApplicationId
          );

          setCompleted(true);

          void loadPopulationMatches({
            submittedApplicationId,
            submissionType: "founder",
            matchingGoal: goal,
            activeRole:
              result?.active_role ||
              "founder_entrepreneur",
          });

        } else {
          setCompleted(true);
        }

      } catch (error) {
        setMessage(
          error.message ||
            "Unable to save the Founder / Entrepreneur "
            + "Matching application."
        );
      }

      return;
    }
  };

  const guidance = useMemo(() => {
    switch (currentStep?.key) {
      case "business_profile":
        return {
          bullets: [
            "These selections are the Business-side source values used in Sector, Geographic and Stage Fit.",
            "Every option is loaded from a normalized Raymoch reference table.",
            "Industry options are filtered by the selected sectors.",
          ],
          source: "sectors + industries + countries_africans + stages",
          calculation:
            "The application records source selections. Sector Fit, Geographic Fit and Stage Fit are calculated later against an Investor candidate.",
        };

      case "business_request":
        return {
          bullets: [
            "Target market is application context and comes from countries_all.",
            "Funding purpose and project objective remain narrative because Raymoch does not yet have a canonical objective taxonomy.",
            "Objective Fit should not be fabricated from free text.",
          ],
          source: "countries_all + current Business matching application",
          calculation:
            "Target-market selections are structured. Objective Fit remains pending until a canonical objective taxonomy exists.",
        };

      case "business_capital":
        return {
          bullets: [
            "Amount and currency form the Business-side monetary source state.",
            "Currency choices come from ticket_currency.",
            "The separate Currency Resolver performs normalization downstream.",
          ],
          source: "Business application + ticket_currency",
          calculation:
            "Amount + currency are source values. Comparable monetary values and Ticket Fit are calculated downstream.",
        };

      case "business_financing":
        return {
          bullets: [
            "Financing instruments come from the live funding_instruments reference table.",
            "The Business selects the financing structures it will consider for this application.",
            "Investor classification comes from the candidate Investor profile and is not selected by the Business here.",
          ],
          source: "funding_instruments + current Business matching application",
          calculation:
            "Instrument Fit is calculated downstream by comparing the Business accepted instruments with the candidate Investor supported instruments.",
        };
      case "business_review":
        return {
          bullets: [
            "This review shows the source information collected by the application.",
            "The browser has not calculated any fit value or Match Score.",
            "Structured values are ready for backend source resolution.",
          ],
          source: "Collected Business source inputs",
          calculation:
            "Next backend stages construct relational features, then Compatibility and the Match Score.",
        };

      case "investor_focus":
        return {
          bullets: [
            "These preferences are the Investor-side source values used in Sector, Geographic and Stage Fit.",
            "Sector, industry, country and stage options are loaded from normalized Raymoch tables.",
            "Investor subtype is application routing metadata matching investors.investor_subtype.",
          ],
          source: "sectors + industries + countries_all + stages",
          calculation:
            "Investor preferences are source values. Fit scores appear only after comparison with a Business or Founder candidate.",
        };

      case "investor_ticket":
        return {
          bullets: [
            "Ticket minimum and maximum correspond to Investor monetary preferences.",
            "Currency options come from ticket_currency.",
            "The Currency Resolver normalizes monetary values downstream.",
          ],
          source: "Investor application + ticket_currency",
          calculation:
            "Ticket Fit is calculated after Business amount and Investor ticket preferences are normalized to comparable monetary values.",
        };

      case "investor_financing":
        return {
          bullets: [
            "Supported financing instruments come from funding_instruments.",
            "Mandate text and restrictions are current source context.",
            "Objective Fit remains pending a structured objective taxonomy.",
          ],
          source: "funding_instruments + Investor application",
          calculation:
            "Instrument Fit is relational. Narrative objective text is not converted into Objective Fit.",
        };

      case "investor_review":
        return {
          bullets: [
            "Review the Investor-side source values.",
            "No relational fit or Match Score has been calculated.",
            "These structured preferences can be mapped to investor_preferences and its normalized link tables.",
          ],
          source: "Collected Investor source inputs",
          calculation:
            "Candidate comparison creates Sector, Geography, Ticket, Instrument and Stage Fit downstream.",
        };

      case "founder_venture":
        return {
          bullets: [
            "Founder venture attributes are source values for Founder ↔ Investor matching.",
            "Sector, industry, market and stage options come from live reference tables.",
            "No Business Trust value is created here.",
          ],
          source: "sectors + industries + countries_all + stages",
          calculation:
            "Founder source information is compared with Investor preferences downstream.",
        };

      case "founder_capital":
        return {
          bullets: [
            "Requested capital and currency are Founder monetary source values.",
            "Currency options come from ticket_currency.",
            "Comparable monetary values are constructed downstream.",
          ],
          source: "Founder application + ticket_currency",
          calculation:
            "The Currency Resolver and Ticket Fit operate after source collection.",
        };

      case "founder_financing":
        return {
          bullets: [
            "Financing-instrument options come from funding_instruments.",
            "Project objective is narrative until a canonical objective taxonomy exists.",
            "Instrument Fit is calculated against Investor capabilities later.",
          ],
          source: "funding_instruments + Founder application",
          calculation:
            "Instrument selection is source information; Instrument Fit is relational.",
        };

      case "founder_review":
        return {
          bullets: [
            "Review Founder source inputs.",
            "No artificial CTI/ATS or Business Trust is created.",
            "Relational features are built downstream against Investor candidates.",
          ],
          source: "Collected Founder source inputs",
          calculation:
            "Founder source information feeds the applicable Founder ↔ Investor matching job.",
        };

      default:
        return {
          bullets: [],
          source: "Live reference tables + application input",
          calculation:
            "The browser gathers source information only. Fit values, Compatibility, Trust handling, Adaptive Evidence and Match Scores are calculated downstream.",
        };
    }
  }, [currentStep?.key]);

  const renderBusinessStep = () => {
    switch (currentStep?.key) {
      case "business_profile":
        return (
          <div className="matching-subsection">
            <h3>Business attributes used by matching</h3>
            <p>
              Select the source values that describe the Business for this
              matching application.
            </p>

            <div className="matching-fields">
              <SearchMultiSelect
                label="Sector(s)"
                source="sectors"
                help="Used as Business-side input to Sector Fit."
                items={refs.sectors}
                selected={business.sectorIds}
                onChange={(sectorIds) =>
                  setBusiness((current) => ({
                    ...current,
                    sectorIds,
                  }))
                }
                labelFn={(item) => item.title || item.name || String(item.id)}
                metaFn={(item) => item.description || ""}
                placeholder="Select sectors"
              />

              <SearchMultiSelect
                label="Industry / industries"
                source="industries"
                help="Filtered through industries.sector_id."
                items={filteredBusinessIndustries}
                selected={business.industryIds}
                onChange={(industryIds) =>
                  setBusiness((current) => ({ ...current, industryIds }))
                }
                labelFn={(item) => item.name || item.code || String(item.id)}
                metaFn={(item) => `Sector ID ${item.sector_id}`}
                placeholder={
                  business.sectorIds.length
                    ? "Select industries"
                    : "Select sector(s) first"
                }
              />

              <SearchMultiSelect
                label="Operating country / countries"
                source="countries_africans"
                help="Used as Business-side input to Geographic Fit."
                items={refs.african_countries
                  .filter((item) => item.countries_all_id != null)
                  .map((item) => ({ ...item, id: item.countries_all_id }))}
                selected={business.operatingCountryIds}
                onChange={(operatingCountryIds) =>
                  setBusiness((current) => ({
                    ...current,
                    operatingCountryIds,
                  }))
                }
                labelFn={(item) => item.name || item.iso3 || String(item.id)}
                metaFn={(item) => item.country_code || ""}
                placeholder="Select operating countries"
              />

              <SearchMultiSelect
                label="Business stage"
                source="stages"
                help="Used as Business-side input to Stage Fit."
                items={refs.stages}
                selected={business.stageId ? [business.stageId] : []}
                onChange={([stageId]) =>
                  setBusiness((current) => ({ ...current, stageId }))
                }
                labelFn={(item) => item.name || item.code || String(item.id)}
                placeholder="Select business stage"
                single
              />
            </div>
          </div>
        );

      case "business_request":
        return (
          <div className="matching-fields">
            <Field label="Funding purpose" full>
              <textarea
                value={business.fundingPurpose}
                onChange={(e) =>
                  setBusiness((current) => ({
                    ...current,
                    fundingPurpose: e.target.value,
                  }))
                }
                placeholder="Describe what this funding request is intended to accomplish."
              />
              <div className="matching-help">Narrative source context.</div>
            </Field>

            <Field label="Project objective" full>
              <textarea
                value={business.projectObjective}
                onChange={(e) =>
                  setBusiness((current) => ({
                    ...current,
                    projectObjective: e.target.value,
                  }))
                }
                placeholder="Describe the project, expansion plan or operating objective supported by this capital."
              />
              <div className="matching-help">
                Narrative until a canonical objective reference table is introduced.
              </div>
            </Field>

            <SearchMultiSelect
              label="Target market(s)"
              source="countries_all"
              help="Live country options for this funding request."
              items={refs.countries}
              selected={business.targetCountryIds}
              onChange={(targetCountryIds) =>
                setBusiness((current) => ({
                  ...current,
                  targetCountryIds,
                }))
              }
              labelFn={(item) => item.name || item.iso3 || String(item.id)}
              metaFn={(item) =>
                [item.region, item.subregion].filter(Boolean).join(" · ")
              }
              placeholder="Select target markets"
            />
          </div>
        );

      case "business_capital":
        return (
          <div className="matching-fields">
            <Field label="Amount structure">
              <select
                value={business.amountMode}
                onChange={(e) =>
                  setBusiness((current) => ({
                    ...current,
                    amountMode: e.target.value,
                  }))
                }
              >
                <option value="specific">Specific amount</option>
                <option value="range">Funding range</option>
              </select>
            </Field>

            <Field
              label="Currency"
              source="ticket_currency"
              help="Currency identity only; no conversion in the browser."
            >
              <select
                value={business.currencyId}
                onChange={(e) =>
                  setBusiness((current) => ({
                    ...current,
                    currencyId: e.target.value,
                  }))
                }
              >
                <option value="">Select currency</option>
                {refs.currencies.map((item) => (
                  <option key={item.id} value={item.id}>
                    {[item.code, item.name].filter(Boolean).join(" — ")}
                  </option>
                ))}
              </select>
            </Field>

            {business.amountMode === "specific" ? (
              <Field label="Capital requested">
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={business.capitalRequested}
                  onChange={(e) =>
                    setBusiness((current) => ({
                      ...current,
                      capitalRequested: e.target.value,
                    }))
                  }
                />
              </Field>
            ) : (
              <>
                <Field label="Minimum capital">
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={business.capitalMin}
                    onChange={(e) =>
                      setBusiness((current) => ({
                        ...current,
                        capitalMin: e.target.value,
                      }))
                    }
                  />
                </Field>
                <Field label="Maximum capital">
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={business.capitalMax}
                    onChange={(e) =>
                      setBusiness((current) => ({
                        ...current,
                        capitalMax: e.target.value,
                      }))
                    }
                  />
                </Field>
              </>
            )}

            <Field label="Use of funds" full>
              <textarea
                value={business.useOfFunds}
                onChange={(e) =>
                  setBusiness((current) => ({
                    ...current,
                    useOfFunds: e.target.value,
                  }))
                }
                placeholder="Describe how the capital will be deployed."
              />
            </Field>
          </div>
        );

      case "business_financing":
        return (
          <div className="matching-subsection">
            <h3>Accepted financing instruments</h3>
            <p>Select every structure this Business will consider.</p>

            <div className="matching-fields">
              <SearchMultiSelect
                label="Financing instruments"
                source="funding_instruments"
                help="Used as Business-side input to Instrument Fit."
                items={refs.funding_instruments}
                selected={business.instrumentIds}
                onChange={(instrumentIds) =>
                  setBusiness((current) => ({
                    ...current,
                    instrumentIds,
                  }))
                }
                labelFn={(item) =>
                  item.name || item.code || String(item.id)
                }
                metaFn={(item) => item.description || ""}
                placeholder="Select financing instruments"
              />

              <SearchMultiSelect
                label="Funding objectives"
                source="funding_objectives"
                help="Structured Business-side input to Objective Fit."
                items={refs.funding_objectives}
                onOpen={async () => {
                  const data = await request("/api/matching/reference-data", {
                    cache: "no-store",
                  });
                  setRefs((current) => ({
                    ...current,
                    funding_objectives: data.funding_objectives || [],
                  }));
                }}
                selected={business.objectiveIds}
                onChange={(objectiveIds) =>
                  setBusiness((current) => ({
                    ...current,
                    objectiveIds,
                  }))
                }
                labelFn={(item) =>
                  item.name || item.code || String(item.id)
                }
                metaFn={(item) => item.description || ""}
                placeholder="Select funding objectives"
              />
            </div>
          </div>
        );


      case "business_review": {
        const stage = refs.stages.find(
          (item) => String(item.id) === String(business.stageId)
        );
        const currency = refs.currencies.find(
          (item) => String(item.id) === String(business.currencyId)
        );
        const amount =
          business.amountMode === "specific"
            ? money(business.capitalRequested)
            : `${money(business.capitalMin)} – ${money(
                business.capitalMax
              )}`;

        
        return (
          <>
            <div className="matching-review-grid">
              <ReviewCard
                label="Sectors"
                value={selectedLabels(
                  refs.sectors,
                  business.sectorIds,
                  (item) => item.title || item.name
                )}
                onEdit={() => editStep("business_profile")}
              />

              <ReviewCard
                label="Industries"
                value={selectedLabels(
                  refs.industries,
                  business.industryIds,
                  (item) => item.name
                )}
                onEdit={() => editStep("business_profile")}
              />

              <ReviewCard
                label="Operating countries"
                value={selectedLabels(
                  refs.countries,
                  business.operatingCountryIds,
                  (item) => item.name
                )}
                onEdit={() => editStep("business_profile")}
              />

              <ReviewCard
                label="Business stage"
                value={stage?.name || stage?.code}
                onEdit={() => editStep("business_profile")}
              />

              <ReviewCard
                label="Funding purpose"
                value={business.fundingPurpose}
                onEdit={() => editStep("business_request")}
              />

              <ReviewCard
                label="Project objective"
                value={business.projectObjective}
                onEdit={() => editStep("business_request")}
              />

              <ReviewCard
                label="Target markets"
                value={selectedLabels(
                  refs.countries,
                  business.targetCountryIds,
                  (item) => item.name
                )}
                onEdit={() => editStep("business_request")}
              />

              <ReviewCard
                label="Capital"
                value={`${amount} ${currency?.code || ""}`.trim()}
                onEdit={() => editStep("business_capital")}
              />

              <ReviewCard
                label="Use of funds"
                value={business.useOfFunds}
                onEdit={() => editStep("business_capital")}
              />

              <ReviewCard
                label="Financing instruments"
                value={selectedLabels(
                  refs.funding_instruments,
                  business.instrumentIds,
                  (item) => item.name || item.code
                )}
                onEdit={() => editStep("business_financing")}
              />

              <ReviewCard
                label="Funding objectives"
                value={selectedLabels(
                  refs.funding_objectives,
                  business.objectiveIds,
                  (item) => item.name || item.label || item.code
                )}
                onEdit={() => editStep("business_financing")}
              />
            </div>

            <div className="matching-notice">
              This UI captures the structured source variables required for
              Sector, Geography, Ticket, Instrument, Stage and Objective Fit.
              Narrative fields remain available as supporting application context.
            </div>
          </>
        );
        }

        default:
          return null;
        }
        };






  const renderInvestorStep = () => {
    switch (currentStep?.key) {
      case "investor_focus":
        return (
          <div className="matching-fields">
            <Field label="Preference / mandate name" full>
              <input
                type="text"
                value={investor.preferenceName}
                onChange={(e) =>
                  setInvestor((current) => ({
                    ...current,
                    preferenceName: e.target.value,
                  }))
                }
                placeholder="Example: East Africa growth mandate"
              />
              <div className="matching-help">
                Maps naturally to investor_preferences.preference_name when
                persistence is connected.
              </div>
            </Field>

            <SearchMultiSelect
              label="Target sectors"
              source="sectors"
              help="Investor-side input to Sector Fit."
              items={refs.sectors}
              selected={investor.targetSectorIds}
              onChange={(targetSectorIds) =>
                setInvestor((current) => ({
                  ...current,
                  targetSectorIds,
                  targetIndustryIds: [],
                }))
              }
              labelFn={(item) => item.title || item.name || String(item.id)}
              metaFn={(item) => item.description || ""}
              placeholder="Select target sectors"
            />

            <SearchMultiSelect
              label="Target industries"
              source="industries"
              help="Filtered through industries.sector_id."
              items={filteredInvestorIndustries}
              selected={investor.targetIndustryIds}
              onChange={(targetIndustryIds) =>
                setInvestor((current) => ({
                  ...current,
                  targetIndustryIds,
                }))
              }
              labelFn={(item) => item.name || item.code || String(item.id)}
              metaFn={(item) => `Sector ID ${item.sector_id}`}
              placeholder={
                investor.targetSectorIds.length
                  ? "Select target industries"
                  : "Select target sector(s) first"
              }
            />

            <SearchMultiSelect
              label="Target countries"
              source="countries_all"
              help="Investor-side input to Geographic Fit."
              items={refs.countries}
              selected={investor.targetCountryIds}
              onChange={(targetCountryIds) =>
                setInvestor((current) => ({
                  ...current,
                  targetCountryIds,
                }))
              }
              labelFn={(item) => item.name || item.iso3 || String(item.id)}
              metaFn={(item) =>
                [item.region, item.subregion].filter(Boolean).join(" · ")
              }
              placeholder="Select target countries"
            />

            <SearchMultiSelect
              label="Target Business stages"
              source="stages"
              help="Investor-side input to Stage Fit."
              items={refs.stages}
              selected={investor.targetStageIds}
              onChange={(targetStageIds) =>
                setInvestor((current) => ({
                  ...current,
                  targetStageIds,
                }))
              }
              labelFn={(item) => item.name || item.code || String(item.id)}
              metaFn={(item) => item.description || ""}
              placeholder="Select target stages"
            />
          </div>
        );

      case "investor_ticket":
        return (
          <div className="matching-fields">
            <Field label="Minimum ticket">
              <input
                type="number"
                min="0"
                step="0.01"
                value={investor.ticketMin}
                onChange={(e) =>
                  setInvestor((current) => ({
                    ...current,
                    ticketMin: e.target.value,
                  }))
                }
              />
              <div className="matching-help">
                Corresponds to investor_preferences.ticket_min.
              </div>
            </Field>

            <Field label="Maximum ticket">
              <input
                type="number"
                min="0"
                step="0.01"
                value={investor.ticketMax}
                onChange={(e) =>
                  setInvestor((current) => ({
                    ...current,
                    ticketMax: e.target.value,
                  }))
                }
              />
              <div className="matching-help">
                Corresponds to investor_preferences.ticket_max.
              </div>
            </Field>

            <Field
              label="Ticket currency"
              source="ticket_currency"
              help="Canonical currency selector for the application."
            >
              <select
                value={investor.currencyId}
                onChange={(e) =>
                  setInvestor((current) => ({
                    ...current,
                    currencyId: e.target.value,
                  }))
                }
              >
                <option value="">Select currency</option>
                {refs.currencies.map((item) => (
                  <option key={item.id} value={item.id}>
                    {[item.code, item.name].filter(Boolean).join(" — ")}
                  </option>
                ))}
              </select>
            </Field>

            <Field label="Candidate verification filter">
              <label className="matching-inline-check">
                <input
                  type="checkbox"
                  checked={investor.verifiedOnly}
                  onChange={(e) =>
                    setInvestor((current) => ({
                      ...current,
                      verifiedOnly: e.target.checked,
                    }))
                  }
                />
                Verified companies only
              </label>
              <div className="matching-help">
                Corresponds to investor_preferences.verified_companies_only.
                This is a candidate filter, not a Match Score component.
              </div>
            </Field>
          </div>
        );

      case "investor_financing":
        return (
          <div className="matching-fields">
            <SearchMultiSelect
              label="Supported financing instruments"
              source="funding_instruments"
              help="Investor-side input to Instrument Fit."
              items={refs.funding_instruments}
              selected={investor.instrumentIds}
              onChange={(instrumentIds) =>
                setInvestor((current) => ({
                  ...current,
                  instrumentIds,
                }))
              }
              labelFn={(item) => item.name || item.code || String(item.id)}
              metaFn={(item) => item.description || ""}
              placeholder="Select financing instruments"
            />
            

            <SearchMultiSelect
              label="Supported funding objectives"
              source="funding_objectives"
              help="Structured Investor-side input to Objective Fit."
              items={refs.funding_objectives}
              selected={investor.supportedObjectiveIds}
              onChange={(supportedObjectiveIds) =>
                setInvestor((current) => ({
                  ...current,
                  supportedObjectiveIds,
                }))
              }
              labelFn={(item) =>
                item.name || item.code || String(item.id)
              }
              metaFn={(item) => item.description || ""}
              placeholder="Select supported funding objectives"
            />


            <Field label="Investment mandate" full>
              <textarea
                value={investor.mandate}
                onChange={(e) =>
                  setInvestor((current) => ({
                    ...current,
                    mandate: e.target.value,
                  }))
                }
                placeholder="Describe the current investment mandate."
              />
            </Field>

            <Field label="Investment objectives" full>
              <textarea
                value={investor.objectives}
                onChange={(e) =>
                  setInvestor((current) => ({
                    ...current,
                    objectives: e.target.value,
                  }))
                }
                placeholder="Describe the objectives supported by this mandate."
              />
              <div className="matching-help">
                Narrative context supplements the structured objective selections above.
              </div>
            </Field>

            <Field label="Restrictions / exclusions" full>
              <textarea
                value={investor.restrictions}
                onChange={(e) =>
                  setInvestor((current) => ({
                    ...current,
                    restrictions: e.target.value,
                  }))
                }
                placeholder="State material restrictions, if any."
              />
            </Field>
          </div>
        );

      case "investor_review": {
        const currency = refs.currencies.find(
          (item) => String(item.id) === String(investor.currencyId)
        );

        return (
          <div className="matching-review-grid">
            <ReviewCard
              label="Investor class"
              value={
                activeInvestorProfile
                  ?.investor_class || "—"
              }
            />

            <ReviewCard
              label="Investor subtype"
              value={
                activeInvestorProfile
                  ?.investor_subtype || "—"
              }
            />
            <ReviewCard
              label="Preference name"
              value={investor.preferenceName}
            />
            <ReviewCard
              label="Target sectors"
              value={selectedLabels(
                refs.sectors,
                investor.targetSectorIds,
                (item) => item.title || item.name
              )}
            />
            <ReviewCard
              label="Target industries"
              value={selectedLabels(
                refs.industries,
                investor.targetIndustryIds,
                (item) => item.name
              )}
            />
            <ReviewCard
              label="Target countries"
              value={selectedLabels(
                refs.countries,
                investor.targetCountryIds,
                (item) => item.name
              )}
            />
            <ReviewCard
              label="Target stages"
              value={selectedLabels(
                refs.stages,
                investor.targetStageIds,
                (item) => item.name
              )}
            />
            <ReviewCard
              label="Ticket range"
              value={`${money(investor.ticketMin)} – ${money(
                investor.ticketMax
              )} ${currency?.code || ""}`.trim()}
            />
            <ReviewCard
              label="Verified companies only"
              value={investor.verifiedOnly ? "Yes" : "No"}
            />
            <ReviewCard
              label="Financing instruments"
              value={selectedLabels(
                refs.funding_instruments,
                investor.instrumentIds,
                (item) => item.name || item.code
              )}
            />
            <ReviewCard label="Mandate" value={investor.mandate} />
            <ReviewCard label="Objectives" value={investor.objectives} />
            <ReviewCard label="Restrictions" value={investor.restrictions} />
          </div>
        );
      }

      default:
        return null;
    }
  };

  const renderFounderStep = () => {
    switch (currentStep?.key) {
      case "founder_venture":
        return (
          <div className="matching-fields">
            <Field label="Venture concept" full>
              <textarea
                value={founder.ventureConcept}
                onChange={(e) =>
                  setFounder((current) => ({
                    ...current,
                    ventureConcept: e.target.value,
                  }))
                }
                placeholder="Describe the proposed venture."
              />
            </Field>

            <Field
              label="Proposed sector"
              source="sectors"
              help="Source value for Sector Fit."
            >
              <select
                value={founder.sectorId}
                onChange={(e) =>
                  setFounder((current) => ({
                    ...current,
                    sectorId: e.target.value,
                    industryId: "",
                  }))
                }
              >
                <option value="">Select proposed sector</option>
                {refs.sectors.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.title || item.name || item.id}
                  </option>
                ))}
              </select>
            </Field>

            <Field
              label="Industry"
              source="industries"
              help="Filtered by industries.sector_id."
            >
              <select
                value={founder.industryId}
                onChange={(e) =>
                  setFounder((current) => ({
                    ...current,
                    industryId: e.target.value,
                  }))
                }
              >
                <option value="">
                  {founder.sectorId ? "Select industry" : "Choose sector first"}
                </option>
                {filteredFounderIndustries.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name || item.code || item.id}
                  </option>
                ))}
              </select>
            </Field>

            <SearchMultiSelect
              label="Intended market(s)"
              source="countries_all"
              help="Source values for geographic comparison."
              items={refs.countries}
              selected={founder.targetCountryIds}
              onChange={(targetCountryIds) =>
                setFounder((current) => ({
                  ...current,
                  targetCountryIds,
                }))
              }
              labelFn={(item) => item.name || item.iso3 || String(item.id)}
              metaFn={(item) =>
                [item.region, item.subregion].filter(Boolean).join(" · ")
              }
              placeholder="Select intended markets"
            />

            <Field
              label="Venture stage"
              source="stages"
              help="Source value for stage comparison."
            >
              <select
                value={founder.stageId}
                onChange={(e) =>
                  setFounder((current) => ({
                    ...current,
                    stageId: e.target.value,
                  }))
                }
              >
                <option value="">Select venture stage</option>
                {refs.stages.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name || item.code || item.id}
                  </option>
                ))}
              </select>
            </Field>
          </div>
        );

      case "founder_capital":
        return (
          <div className="matching-fields">
            <Field label="Capital requested">
              <input
                type="number"
                min="0"
                step="0.01"
                value={founder.capitalRequested}
                onChange={(e) =>
                  setFounder((current) => ({
                    ...current,
                    capitalRequested: e.target.value,
                  }))
                }
              />
            </Field>

            <Field
              label="Currency"
              source="ticket_currency"
              help="Currency identity only."
            >
              <select
                value={founder.currencyId}
                onChange={(e) =>
                  setFounder((current) => ({
                    ...current,
                    currencyId: e.target.value,
                  }))
                }
              >
                <option value="">Select currency</option>
                {refs.currencies.map((item) => (
                  <option key={item.id} value={item.id}>
                    {[item.code, item.name].filter(Boolean).join(" — ")}
                  </option>
                ))}
              </select>
            </Field>

            <Field label="Intended use of capital" full>
              <textarea
                value={founder.useOfCapital}
                onChange={(e) =>
                  setFounder((current) => ({
                    ...current,
                    useOfCapital: e.target.value,
                  }))
                }
                placeholder="Describe how the capital would be used."
              />
            </Field>
          </div>
        );

      case "founder_financing":
        return (
          <div className="matching-fields">
            <SearchMultiSelect
              label="Proposed / acceptable financing instruments"
              source="funding_instruments"
              help="Source value for Instrument Fit."
              items={refs.funding_instruments}
              selected={founder.instrumentIds}
              onChange={(instrumentIds) =>
                setFounder((current) => ({
                  ...current,
                  instrumentIds,
                }))
              }
              labelFn={(item) => item.name || item.code || String(item.id)}
              metaFn={(item) => item.description || ""}
              placeholder="Select financing instruments"
            />

            <Field label="Project / funding objective" full>
              <textarea
                value={founder.projectObjective}
                onChange={(e) =>
                  setFounder((current) => ({
                    ...current,
                    projectObjective: e.target.value,
                  }))
                }
                placeholder="Describe the objective this funding would support."
              />
              <div className="matching-help">
                Narrative context supplements the structured objective selections above.
              </div>
            </Field>
          </div>
        );

      case "founder_review": {
        const sector = refs.sectors.find(
          (item) => String(item.id) === String(founder.sectorId)
        );
        const industry = refs.industries.find(
          (item) => String(item.id) === String(founder.industryId)
        );
        const stage = refs.stages.find(
          (item) => String(item.id) === String(founder.stageId)
        );
        const currency = refs.currencies.find(
          (item) => String(item.id) === String(founder.currencyId)
        );

        return (
          <div className="matching-review-grid">
            <ReviewCard label="Venture concept" value={founder.ventureConcept} />
            <ReviewCard
              label="Sector"
              value={sector?.title || sector?.name}
            />
            <ReviewCard label="Industry" value={industry?.name} />
            <ReviewCard
              label="Intended markets"
              value={selectedLabels(
                refs.countries,
                founder.targetCountryIds,
                (item) => item.name
              )}
            />
            <ReviewCard
              label="Venture stage"
              value={stage?.name || stage?.code}
            />
            <ReviewCard
              label="Capital requested"
              value={`${money(founder.capitalRequested)} ${
                currency?.code || ""
              }`.trim()}
            />
            <ReviewCard
              label="Use of capital"
              value={founder.useOfCapital}
            />
            <ReviewCard
              label="Financing instruments"
              value={selectedLabels(
                refs.funding_instruments,
                founder.instrumentIds,
                (item) => item.name || item.code
              )}
            />
            <ReviewCard
              label="Project objective"
              value={founder.projectObjective}
            />
          </div>
        );
      }

      default:
        return null;
    }
  };

  const renderCurrentStep = () => {
    if (type === "business") return renderBusinessStep();
    if (type === "investor") return renderInvestorStep();
    return renderFounderStep();
  };

    if (completed) {

      const populationPathAvailable =
        (
          type === "investor" &&
          (
            goal === "find_business" ||
            goal === "find_founder"
          )
        ) ||
        (
          type === "business" &&
          goal === "find_investor"
        ) ||
        (
          type === "founder" &&
          goal === "find_investor"
        );

      const populationTitle =
        type === "investor" &&
        goal === "find_business"
          ? "Ranked Business matches"
          : type === "investor" &&
            goal === "find_founder"
          ? "Ranked Founder / Entrepreneur matches"
          : (
              type === "business" ||
              type === "founder"
            ) &&
            goal === "find_investor"
          ? "Ranked Investor matches"
          : "Ranked matches";

      const populationSubject =
        type === "investor" &&
        goal === "find_business"
          ? "Business"
          : type === "investor" &&
            goal === "find_founder"
          ? "Founder / Entrepreneur"
          : "Investor";

      const topMatches = Array.isArray(
        populationMatches?.top_matches
      )
        ? populationMatches.top_matches
        : [];

      const suggestedMatches = Array.isArray(
        populationMatches?.suggested_matches
      )
        ? populationMatches.suggested_matches
        : [];

      const rankedMatches = Array.isArray(
        populationMatches?.ranked_matches
      )
        ? populationMatches.ranked_matches
        : [];

      const countsResult =
        populationMatches?.counts || {};

      return (
        <>
          <Header />

          <div className="matching-complete">
            <div className="matching-complete-icon">
              ✓
            </div>

            <h2>
              Matching application submitted
            </h2>

            <div
              style={{
                fontSize: "1.2rem",
                fontWeight: 700,
                margin: "14px 0 18px",
              }}
            >
              {applicationId != null
                ? `Application #${applicationId}`
                : "Application submitted"}
            </div>

            <p>
              Your Matching application and structured
              source inputs were saved successfully.
            </p>

            {populationPathAvailable ? (
              <div
                style={{
                  width: "100%",
                  maxWidth: "920px",
                  margin: "28px auto",
                  textAlign: "left",
                }}
              >
                <h3
                  style={{
                    marginBottom: "8px",
                  }}
                >
                  {populationTitle}
                </h3>

                <p
                  style={{
                    marginTop: 0,
                    color: "#667085",
                  }}
                >
                  Match Scores, ranking, qualification,
                  Top Matches and Suggested Matches are
                  returned by the backend Matching Engine.
                  The browser does not recalculate or
                  reorder them.
                </p>

                {matchesLoading ? (
                  <div
                    style={{
                      marginTop: "18px",
                    }}
                  >
                    Running the Matching Engine across
                    the current scoreable{" "}
                    {populationSubject} population…
                  </div>
                ) : null}

                {matchError ? (
                  <div
                    style={{
                      margin: "18px 0",
                      padding: "12px 14px",
                      border:
                        "1px solid #f0c8c8",
                      borderRadius: "10px",
                    }}
                  >
                    {matchError}
                  </div>
                ) : null}

                {!matchesLoading &&
                !matchError &&
                populationMatches ? (
                  <>
                    <div
                      style={{
                        display: "grid",
                        gridTemplateColumns:
                          "repeat(auto-fit, minmax(130px, 1fr))",
                        gap: "10px",
                        marginTop: "20px",
                      }}
                    >
                      {[
                        [
                          "Discovered",
                          countsResult.discovered,
                        ],
                        [
                          "Scored",
                          countsResult.scored,
                        ],
                        [
                          "Qualified",
                          countsResult.qualified,
                        ],
                        [
                          "Unqualified",
                          countsResult.unqualified,
                        ],
                        [
                          "Failed",
                          countsResult.failed,
                        ],
                        [
                          "Recommendations",
                          countsResult.recommendations,
                        ],
                      ].map(
                        ([label, value]) => (
                          <div
                            key={label}
                            style={{
                              padding: "12px 14px",
                              border:
                                "1px solid #e6e9ef",
                              borderRadius: "12px",
                              background: "#ffffff",
                            }}
                          >
                            <div
                              style={{
                                fontSize: "0.78rem",
                                fontWeight: 800,
                                textTransform:
                                  "uppercase",
                                letterSpacing:
                                  "0.04em",
                                color: "#667085",
                              }}
                            >
                              {label}
                            </div>

                            <div
                              style={{
                                marginTop: "4px",
                                fontSize: "1.3rem",
                                fontWeight: 900,
                              }}
                            >
                              {value ?? 0}
                            </div>
                          </div>
                        )
                      )}
                    </div>

                    <PopulationMatchSection
                      title="Top Matches"
                      copy={
                        "The first five qualified "
                        + "recommendations."
                      }
                      matches={topMatches}
                    />

                    <PopulationMatchSection
                      title="Suggested Matches"
                      copy={
                        "Additional qualified "
                        + "recommendations after "
                        + "Top Matches."
                      }
                      matches={suggestedMatches}
                    />

                    {rankedMatches.length ? (
                      <details
                        style={{
                          marginTop: "28px",
                          borderTop:
                            "1px solid #e6e9ef",
                          paddingTop: "18px",
                        }}
                      >
                        <summary
                          style={{
                            cursor: "pointer",
                            fontWeight: 800,
                          }}
                        >
                          View full ranked population (
                          {rankedMatches.length})
                        </summary>

                        <div
                          style={{
                            marginTop: "10px",
                          }}
                        >
                          {rankedMatches.map(
                            (match) => (
                              <PopulationMatchCard
                                key={
                                  `ranked-`
                                  + `${match.rank}-`
                                  + `${match.candidate_id}`
                                }
                                match={match}
                              />
                            )
                          )}
                        </div>
                      </details>
                    ) : null}
                  </>
                ) : null}

                {!matchesLoading &&
                !matchError &&
                !populationMatches ? (
                  <div
                    style={{
                      marginTop: "18px",
                      color: "#667085",
                    }}
                  >
                    Ranked results are not available yet.
                  </div>
                ) : null}
              </div>
            ) : null}

            <div className="matching-complete-actions">
              <button
                type="button"
                className="matching-complete-done"
                onClick={() =>
                  window.location.assign("/services")
                }
              >
                Done
              </button>
            </div>
          </div>

          <Footer />
        </>
      );
    }


  return (
    <>
      <Header />

      <div className="matching-page">
        <main className="matching-main">
          <section className="matching-shell">


            {/* ============================================================
                SCREEN 1 — EXPLORE
                ============================================================ */}
            {uiStage === UI_STAGE.EXPLORE ? (
              <section className="explore-showcase">
                <div className="explore-showcase-copy">
                  <h1>Explore</h1>

                  <h2>
                    Find what&apos;s next.
                  </h2>

                  <p>
                    Discover businesses, founders, investors, and
                    opportunities aligned with what you want to build,
                    fund, or pursue.
                  </p>

                  
                  {message ? (
                    <div className="matching-error explore-entry-error">
                      {message}
                    </div>
                  ) : null}
                </div>

                <div className="explore-showcase-cards">
                  {goalOptions
                    .filter(
                      (item) =>
                        !Boolean(
                          (EXPLORE_CARD_META[item.value] ||
                            GOAL_META[item.value])?.deferred
                        )
                    )
                    .map((item) => {
                      const meta =
                        EXPLORE_CARD_META[item.value] || {
                          eyebrow: "EXPLORE",
                          title: item.label,
                          description: "",
                          cta: item.label,
                          tone: "cream",
                        };

                      return (
                        <article
                          key={item.value}
                          className={
                            `explore-editorial-card ` +
                            `explore-editorial-card--${meta.tone}`
                          }
                        >
                          <div className="explore-editorial-card-inner">
                            <div className="explore-editorial-eyebrow">
                              {meta.eyebrow}
                            </div>

                            <h3>{meta.title}</h3>

                            <p>{meta.description}</p>
                          </div>

                          <button
                            type="button"
                            className="explore-editorial-cta"
                            disabled={loading}
                            onClick={() =>
                              handleExploreSelect(item.value)
                            }
                          >
                            {meta.cta} →
                          </button>
                        </article>
                      );
                    })}
                </div>
              </section>
            ) : null}


            {/* ============================================================
                SCREEN 2 — APPLICATION SETUP
                ============================================================ */}
            {uiStage === UI_STAGE.SETUP ? (
              <section className="matching-card matching-gateway">

                <div className="matching-gateway-head">
                  <div>
                    <div className="matching-gateway-eyebrow">
                      Application setup
                    </div>

                    <h2>
                      Start a Matching Application
                    </h2>

                    <p>
                      Choose how you&apos;re entering Matching and
                      what you want to find.
                    </p>
                  </div>
                </div>


                <div className="matching-gateway-layout">

                  <div className="matching-gateway-controls">

                    <div className="matching-gateway-section">
                      <div className="matching-gateway-section-title">
                        Continue as
                      </div>

                      <div className="matching-direction-selector">
                        <select
                          value={type}
                          disabled={
                            loading ||
                            !availableProfileTypes.length
                          }
                          onChange={(event) =>
                            void handleSetupTypeChange(
                              event.target.value
                            )
                          }
                        >
                          {availableProfileTypes.map(
                            (item) => (
                              <option
                                key={item.value}
                                value={item.value}
                              >
                                {item.label}
                              </option>
                            )
                          )}
                        </select>
                      </div>
                    </div>


                    {type === "investor" ? (
                      <div className="matching-gateway-section">

                        <div className="matching-gateway-section-title">
                          Investor context
                        </div>

                        <div className="matching-gateway-investor-fields">

                          <div className="matching-direction-selector">
                            <label htmlFor="matching-investor-group">
                              Acting as
                            </label>

                            <select
                              id="matching-investor-group"
                              value={
                                selectedInvestorGroup
                              }
                              disabled={
                                loading ||
                                !investorGroupOptions.length
                              }
                              onChange={(event) =>
                                void handleSetupInvestorGroupChange(
                                  event.target.value
                                )
                              }
                            >
                              {investorGroupOptions.map(
                                (group) => (
                                  <option
                                    key={group}
                                    value={group}
                                  >
                                    {group ===
                                    "individual_personal"
                                      ? "Individual / Personal"
                                      : "Corporate / Professional / Institutional"}
                                  </option>
                                )
                              )}
                            </select>
                          </div>


                          <div className="matching-direction-selector">
                            <label htmlFor="matching-investor-type">
                              Investor type
                            </label>

                            <select
                              id="matching-investor-type"
                              value={
                                selectedInvestorType
                              }
                              disabled={
                                loading ||
                                !investorTypeOptions.length
                              }
                              onChange={(event) =>
                                handleSetupInvestorTypeChange(
                                  event.target.value
                                )
                              }
                            >
                              {investorTypeOptions.map(
                                (item) => (
                                  <option
                                    key={item.value}
                                    value={item.value}
                                  >
                                    {item.label}
                                  </option>
                                )
                              )}
                            </select>
                          </div>

                        </div>
                      </div>
                    ) : null}


                    <div className="matching-gateway-section">
                      <div className="matching-gateway-section-title">
                        What are you looking for?
                      </div>

                      <div className="matching-direction-selector">
                        <select
                          value={
                            gatewayGoalOptions.some(
                              (item) =>
                                item.value === goal
                            )
                              ? goal
                              : ""
                          }
                          disabled={
                            loading ||
                            !access ||
                            !selectedProfileId ||
                            !gatewayGoalOptions.length
                          }
                          onChange={(event) => {
                            setGoal(
                              event.target.value
                            );
                            setMessage("");
                          }}
                        >
                          <option value="" disabled>
                            Select what you are looking for
                          </option>

                          {gatewayGoalOptions.map(
                            (item) => (
                              <option
                                key={item.value}
                                value={item.value}
                              >
                                {item.label}
                              </option>
                            )
                          )}
                        </select>
                      </div>
                    </div>

                  </div>


                  <aside className="matching-gateway-context-card">

                    {type === "investor" ? (
                      <>
                        <div className="matching-context-kicker">
                          Investor context
                        </div>

                        <div className="matching-context-role">
                          {selectedInvestorGroup ===
                          "individual_personal"
                            ? "Individual / Personal"
                            : "Corporate / Professional / Institutional"}
                        </div>

                        <h3>
                          {selectedInvestorTypeMeta
                            ?.label ||
                            "Investment profile"}
                        </h3>

                        <p>
                          {selectedInvestorTypeMeta
                            ?.description ||
                            "Select an investor type to describe your investment activity."}
                        </p>

                        <div className="matching-context-divider" />

                        <div className="matching-context-note-title">
                          Matching context
                        </div>

                        <p className="matching-context-note">
                          This selection describes your investment
                          activity. Your authorized Investor account
                          continues to control access to Matching.
                        </p>
                      </>
                    ) : type === "business" ? (
                      <>
                        <div className="matching-context-kicker">
                          Business matching
                        </div>

                        <h3>
                          Find capital aligned with your business.
                        </h3>

                        <p>
                          Match your company with investors based on
                          its market, stage, capital requirements,
                          financing preferences, and matching inputs.
                        </p>
                      </>
                    ) : (
                      <>
                        <div className="matching-context-kicker">
                          Founder matching
                        </div>

                        <h3>
                          Find investors for your venture.
                        </h3>

                        <p>
                          Use your founder and venture context to
                          discover investors aligned with what you
                          are building and the capital you need.
                        </p>
                      </>
                    )}

                  </aside>

                </div>


                {message ? (
                  <div className="matching-error">
                    {message}
                  </div>
                ) : null}


                <div className="matching-gateway-actions">
                  <button
                    type="button"
                    className="matching-btn secondary"
                    onClick={() => {
                      setMessage("");
                      setGoal("");
                      setUiStage(
                        UI_STAGE.EXPLORE
                      );
                    }}
                  >
                    ← Back to Explore
                  </button>

                  <button
                    type="button"
                    className="matching-btn primary"
                    disabled={
                      !canEnterApplication
                    }
                    onClick={
                      handleGatewayContinue
                    }
                  >
                    Continue →
                  </button>
                </div>

              </section>
            ) : null}


            {/* ============================================================
                SCREEN 3 — APPLICATION
                ============================================================ */}
            {uiStage === UI_STAGE.APPLICATION ? (
              <>
                <div className="matching-application-contextbar">
                  <div>
                    <span>{activeProfileTitle}</span>
                    <strong>{goalLabel}</strong>
                  </div>

                  <button
                    type="button"
                    onClick={() => {
                      setMessage("");
                      setUiStage(UI_STAGE.SETUP);
                    }}
                  >
                    Change
                  </button>
                </div>

                <section className="matching-workspace">
                  <div className="matching-card matching-form-card">
                    <div className="matching-form-head">
                      <div className="matching-eyebrow">
                        Step {step + 1} of {steps.length}
                      </div>

                      <h2>
                        {loading
                          ? "Loading reference data"
                          : loadError
                          ? "Unable to load Matching application"
                          : currentStep?.title}
                      </h2>

                      <p>
                        {loading
                          ? "Raymoch is loading the live tables used by the application."
                          : loadError
                          ? "The live reference tables could not be loaded."
                          : currentStep?.subtitle}
                      </p>

                      <div className="matching-progress">
                        <span style={{ width: `${progress}%` }} />
                      </div>
                    </div>

                    <form onSubmit={handleSubmit}>
                      <div className="matching-form-body">
                        {loading ? (
                          <div className="matching-notice">
                            Loading…
                          </div>
                        ) : null}

                        {loadError ? (
                          <div className="matching-error">
                            {loadError}
                          </div>
                        ) : null}

                        {!loading && !loadError
                          ? renderCurrentStep()
                          : null}

                        {type === "business" &&
                          step === steps.length - 1 &&
                          businessProfiles.length > 1 && (
                            <Field label="Business profile">
                              <select
                                value={selectedProfileId}
                                onChange={(event) => {
                                  const business = event.target.value;
                                  setSelectedProfileIds((current) => ({ ...current, business }));
                                  setMessage("");
                                }}
                              >
                                <option value="">Select the business submitting this application</option>
                                {businessProfiles.map((profile) => (
                                  <option key={profile.profile_id} value={profile.profile_id}>
                                    {profile.name || profile.business_name || `Business profile #${profile.profile_id}`}
                                  </option>
                                ))}
                              </select>
                            </Field>
                          )}

                        {businessDraftPending && type === "business" && step === steps.length - 1 && (
                          <div className="matching-notice" role="status">
                            Draft saved in this tab. Create your business profile, then reopen this search in the same tab to submit it.
                          </div>
                        )}

                        {message ? (
                          <div className="matching-error">
                            {message}
                          </div>
                        ) : null}
                      </div>

                      <div className="matching-form-actions">
                        <button
                          type="button"
                          className="matching-btn secondary"
                          onClick={() => {
                            setMessage("");

                            if (step === 0) {
                              setUiStage(UI_STAGE.SETUP);
                              return;
                            }

                            setStep((current) =>
                              Math.max(0, current - 1)
                            );
                          }}
                        >
                          Back
                        </button>

                        <button
                          type="submit"
                          className="matching-btn primary"
                          disabled={
                            loading ||
                            Boolean(loadError)
                          }
                        >
                          {step === steps.length - 1
                            ? "Finish application →"
                            : "Continue →"}
                        </button>
                      </div>
                    </form>
                  </div>
                </section>
              </>
            ) : null}

          </section>
        </main>
      </div>

      <Footer />
    </>
  );
}


