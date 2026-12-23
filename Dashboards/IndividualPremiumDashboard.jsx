
import { useState } from "react";

import Header from "../components/Header";
import Footer from "../components/Footer";
import "../styles/headerFooter.css";

/* =========================================================
   01. DESIGN CONTROLLER
   ========================================================= */

const BRAND = {
  colors: {
    espresso: "#3D2619",
    brown: "#5B3825",
    amber: "#E6AF64",
    honey: "#EBBF60",
    oat: "#F2E1C6",
    surface: "#F6F1E8",
    surfaceAlt: "#EFE9DF",
    surfaceSoft: "#FBF8F2",
    white: "#FFFFFF",
    text: "#30251E",
    muted: "#796D60",
    border: "rgba(110,98,88,0.16)",
    green: "#54796C",
    greenDeep: "#35483F",
    danger: "#A34F43",
  },

  typography: {
    body: '"Inter", "Segoe UI", sans-serif',
    heading: '"Merriweather", Georgia, serif',
  },

  layout: {
    maxWidth: 1440,
    sidebarWidth: 252,
    gap: 24,
    radius: 18,
    padding: 24,
    topSpacing: 28,
  },
};

/* =========================================================
   02. DASHBOARD NAVIGATION
   ========================================================= */

const NAVIGATION = [

{
    title: "Account management",
    items: [
      ["profile", "Personal profile", "user"],
      ["membership", "Membership", "layers"],
      ["billing", "Billing & payments", "card"],
      ["security", "Security & privacy", "shield"],
      ["preferences", "Preferences", "sliders"],
    ],
  },
  {
    title: "Workspace",
    items: [
      ["overview", "Overview", "grid"],
      ["businesses", "Saved businesses", "bookmark"],
      ["research", "Saved research", "book"],
      ["activity", "Recent activity", "clock"],
    ],
  },
  
  {
    title: "Expand your account",
    items: [
      ["investor", "Individual Investor", "chart"],
    ["founder", "Pitch your idea", "sprout"],
    ],
  },
];

/* =========================================================
   03. DEVELOPMENT PREVIEW DATA

   Used exclusively when preview={true}.
   Production information comes from existing services.
   ========================================================= */

const PREVIEW_DATA = {
  usage: { unlimited: true },

  profile: {
    firstName: "Alex",
    lastName: "Morgan",
    displayName: "Alex Morgan",
    email: "alex@example.com",
    phone: "",
    country: "",
    city: "",
    occupation: "",
    organization: "",
    biography: "",
  },

  membership: {
    plan: "member",
    status: "Active",
    priceLabel: "$9.00",
    renewalLabel: "January 7, 2027",
  },

  plans: [
    {
      id: "free",
      name: "Individual Free",
      priceLabel: "$0",
      benefits: [
        "Personal workspace",
        "Business discovery",
        "Basic market intelligence",
        "Saved businesses",
      ],
    },
    {
      id: "member",
      name: "Individual Membership",
      priceLabel: "$9",
      benefits: [
        "Expanded market intelligence",
        "Premium research access",
        "Expanded AI access",
        "Personal collections",
      ],
    },
  ],

  billing: {
    balanceLabel: "$0.00",
    paymentMethods: [],
    invoices: [],
  },

  businesses: [
    {
      id: "preview-1",
      title: "Sample agricultural enterprise",
      subtitle: "Agriculture · Kenya",
    },
    {
      id: "preview-2",
      title: "Sample technology enterprise",
      subtitle: "Technology · Rwanda",
    },
  ],

  research: [
    {
      id: "preview-3",
      title: "East African Market Outlook",
      subtitle: "Market intelligence",
    },
  ],

  activity: [
    {
      id: "preview-4",
      title: "Explored market intelligence",
      subtitle: "Sample activity",
    },
  ],

  preferences: {
    language: "English",
    currency: "USD",
    countries: "",
    sectors: "",
    marketUpdates: true,
    businessUpdates: true,
    marketing: false,
    personalization: false,
  },

  roles: {
    investor: "not_started",
    founder: "not_started",
  },
};

/* =========================================================
   04. ICON SYSTEM

   Native SVG icons.
   No additional icon library required.
   ========================================================= */

const ICONS = {
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  bookmark: "M6 3h12v18l-6-4-6 4z",
  book: "M12 5v16M3 4h5l4 2 4-2h5v15h-5l-4 2-4-2H3z",
  clock: "M12 7v5l3 2M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18",
  user: "M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8M4 21v-2a8 8 0 0 1 16 0v2",
  layers: "m3 7 9-4 9 4-9 4-9-4m0 5 9 4 9-4m-18 5 9 4 9-4",
  card: "M3 5h18v14H3zM3 9h18M6 15h4",
  shield: "M12 2 3 6v6c0 5 9 10 9 10s9-5 9-10V6z m-4 10 3 3 5-6",
  sliders: "M4 6h16M4 12h16M4 18h16M8 3v6m8 0v6m-5 0v6",
  chart: "M3 3v18h18M6 15l5-5 4 3 6-8m-5 0h5v5",
  sprout: "M12 21v-9M12 14C4 14 3 8 3 5c6 0 9 3 9 9M12 12c0-6 4-9 9-9 0 6-3 9-9 9",
  spark: "m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  check: "m5 12 4 4L19 6",
  menu: "M4 6h16M4 12h16M4 18h16",
};

function Icon({ name, size = 19 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      style={{ flexShrink: 0 }}
    >
      <path d={ICONS[name] || ICONS.arrow} />
    </svg>
  );
}

/* =========================================================
   05. MAIN DASHBOARD
   ========================================================= */

export default function IndividualPremiumDashboard({
  account = null,
  actions = {},
  preview = false,
  onSignIn,
}) {
  const [page, setPage] = useState("overview");
  const [demo, setDemo] = useState(PREVIEW_DATA);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [mobileMenu, setMobileMenu] = useState(false);

  const data = preview ? demo : account;
  const isMember = data?.membership?.plan === "member";
  const S = makeStyles(BRAND);

  const title = NAVIGATION
    .flatMap((group) => group.items)
    .find(([id]) => id === page)?.[1];

  function navigate(destination) {
    setPage(destination);
    setNotice("");
    setMobileMenu(false);
  }

  /* -------------------------------------------------------
     Service integration controller.

     No invented endpoints.
     No direct privilege or payment-status updates.
     ------------------------------------------------------- */

  async function execute(action, payload) {
    if (busy) return;

    setNotice("");

    if (preview) {
      if (action === "updateProfile") {
        setDemo((current) => ({
          ...current,
          profile: {
            ...current.profile,
            ...payload,
          },
        }));
      }

      if (action === "updatePreferences") {
        setDemo((current) => ({
          ...current,
          preferences: payload,
        }));
      }

      if (action === "removeSaved") {
        setDemo((current) => ({
          ...current,
          [payload.kind]: current[payload.kind].filter(
            (item) => item.id !== payload.id
          ),
        }));
      }

      setNotice(
        "Preview only. No live account or payment changes."
      );
      return;
    }

    if (typeof actions[action] !== "function") {
      setNotice("This service is not connected.");
      return;
    }

    setBusy(true);

    try {
      await actions[action](payload);
      setNotice("Request completed.");
    } catch {
      setNotice(
        "Unable to complete this request. Please try again."
      );
    } finally {
      setBusy(false);
    }
  }

  const controls = {
    S,
    data,
    isMember,
    navigate,
    execute,
    busy,
    preview,
    actions,
  };

  return (
    <div style={S.page}>
      <Header />

      <main
        className="raymoch-dashboard"
        style={S.main}
      >
        <DashboardLayoutRules />

        {!data ? (
          <Panel S={S} title="My dashboard">
            <p style={S.muted}>
              Sign in to access your personal workspace.
            </p>

            {onSignIn && (
              <Button S={S} primary onClick={onSignIn}>
                Sign in
              </Button>
            )}
          </Panel>
        ) : (
          <>
            <button
              type="button"
              className="rd-mobile-menu"
              style={S.mobileMenu}
              aria-expanded={mobileMenu}
              onClick={() => setMobileMenu(!mobileMenu)}
            >
              <Icon name="menu" />
              Dashboard navigation
            </button>

            <div
              className="rd-layout"
              style={S.layout}
            >
              <DashboardSidebar
                {...controls}
                page={page}
                mobileMenu={mobileMenu}
              />

              <section style={S.content}>
                <div style={S.pageHeading}>
                  <div>
                    <div style={S.eyebrow}>
                      Dashboard / {title}
                    </div>

                    <h1 style={S.h1}>
                      {page === "overview"
                        ? "Your workspace."
                        : title}
                    </h1>
                  </div>

                  <div style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: 14 }}>
                    {preview && <span style={S.pill}>Design preview</span>}
                    {page === "overview" && <ProfileAccessClock {...controls} />}
                  </div>
                </div>

                {notice && (
                  <div role="status" style={S.notice}>
                    {notice}
                  </div>
                )}

                {page === "overview" && (
                  <Overview {...controls} />
                )}

                {page === "businesses" && (
                  <Collections
                    {...controls}
                    kind="businesses"
                    title="Saved businesses"
                  />
                )}

                {page === "research" && (
                  <Collections
                    {...controls}
                    kind="research"
                    title="Saved research"
                  />
                )}

                {page === "activity" && (
                  <Collections
                    {...controls}
                    kind="activity"
                    title="Recent activity"
                  />
                )}

                {page === "profile" && (
                  <PersonalProfile {...controls} />
                )}

                {page === "membership" && (
                  <Membership {...controls} />
                )}

                {page === "billing" && (
                  <Billing {...controls} />
                )}

                {page === "security" && (
                  <SecurityPrivacy {...controls} />
                )}

                {page === "preferences" && (
                  <Preferences {...controls} />
                )}

                {page === "investor" && (
                  <AccountExpansion
                    {...controls}
                    kind="investor"
                  />
                )}

                {page === "founder" && isMember && (
                  <AccountExpansion
                    {...controls}
                    kind="founder"
                  />
                )}
              </section>
            </div>
          </>
        )}
      </main>
        {data && (
            <button
                type="button"
                aria-label="Open Raymoch AI"
                title="Raymoch AI"
                disabled={
                busy ||
                (!preview &&
                    typeof actions.openAssistant !== "function")
                }
                onClick={() => execute("openAssistant")}
                style={{
                position: "fixed",
                bottom: "28px",
                right: "28px",
                width: "60px",
                height: "60px",
                borderRadius: "50%",
                background: "linear-gradient(145deg, #5B3825, #1B110D)",
                color: "#EBBF60",
                border: "1px solid rgba(235,191,96,0.45)",
                boxShadow: "0 8px 28px rgba(61,38,25,0.25)",
                display: "grid",
                placeItems: "center",
                cursor: "pointer",
                zIndex: 1000,
                }}
            >
                <Icon name="spark" size={28} />
            </button>
            )}

      <Footer />
    </div>
  );
}

/* =========================================================
   06. SIDEBAR
   ========================================================= */

function DashboardSidebar({
  S,
  data,
  page,
  isMember,
  navigate,
  mobileMenu,
}) {
  return (
    <aside
      className={`rd-sidebar ${mobileMenu ? "rd-open" : ""}`}
      style={S.sidebar}
    >
      <div style={S.identity}>
        <div style={S.avatar}>
          <Icon name="user" size={25} />
        </div>

        <div>
          <strong>
            {data.profile?.displayName ||
              data.profile?.firstName ||
              "My account"}
          </strong>

          <div style={S.smallMuted}>
            {isMember
              ? "Individual Member"
              : data.membership?.plan === "free"
              ? "Individual Free"
              : "Individual"}
          </div>
        </div>
      </div>

      <nav aria-label="Dashboard sections">
        {NAVIGATION.map((group) => (
          <div key={group.title} style={S.navGroup}>
            <div style={S.navLabel}>
              {group.title}
            </div>

            {group.items.filter(([id]) => id !== "founder" || isMember).map(([id, label, icon]) => (
              <button
                key={id}
                type="button"
                aria-current={
                  page === id ? "page" : undefined
                }
                style={{
                  ...S.navButton,
                  ...(page === id ? S.navActive : {}),
                }}
                onClick={() => navigate(id)}
              >
                <Icon name={icon} />
                <span style={{ flex: 1 }}>
                  {label}
                </span>

                {page === id && (
                  <span style={S.activeIndicator} />
                )}
              </button>
            ))}
          </div>
        ))}
      </nav>

    </aside>
  );
}

/* =========================================================
   07. OVERVIEW
   ========================================================= */

function ProfileAccessClock({ S, data, navigate }) {
  const usage = data.usage;
  const unlimited = usage?.unlimited === true;
  const allowance = usage?.allowance;
  const validAllowance = Number.isInteger(allowance) && allowance >= 0;
  const remaining = Number.isInteger(usage?.remaining)
    ? usage.remaining
    : validAllowance && Number.isInteger(usage?.used) && usage.used >= 0
      ? Math.max(0, allowance - usage.used)
      : null;
  const known = validAllowance && Number.isInteger(remaining)
    && remaining >= 0 && remaining <= allowance;
  const exhausted = !unlimited && known && remaining === 0;
  const label = unlimited ? "Unlimited access" : known
    ? `${remaining} profiles remaining` : "Allowance unavailable";
  const ticks = validAllowance && allowance > 0 ? Math.min(allowance, 25) : 25;
  const lit = unlimited ? ticks : known && allowance > 0 ? Math.round(ticks * remaining / allowance) : 0;
  return (
    <button type="button" style={S.accessClock} onClick={() => navigate("membership")}
      aria-label={`Business profile access: ${label}. View membership.`}>
      <svg width="66" height="66" viewBox="0 0 80 80" aria-hidden="true" style={{ flexShrink: 0 }}>
        <circle cx="40" cy="40" r="35" fill="#F9F4EB" stroke="#DED2BF" />
        {Array.from({ length: ticks }, (_, i) => {
          const angle = (i * 360 / ticks - 90) * Math.PI / 180;
          return <line key={i} x1={40 + 28 * Math.cos(angle)} y1={40 + 28 * Math.sin(angle)}
            x2={40 + 33 * Math.cos(angle)} y2={40 + 33 * Math.sin(angle)}
            stroke={i < lit ? "#9C7950" : "#DDD2C2"} strokeWidth="2.4" strokeLinecap="round" />;
        })}
        <text x="40" y="43" textAnchor="middle" fontSize="23" fontWeight="600" fill="#3D2619">
          {unlimited ? "∞" : known ? remaining : "—"}
        </text>
        <text x="40" y="55" textAnchor="middle" fontSize="8" fill="#796D60">
          {unlimited ? "ACCESS" : known ? `OF ${allowance}` : "ACCESS"}
        </text>
      </svg>
      <span style={{ display: "grid", gap: 3, textAlign: "left" }}>
        <span style={S.smallMuted}>Profile access</span>
        <strong role="status" style={{ fontSize: 12, color: exhausted ? BRAND.colors.danger : BRAND.colors.brown }}>{label}</strong>
        {exhausted && <span style={{ fontSize: 12, textDecoration: "underline" }}>Upgrade membership →</span>}
      </span>
    </button>
  );
}

function Overview(props) {
  const { S, data, navigate, isMember, preview } = props;
  const membership = data.membership || {};
  const investorStatus = data.roles?.investor;
  const investorStarted = Boolean(investorStatus && investorStatus !== "not_started");
  const founderStatus = data.roles?.founder;
  const founderStarted = Boolean(founderStatus && founderStatus !== "not_started");
  const facts = [
    ["Account type", "Individual"],
    ["Membership", isMember ? "Individual Membership" : membership.plan === "free" ? "Free" : "Unavailable"],
    ["Membership status", membership.status || "Unavailable"],
    ["Outstanding balance", data.billing?.balanceLabel ?? "Unavailable"],
    ...(isMember ? [["Membership cost", membership.priceLabel ?? "Unavailable"], ["Next renewal", membership.renewalLabel ?? "Unavailable"]] : []),
  ];
  return (
    <div style={{ ...S.stack, gap: 36, paddingBottom: 48 }}>
      {/* Personal workspace banner */}

      <div style={S.hero}>
        <Wave S={S} />

        <div style={S.heroContent}>
          <div style={S.heroLabel}>
            YOUR RAYMOCH EXPERIENCE
          </div>

          <h2 style={S.heroTitle}>
            Welcome
            {data.profile?.firstName
              ? `, ${data.profile.firstName}`
              : ""}
            .
          </h2>

          <p style={S.heroText}>
            Your discoveries, interests and account,
            all in one place.
          </p>
        </div>
      </div>

      <section aria-label="Account at a glance" style={S.overviewSection}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
          <h2 style={S.sectionTitle}>Account at a glance</h2>
          {isMember && <Button S={S} onClick={() => navigate("membership")}>Manage membership</Button>}
        </div>
        <dl className="rd-two" style={{ ...S.twoColumns, margin: 0, gap: "18px 32px" }}>
          {facts.map(([label, value]) => (
            <div key={label} style={S.overviewFact}>
              <dt style={S.smallMuted}>{label}</dt>
              <dd style={{ margin: "5px 0 0", color: BRAND.colors.espresso, fontWeight: 600 }}>{value}</dd>
            </div>
          ))}
        </dl>
      </section>
      <section style={S.overviewSection} aria-label="Expand your Raymoch experience">
        <h2 style={S.sectionTitle}>Expand your Raymoch experience.</h2>
        <div className="rd-two" style={{ ...S.twoColumns, gap: 22 }}>
          {!isMember && (
          <button type="button" style={{ ...S.overviewPromo, background: "linear-gradient(135deg,#E7D4B5,#F0E2CB)", color: BRAND.colors.espresso }} onClick={() => navigate("membership")}>
            <Icon name={isMember ? "check" : "layers"} size={28} />
            <h3 style={S.promoTitle}>{isMember ? "Your membership." : "Beyond the basics."}</h3>
            <p style={S.promoText}>{isMember ? "Review your membership benefits and renewal details." : "Expand your access to business profiles, research and intelligence with Individual Membership."}</p>
            <span style={S.promoLink}>{isMember ? "Manage membership" : "Explore membership"} ↗</span>
          </button>
          )}
          <button type="button" style={{ ...S.overviewPromo, ...S.investorCard }} onClick={() => navigate("investor")}>
            <Icon name="chart" size={28} />
            <h3 style={S.promoTitle}>{investorStarted ? "Your investor account." : "Become an investor."}</h3>
            <p style={S.promoText}>{investorStarted ? `Review your investor account or application. Status: ${String(investorStatus).replace(/_/g, " ")}.` : "Open an Individual Investor account and explore eligible investment opportunities."}</p>
            <span style={S.promoLink}>{investorStarted ? "Review investor account" : "Explore investor account"} ↗</span>
          </button>
          {isMember && (
            <button type="button" style={{ ...S.overviewPromo, background: "linear-gradient(135deg,#E7D4B5,#F0E2CB)", color: BRAND.colors.espresso }} onClick={() => navigate("founder")}>
              <Icon name="sprout" size={28} />
              <h3 style={S.promoTitle}>{founderStarted ? "Your venture profile." : "Pitch your idea."}</h3>
              <p style={S.promoText}>{founderStarted ? `Review your venture application. Status: ${String(founderStatus).replace(/_/g, " ")}.` : "Present your idea, create a venture profile and explore eligible capital-seeking opportunities."}</p>
              <span style={S.promoLink}>{founderStarted ? "Review venture profile" : "Explore Founder onboarding"} ↗</span>
            </button>
          )}
        </div>
      </section>
      {/* First-party promotions; separate account onboarding. */}
      <section aria-label="Raymoch for business" style={S.businessBanner}>
        <div style={{ flex: "1 1 280px", minWidth: 0 }}>
          <div style={S.eyebrow}>Raymoch for business</div>
          <h2 style={S.businessBannerTitle}>Your business deserves its own space.</h2>
          <p style={{ ...S.muted, maxWidth: 540, margin: "0 0 20px" }}>
            Own or operate a business? Establish a separate Business Account,
            build its presence and connect with relevant opportunities.
          </p>
          <ServiceButton {...props} primary action="openBusiness">
            Open a Business Account ↗
          </ServiceButton>
        </div>
        <svg viewBox="0 0 160 165" width="160" height="165" aria-hidden="true" style={{ flex: "0 1 160px", maxWidth: "100%" }}>
          <circle cx="117" cy="27" r="24" fill="#E7C99B" opacity=".4" />
          {[0,1,2,3].map(i => (
            <g key={i}>
              <path d={`M${20+i*22} 148 V${65-i*15} L${43+i*22} ${48-i*15} L${62+i*22} ${65-i*15} V148 Z`} fill={["#E6D5BC","#D8C1A0","#C4A47D","#A88760"][i]} stroke="#A58B71" strokeWidth=".7" />
              {[0,1,2].map(j => <rect key={j} x={29+i*22} y={77-i*15+j*18} width="7" height="9" rx="1" fill="#F6F1E8" opacity=".65" />)}
            </g>
          ))}
          <path d="M6 148H156" stroke="#89735C" strokeWidth=".8" />
        </svg>
      </section>
      <ServicePromotions {...props} />
      {/* Reserved advertising surface; no fabricated live sponsor or campaign. */}
      {preview && !isMember && (
        <section aria-label="Advertising placement preview" style={S.overviewSection}>
          <div style={S.eyebrow}>Sponsored placement · preview</div>
          <div style={S.sponsorPlacement}>
            <div style={{ flex: "1 1 200px" }}>
              <div style={S.smallMuted}>PARTNER SPOTLIGHT</div>
              <h3 style={{ ...S.sectionTitle, margin: "8px 0" }}>Connecting ambition with opportunity.</h3>
              <p style={{ ...S.muted, margin: 0 }}>Reserved advertising placement.</p>
            </div>
            <svg width="90" height="90" viewBox="0 0 100 100" aria-hidden="true">
              {Array.from({ length: 7 }, (_, i) => <ellipse key={i} cx="50" cy="50" rx={18+i*4} ry={35-i*3} transform={`rotate(${i*22} 50 50)`} stroke="#A7865A" strokeWidth=".8" fill="none" />)}
            </svg>
          </div>
        </section>
      )}
    </div>
  );
}

/* First-party service carousel. Manual navigation avoids distracting motion. */
function ServicePromotions(props) {
  const { S, data, preview } = props;
  const [index, setIndex] = useState(0);
  const samples = [
    { id: "research", category: "Raymoch research", title: "Knowledge worth exploring.", description: "Discover specialized economic research and intelligence services.", icon: "book", label: "Explore research", action: "openResearch" },
    { id: "intelligence", category: "Raymoch intelligence", title: "See the bigger picture.", description: "Explore market and policy intelligence across African economies.", icon: "chart", label: "Explore intelligence", action: "openIntelligence" },
    { id: "assistant", category: "Raymoch AI", title: "Make information work for you.", description: "Explore the personal intelligence assistant and its capabilities.", icon: "spark", label: "Open assistant", action: "openAssistant" },
  ];
  // Production campaigns are supplied by the account/service layer.
  const items = (preview ? samples : Array.isArray(data.servicePromotions) ? data.servicePromotions : [])
    .filter(item => item && item.id && item.title && item.description);
  if (!items.length) return null;
  const active = index % items.length;
  const item = items[active];
  return (
    <section aria-label="Raymoch service promotions" style={S.overviewSection}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <h2 style={S.sectionTitle}>More from Raymoch</h2>
        {items.length > 1 && <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <button type="button" aria-label="Previous promotion" style={S.promotionNav} onClick={() => setIndex((active + items.length - 1) % items.length)}>‹</button>
          <span style={S.smallMuted}>{active + 1} / {items.length}</span>
          <button type="button" aria-label="Next promotion" style={S.promotionNav} onClick={() => setIndex((active + 1) % items.length)}>›</button>
        </div>}
      </div>
      <div aria-live="polite" style={{ ...S.servicePromotion, background: ["#EAE3D8", "#E1E6DC", "#EFE2CC"][active % 3] }}>
        <Icon name={item.icon || "spark"} size={28} />
        <div style={{ flex: "1 1 230px", minWidth: 0 }}>
          <div style={S.eyebrow}>{item.category || "Raymoch services"}</div>
          <h3 style={{ ...S.sectionTitle, margin: "8px 0" }}>{item.title}</h3>
          <p style={{ ...S.muted, margin: 0 }}>{item.description}</p>
        </div>
        {item.action && <ServiceButton {...props} action={item.action}>{item.label || "Explore service"} ↗</ServiceButton>}
      </div>
    </section>
  );
}

/* =========================================================
   08. PERSONAL PROFILE
   ========================================================= */

const PROFILE_FIELDS = [
  ["firstName", "First name"],
  ["lastName", "Last name"],
  ["displayName", "Display name"],
  ["country", "Country of residence"],
  ["city", "City"],
  ["occupation", "Occupation"],
  ["organization", "Organization"],
  ["biography", "About me", "textarea"],
];

function PersonalProfile(props) {
  const { S, data, execute, actions, preview, busy } =
    props;

  return (
    <div style={S.stack}>
      <Panel S={S} title="Profile photograph">
        <div style={S.identity}>
          <div style={S.largeAvatar}>
            <Icon name="user" size={38} />
          </div>

          <div style={S.actions}>
            <ServiceButton
              {...props}
              action="updatePhoto"
            >
              Update photo
            </ServiceButton>

            <ServiceButton
              {...props}
              action="removePhoto"
            >
              Remove
            </ServiceButton>
          </div>
        </div>
      </Panel>

      <Panel S={S} title="Personal information">
        <p style={S.muted}>
          Manage your personal profile and professional
          information.
        </p>

        <EditableForm
          key={JSON.stringify(data.profile)}
          S={S}
          values={data.profile || {}}
          fields={PROFILE_FIELDS}
          disabled={!preview && !actions.updateProfile}
          busy={busy}
          onSave={(draft) =>
            execute(
              "updateProfile",
              Object.fromEntries(
                PROFILE_FIELDS.map(([key]) => [
                  key,
                  draft[key] ?? "",
                ])
              )
            )
          }
        />
      </Panel>

      <Panel S={S} title="Contact information">
        <ServiceRow
          {...props}
          label="Email address"
          description={
            data.profile?.email || "Not provided"
          }
          action="changeEmail"
          buttonLabel="Change email"
        />

        <ServiceRow
          {...props}
          label="Phone number"
          description={
            data.profile?.phone || "Not provided"
          }
          action="changePhone"
          buttonLabel="Change phone"
        />

        <p style={S.smallMuted}>
          Changes to verified contact information
          require the applicable confirmation process.
        </p>
      </Panel>

      <Panel S={S} title="Identity information">
        <p style={S.muted}>
          Manage changes to verified personal information
          through the authorized account process.
        </p>

        <ServiceButton
          {...props}
          action="updateIdentity"
        >
          Review identity information
        </ServiceButton>
      </Panel>
    </div>
  );
}

/* =========================================================
   09. MEMBERSHIP MANAGEMENT

   Individual Free and Individual Membership.
   ========================================================= */

function Membership(props) {
  const { S, data, isMember } = props;
  const membership = data.membership || {};

  return (
    <div style={S.stack}>
      <div style={S.hero}>
        <Wave S={S} />

        <div style={S.heroContent}>
          <div style={S.heroLabel}>CURRENT PLAN</div>

          <h2 style={S.heroTitle}>
            {isMember
              ? "Individual Membership"
              : membership.plan === "free"
              ? "Individual Free"
              : "Membership"}
          </h2>

          <div style={S.heroText}>
            {membership.priceLabel || "Price unavailable"}
          </div>

          <p style={S.heroText}>
            Status: {membership.status || "Unavailable"}
          </p>

          {membership.renewalLabel && (
            <p style={S.heroText}>
              Renewal: {membership.renewalLabel}
            </p>
          )}
        </div>
      </div>

      <div className="rd-two" style={S.twoColumns}>
        {(data.plans || []).map((plan) => (
          <div
            key={plan.id}
            style={{
              ...S.planCard,
              background:
                plan.id === "member"
                  ? BRAND.colors.oat
                  : BRAND.colors.white,
            }}
          >
            <div style={S.eyebrow}>
              INDIVIDUAL ACCOUNT
            </div>

            <h2 style={S.sectionTitle}>
              {plan.name}
            </h2>

            <div style={S.planPrice}>
              {plan.priceLabel}
            </div>

            <div style={S.smallMuted}>
              {plan.billingPeriodLabel || (
                props.preview ? "Per month" : ""
              )}
            </div>

            <div style={S.divider} />

            {(plan.benefits || []).map((benefit) => (
              <div key={benefit} style={S.benefit}>
                <Icon name="check" size={17} />
                <span>{benefit}</span>
              </div>
            ))}

            {membership.plan === plan.id ? (
              <div style={S.currentPlan}>
                Current plan
              </div>
            ) : (
              <ServiceButton
                {...props}
                primary
                action="changePlan"
                payload={{ planId: plan.id }}
              >
                {plan.id === "free"
                  ? "Review downgrade"
                  : "Upgrade membership"}
              </ServiceButton>
            )}
          </div>
        ))}
      </div>

      {!data.plans?.length && (
        <Panel S={S} title="Available membership plans">
          <p style={S.muted}>
            Membership options are not available.
          </p>
        </Panel>
      )}

      <Panel S={S} title="Manage membership">
        <ServiceRow
          {...props}
          label="Subscription details"
          description="Review your membership and renewal."
          action="manageSubscription"
        />

        {isMember && (
          <ServiceRow
            {...props}
            label="Cancel membership"
            description="Review cancellation terms and access."
            action="cancelSubscription"
            buttonLabel="Review cancellation"
          />
        )}
      </Panel>
    </div>
  );
}

/* =========================================================
   10. BILLING AND PAYMENTS
   ========================================================= */

function Billing(props) {
  const { S, data } = props;
  const billing = data.billing || {};

  const billingOptions = [
    [
      "Payment methods",
      "Add, update or remove payment methods.",
      "managePaymentMethods",
    ],
    [
      "Billing address",
      "Manage your billing information.",
      "updateBillingAddress",
    ],
    [
      "Promotional codes",
      "Apply eligible membership offers.",
      "applyPromoCode",
    ],
    [
      "Payment history",
      "Review completed and pending payments.",
      "viewPaymentHistory",
    ],
  ];

  return (
    <div style={S.stack}>
      <div style={S.billingSummary}>
        <div>
          <div style={S.eyebrow}>
            BILLING OVERVIEW
          </div>

          <div style={S.planPrice}>
            {billing.balanceLabel || "Unavailable"}
          </div>

          <p style={S.muted}>Current balance due</p>
        </div>

        <Icon name="card" size={42} />
      </div>

      <Panel S={S} title="Payment management">
        {billingOptions.map(
          ([label, description, action]) => (
            <ServiceRow
              key={action}
              {...props}
              label={label}
              description={description}
              action={action}
            />
          )
        )}
      </Panel>

      <Panel S={S} title="Invoices & receipts">
        {!billing.invoices?.length && (
          <p style={S.muted}>
            No invoices available.
          </p>
        )}

        {(billing.invoices || []).map((invoice) => (
          <ServiceRow
            key={invoice.id}
            {...props}
            label={invoice.label}
            description={invoice.dateLabel}
            action="downloadInvoice"
            payload={{ id: invoice.id }}
            buttonLabel="Download"
          />
        ))}
      </Panel>
    </div>
  );
}

/* =========================================================
   11. SECURITY AND PRIVACY
   ========================================================= */

function SecurityPrivacy(props) {
  const { S } = props;

  const securityOptions = [
    [
      "Password",
      "Update your account password.",
      "changePassword",
    ],
    [
      "Two-factor authentication",
      "Manage additional account protection.",
      "manageMfa",
    ],
    [
      "Active sessions",
      "Review signed-in devices and sessions.",
      "manageSessions",
    ],
  ];

  const privacyOptions = [
    [
      "Privacy and visibility",
      "Manage visibility of your personal information.",
      "managePrivacy",
    ],
    [
      "Your personal data",
      "Request an export of your information.",
      "exportData",
    ],
  ];

  return (
    <div style={S.stack}>
      <Panel S={S} title="Account security">
        {securityOptions.map(
          ([label, description, action]) => (
            <ServiceRow
              key={action}
              {...props}
              label={label}
              description={description}
              action={action}
            />
          )
        )}
      </Panel>

      <Panel S={S} title="Privacy controls">
        {privacyOptions.map(
          ([label, description, action]) => (
            <ServiceRow
              key={action}
              {...props}
              label={label}
              description={description}
              action={action}
            />
          )
        )}
      </Panel>

      <div style={S.dangerPanel}>
        <h2 style={S.sectionTitle}>
          Account closure
        </h2>

        <p style={S.muted}>
          Review the implications of permanently
          closing your Raymoch account.
        </p>

        <ServiceButton
          {...props}
          action="closeAccount"
        >
          Review account closure
        </ServiceButton>
      </div>
    </div>
  );
}

/* =========================================================
   12. PREFERENCES
   ========================================================= */

function Preferences(props) {
  const { S, data, execute, actions, preview, busy } =
    props;

  const fields = [
    ["language", "Preferred language"],
    ["currency", "Preferred currency"],
    ["countries", "Countries of interest"],
    ["sectors", "Sectors of interest"],
    [
      "marketUpdates",
      "Market intelligence updates",
      "checkbox",
    ],
    [
      "businessUpdates",
      "Business updates",
      "checkbox",
    ],
    [
      "marketing",
      "Marketing communications",
      "checkbox",
    ],
    [
      "personalization",
      "Personalized recommendations",
      "checkbox",
    ],
  ];

  return (
    <Panel S={S} title="Personal preferences">
      <p style={S.muted}>
        Customize your Raymoch experience.
      </p>

      <EditableForm
        key={JSON.stringify(data.preferences)}
        S={S}
        values={data.preferences || {}}
        fields={fields}
        disabled={
          !preview && !actions.updatePreferences
        }
        busy={busy}
        onSave={(draft) =>
          execute("updatePreferences", draft)
        }
      />
    </Panel>
  );
}

/* =========================================================
   13. SAVED INFORMATION AND ACTIVITY
   ========================================================= */

function Collections(props) {
  const { S, data, kind, title } = props;
  const [query, setQuery] = useState("");

  const items = Array.isArray(data[kind])
    ? data[kind]
    : [];

  const filtered = items.filter((item) =>
    `${item.title} ${item.subtitle || ""}`
      .toLowerCase()
      .includes(query.toLowerCase())
  );

  return (
    <Panel
      S={S}
      title={title}
      extra={
        <span style={S.pill}>
          {items.length} items
        </span>
      }
    >
      <input
        style={S.input}
        type="search"
        aria-label={`Search ${title}`}
        placeholder={`Search ${title.toLowerCase()}...`}
        value={query}
        onChange={(event) =>
          setQuery(event.target.value)
        }
      />

      {!Array.isArray(data[kind]) ? (
        <p style={S.muted}>
          Information is not available.
        </p>
      ) : !filtered.length ? (
        <div style={S.emptyState}>
          <Icon name="bookmark" size={36} />

          <h3>
            {query
              ? "No matching results"
              : "Nothing here yet."}
          </h3>

          <p style={S.muted}>
            {query
              ? "Try another search."
              : "Your personal collection will appear here."}
          </p>
        </div>
      ) : (
        filtered.map((item) => (
          <div style={S.listItem} key={item.id}>
            <div style={S.symbol}>
              <Icon
                name={
                  kind === "activity"
                    ? "clock"
                    : kind === "research"
                    ? "book"
                    : "bookmark"
                }
              />
            </div>

            <div style={{ flex: 1 }}>
              <strong>{item.title}</strong>
              <div style={S.smallMuted}>
                {item.subtitle}
              </div>
            </div>

            {kind !== "activity" && (
              <div style={S.actions}>
                <ServiceButton
                  {...props}
                  action="openSaved"
                  payload={{ kind, id: item.id }}
                >
                  Open
                </ServiceButton>

                <ServiceButton
                  {...props}
                  action="removeSaved"
                  payload={{ kind, id: item.id }}
                >
                  Remove
                </ServiceButton>
              </div>
            )}
          </div>
        ))
      )}
    </Panel>
  );
}

/* =========================================================
   14. INVESTOR AND FOUNDER ACCOUNT EXPANSION
   ========================================================= */

function AccountExpansion(props) {
  const { S, data, kind } = props;
  const investor = kind === "investor";

  return (
    <div style={S.stack}>
      <div
        style={{
          ...S.expansionCard,
          ...(investor
            ? S.investorCard
            : S.founderCard),
          padding: 36,
        }}
      >
        <Icon
          name={investor ? "chart" : "sprout"}
          size={38}
        />

        <h2 style={{ fontSize: 30 }}>
          {investor
            ? "Expand into investing."
            : "Give your idea a direction."}
        </h2>

        <p>
          {investor
            ? "Establish an Individual Investor account and explore eligible investment-related features."
            : "Present your venture and explore capital-seeking opportunities."}
        </p>
      </div>

      <Panel S={S} title="Account application">
        <p style={S.muted}>
          Application status:{" "}
          {String(
            data.roles?.[kind] || "Unavailable"
          ).replace(/_/g, " ")}
        </p>

        {[
          "Review account requirements",
          "Complete additional profile information",
          "Submit the required information",
          "Receive authorized account access",
        ].map((step, index) => (
          <div key={step} style={S.listItem}>
            <div style={S.symbol}>
              {index + 1}
            </div>

            <span>{step}</span>
          </div>
        ))}

        <p style={S.muted}>
          Your existing Individual account remains
          intact throughout this process.
        </p>

        <ServiceButton
          {...props}
          primary
          action={
            investor
              ? "openInvestor"
              : "openFounder"
          }
        >
          Continue to onboarding →
        </ServiceButton>
      </Panel>
    </div>
  );
}

/* =========================================================
   15. REUSABLE COMPONENTS
   ========================================================= */

function Panel({ S, title, children, extra }) {
  return (
    <section style={S.panel}>
      <div style={S.panelHeading}>
        <h2 style={S.sectionTitle}>{title}</h2>
        {extra}
      </div>

      {children}
    </section>
  );
}

function Button({
  S,
  children,
  onClick,
  primary = false,
  disabled = false,
  type = "button",
}) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      style={{
        ...S.button,
        ...(primary ? S.primaryButton : {}),
        ...(disabled ? S.disabledButton : {}),
      }}
    >
      {children}
    </button>
  );
}

function ServiceButton({
  S,
  actions,
  preview,
  execute,
  busy,
  action,
  payload,
  children,
  primary,
}) {
  return (
    <Button
      S={S}
      primary={primary}
      disabled={
        busy ||
        (!preview &&
          typeof actions[action] !== "function")
      }
      onClick={() => execute(action, payload)}
    >
      {children}
    </Button>
  );
}

function ManagementRow({
  S,
  icon,
  label,
  value,
  onClick,
}) {
  return (
    <button
      type="button"
      style={S.managementRow}
      onClick={onClick}
    >
      <Icon name={icon} />

      <span style={{ flex: 1 }}>
        {label}
      </span>

      <small style={S.smallMuted}>
        {value}
      </small>

      <Icon name="arrow" size={15} />
    </button>
  );
}

function ServiceRow({
  S,
  label,
  description,
  buttonLabel = "Manage",
  ...props
}) {
  return (
    <div style={S.listItem}>
      <div style={{ flex: 1 }}>
        <strong>{label}</strong>

        {description && (
          <div style={S.smallMuted}>
            {description}
          </div>
        )}
      </div>

      <ServiceButton S={S} {...props}>
        {buttonLabel}
      </ServiceButton>
    </div>
  );
}

function EditableForm({
  S,
  values,
  fields,
  onSave,
  disabled,
  busy,
}) {
  const [draft, setDraft] = useState({
    ...values,
  });

  function update(key, value) {
    setDraft((current) => ({
      ...current,
      [key]: value,
    }));
  }

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();

        if (!disabled && !busy) {
          onSave(draft);
        }
      }}
    >
      <div className="rd-two" style={S.formGrid}>
        {fields.map(([key, label, type]) => (
          <label
            key={key}
            style={
              type === "checkbox"
                ? S.checkboxField
                : {
                    ...S.field,
                    ...(type === "textarea"
                      ? { gridColumn: "1 / -1" }
                      : {}),
                  }
            }
          >
            {type === "checkbox" ? (
              <>
                <input
                  type="checkbox"
                  disabled={disabled || busy}
                  checked={Boolean(draft[key])}
                  onChange={(event) =>
                    update(key, event.target.checked)
                  }
                />

                <span>{label}</span>
              </>
            ) : (
              <>
                <span>{label}</span>

                {type === "textarea" ? (
                  <textarea
                    style={S.input}
                    rows={4}
                    disabled={disabled || busy}
                    value={draft[key] ?? ""}
                    onChange={(event) =>
                      update(key, event.target.value)
                    }
                  />
                ) : (
                  <input
                    style={S.input}
                    type={type || "text"}
                    disabled={disabled || busy}
                    value={draft[key] ?? ""}
                    onChange={(event) =>
                      update(key, event.target.value)
                    }
                  />
                )}
              </>
            )}
          </label>
        ))}
      </div>

      <div style={S.formActions}>
        <Button
          S={S}
          onClick={() => setDraft({ ...values })}
          disabled={disabled || busy}
        >
          Reset
        </Button>

        <Button
          S={S}
          primary
          type="submit"
          disabled={disabled || busy}
        >
          {busy ? "Saving..." : "Save changes"}
        </Button>
      </div>
    </form>
  );
}

function Wave({ S }) {
  return (
    <svg
      viewBox="0 0 500 220"
      preserveAspectRatio="xMidYMid slice"
      style={S.wave}
      aria-hidden="true"
    >
      {Array.from({ length: 15 }, (_, index) => (
        <path
          key={index}
          d={`M${index * 17} 230
              Q${120 + index * 16}
              ${-100 + index * 14}
              520 ${12 + index * 14}`}
          fill="none"
          stroke="currentColor"
          strokeWidth="0.8"
          opacity="0.38"
        />
      ))}
    </svg>
  );
}

/* =========================================================
   16. RESPONSIVE LAYOUT RULES

   Scoped to this dashboard only.
   Can be moved into the existing global CSS later.
   ========================================================= */

function DashboardLayoutRules() {
  return (
    <style>{`
      .raymoch-dashboard *,
      .raymoch-dashboard *::before,
      .raymoch-dashboard *::after {
        box-sizing: border-box;
      }

      .raymoch-dashboard button,
      .raymoch-dashboard input,
      .raymoch-dashboard textarea {
        font-family: inherit;
      }

      .raymoch-dashboard button:focus-visible,
      .raymoch-dashboard input:focus-visible,
      .raymoch-dashboard textarea:focus-visible {
        outline: 2px solid #A87032;
        outline-offset: 3px;
      }

      .raymoch-dashboard button:not(:disabled) {
        transition:
          background-color 160ms ease,
          box-shadow 160ms ease,
          filter 160ms ease;
      }

      .raymoch-dashboard button:not(:disabled):hover {
        filter: brightness(0.97);
      }

      .raymoch-dashboard .rd-mobile-menu {
        display: none !important;
      }

      @media (max-width: 1000px) {
        .raymoch-dashboard .rd-layout {
          grid-template-columns:
            215px minmax(0, 1fr) !important;
          gap: 18px !important;
        }

        .raymoch-dashboard .rd-two {
          grid-template-columns:
            minmax(0, 1fr) !important;
        }
      }

      @media (max-width: 760px) {
        .raymoch-dashboard .rd-layout {
          grid-template-columns:
            minmax(0, 1fr) !important;
        }

        .raymoch-dashboard .rd-sidebar {
          display: none !important;
          position: static !important;
        }

        .raymoch-dashboard .rd-sidebar.rd-open {
          display: block !important;
        }

        .raymoch-dashboard .rd-mobile-menu {
          display: flex !important;
        }

        .raymoch-dashboard .rd-three {
          grid-template-columns:
            minmax(0, 1fr) !important;
        }
      }

      @media (prefers-reduced-motion: reduce) {
        .raymoch-dashboard * {
          transition: none !important;
        }
      }
    `}</style>
  );
}

/* =========================================================
   17. STYLE CONTROLLER

   Following LandingV2's style-factory architecture.
   ========================================================= */

function makeStyles(brand) {
  const c = brand.colors;
  const l = brand.layout;

  return {
    accessClock: {
      display: "flex", alignItems: "center", gap: 10, padding: "2px 0",
      background: "transparent", border: 0, color: c.brown, cursor: "pointer",
    },
    overviewSection: { display: "flex", flexDirection: "column", gap: 18 },
    businessBanner: {
      display: "flex", alignItems: "center", flexWrap: "wrap", gap: 28,
      padding: "clamp(22px, 4vw, 36px)", borderRadius: l.radius,
      background: "linear-gradient(115deg,#EAE2D5,#F4ECE0)",
      border: `1px solid ${c.border}`, color: c.espresso,
    },
    businessBannerTitle: {
      fontFamily: brand.typography.heading, fontSize: "clamp(22px, 3vw, 30px)",
      fontWeight: 600, letterSpacing: "-.025em", margin: "12px 0", color: c.espresso,
    },
    servicePromotion: {
      display: "flex", alignItems: "center", flexWrap: "wrap", gap: 22,
      padding: 24, borderRadius: l.radius, color: c.brown,
      border: `1px solid ${c.border}`,
    },
    promotionNav: {
      width: 32, height: 32, borderRadius: "50%", border: `1px solid ${c.border}`,
      background: c.surfaceSoft, color: c.brown, fontSize: 22, lineHeight: 1,
      display: "grid", placeItems: "center", cursor: "pointer",
    },
    overviewFact: { padding: "10px 0 15px", borderBottom: `1px solid ${c.border}` },
    overviewPromo: {
      display: "flex", flexDirection: "column", alignItems: "flex-start",
      textAlign: "left", padding: "28px", minHeight: 220, gap: 14,
      borderRadius: l.radius, border: 0, cursor: "pointer", lineHeight: 1.65,
    },
    promoTitle: { fontSize: 21, fontWeight: 650, margin: "8px 0 0", color: "inherit" },
    promoText: { fontSize: 14, margin: 0, color: "inherit", lineHeight: 1.65 },
    promoLink: { marginTop: "auto", paddingTop: 10, fontSize: 13, fontWeight: 650 },
    sponsorPlacement: {
      display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 24,
      padding: "26px 30px", background: "#EBE4D8", borderRadius: l.radius,
      border: `1px solid ${c.border}`,
    },

    page: {
      background: c.surface,
      color: c.text,
      fontFamily: brand.typography.body,
      minHeight: "100vh",
    },

    main: {
      maxWidth: l.maxWidth,
      margin: "0 auto",
      padding: `${l.topSpacing}px 24px 80px`,
      minHeight: "80vh",
    },

    layout: {
      display: "grid",
      gridTemplateColumns:
        `${l.sidebarWidth}px minmax(0, 1fr)`,
      gap: l.gap,
      alignItems: "start",
    },

    sidebar: {
      position: "sticky",
      top: 100,
      background: c.surfaceSoft,
      border: `1px solid ${c.border}`,
      borderRadius: l.radius,
      padding: 17,
    },

    content: {
      minWidth: 0,
    },

    stack: {
      display: "flex",
      flexDirection: "column",
      gap: 20,
    },

    pageHeading: {
      display: "flex",
      justifyContent: "space-between",
      alignItems: "center",
      gap: 15,
      flexWrap: "wrap",
      marginBottom: 25,
    },

    h1: {
      fontSize: "clamp(28px, 3vw, 40px)",
      fontFamily: brand.typography.heading,
      fontWeight: 650,
      letterSpacing: "-0.04em",
      margin: "9px 0 0",
      color: c.espresso,
    },

    eyebrow: {
      color: c.muted,
      fontSize: 11,
      fontWeight: 700,
      letterSpacing: "0.1em",
      textTransform: "uppercase",
    },

    muted: {
      color: c.muted,
      fontSize: 14,
      lineHeight: 1.65,
    },

    smallMuted: {
      color: c.muted,
      fontSize: 12,
      lineHeight: 1.6,
      marginTop: 3,
    },

    identity: {
      display: "flex",
      alignItems: "center",
      gap: 12,
      padding: "7px 0 18px",
      borderBottom: `1px solid ${c.border}`,
    },

    avatar: {
      width: 43,
      height: 43,
      borderRadius: "50%",
      display: "grid",
      placeItems: "center",
      color: c.brown,
      background: c.oat,
      flexShrink: 0,
    },

    largeAvatar: {
      width: 76,
      height: 76,
      borderRadius: "50%",
      display: "grid",
      placeItems: "center",
      background: c.oat,
      color: c.brown,
    },

    navGroup: {
      marginTop: 24,
    },

    navLabel: {
      fontSize: 10,
      textTransform: "uppercase",
      letterSpacing: ".09em",
      color: c.muted,
      fontWeight: 700,
      margin: "0 0 8px 10px",
    },

    navButton: {
      display: "flex",
      alignItems: "center",
      textAlign: "left",
      gap: 10,
      width: "100%",
      minHeight: 42,
      padding: "10px 11px",
      border: 0,
      borderRadius: 9,
      background: "transparent",
      color: c.muted,
      cursor: "pointer",
      fontSize: 13,
      marginBottom: 2,
    },

    navActive: {
      color: c.espresso,
      background: c.oat,
      fontWeight: 650,
    },

    activeIndicator: {
      width: 3,
      height: 17,
      borderRadius: 4,
      background: c.brown,
    },

    sidebarMembership: {
      marginTop: 28,
      padding: 17,
      borderRadius: 14,
      color: c.oat,
      background:
        "radial-gradient(ellipse at bottom right, #875332, transparent 75%), #3D2619",
    },

    sidebarMembershipTitle: {
      fontSize: 17,
      margin: "12px 0 6px",
      color: c.white,
    },

    sidebarMembershipText: {
      fontSize: 12,
      lineHeight: 1.6,
      color: c.oat,
    },

    goldButton: {
      display: "block",
      width: "100%",
      background: c.amber,
      color: c.espresso,
      border: 0,
      borderRadius: 8,
      padding: "11px 8px",
      fontWeight: 700,
      fontSize: 11,
      cursor: "pointer",
      marginTop: 15,
    },

    hero: {
      position: "relative",
      overflow: "hidden",
      borderRadius: l.radius,
      minHeight: 200,
      padding: "30px 34px",
      background:
        "radial-gradient(ellipse at 95% 80%, rgba(220,147,65,.32), transparent 65%), linear-gradient(130deg, #1B110D, #5B3825)",
      color: c.oat,
      display: "flex",
      alignItems: "center",
      isolation: "isolate",
    },

    heroContent: {
      position: "relative",
      zIndex: 1,
      maxWidth: 520,
    },

    heroLabel: {
      color: "#E9C18D",
      fontSize: 11,
      fontWeight: 650,
      letterSpacing: ".13em",
    },

    heroTitle: {
      margin: "15px 0 10px",
      color: c.surfaceSoft,
      fontSize: "clamp(27px, 3vw, 42px)",
      fontWeight: 600,
      letterSpacing: "-.04em",
    },

    heroText: {
      fontSize: 14,
      color: "#D8C3AD",
      lineHeight: 1.7,
    },

    wave: {
      position: "absolute",
      right: 0,
      bottom: 0,
      width: "65%",
      height: "100%",
      color: c.amber,
      pointerEvents: "none",
      zIndex: 0,
    },

    threeColumns: {
      display: "grid",
      gridTemplateColumns:
        "repeat(3, minmax(0, 1fr))",
      gap: 16,
    },

    twoColumns: {
      display: "grid",
      gridTemplateColumns:
        "repeat(2, minmax(0, 1fr))",
      gap: 18,
    },

    statCard: {
      textAlign: "left",
      background: c.surfaceAlt,
      border: `1px solid ${c.border}`,
      borderRadius: l.radius,
      padding: 22,
      display: "flex",
      flexDirection: "column",
      gap: 10,
      cursor: "pointer",
      color: c.brown,
    },

    statTop: {
      display: "flex",
      justifyContent: "space-between",
      color: c.brown,
    },

    statNumber: {
      fontSize: 36,
      fontWeight: 550,
      color: c.espresso,
      letterSpacing: "-.04em",
    },

    panel: {
      background: c.white,
      padding: l.padding,
      border: `1px solid ${c.border}`,
      borderRadius: l.radius,
      minWidth: 0,
    },

    panelHeading: {
      display: "flex",
      justifyContent: "space-between",
      alignItems: "center",
      flexWrap: "wrap",
      gap: 12,
      marginBottom: 18,
    },

    sectionTitle: {
      margin: 0,
      color: c.espresso,
      fontSize: 18,
      fontWeight: 650,
      letterSpacing: "-.02em",
    },

    managementRow: {
      display: "flex",
      alignItems: "center",
      textAlign: "left",
      gap: 11,
      width: "100%",
      background: "transparent",
      border: 0,
      borderBottom: `1px solid ${c.border}`,
      padding: "15px 0",
      color: c.brown,
      fontSize: 13,
      cursor: "pointer",
    },

    listItem: {
      display: "flex",
      alignItems: "center",
      flexWrap: "wrap",
      gap: 12,
      padding: "16px 0",
      borderBottom: `1px solid ${c.border}`,
      fontSize: 13,
      lineHeight: 1.5,
    },

    symbol: {
      display: "grid",
      placeItems: "center",
      width: 37,
      height: 37,
      borderRadius: 9,
      color: c.brown,
      background: c.surfaceAlt,
      flexShrink: 0,
    },

    expansionCard: {
      padding: 25,
      borderRadius: l.radius,
      border: 0,
      textAlign: "left",
      lineHeight: 1.7,
      fontSize: 14,
      cursor: "pointer",
    },

    investorCard: {
      background:
        "linear-gradient(135deg, #35483F, #54796C)",
      color: "#F2F5EC",
    },

    founderCard: {
      background:
        "linear-gradient(135deg, #E8CA99, #F2E1C6)",
      color: c.espresso,
    },

    aiPanel: {
      display: "flex",
      alignItems: "center",
      flexWrap: "wrap",
      gap: 15,
      background: c.surfaceSoft,
      padding: 20,
      border: `1px solid ${c.border}`,
      borderRadius: l.radius,
    },

    aiSymbol: {
      width: 48,
      height: 48,
      borderRadius: "50%",
      background: c.espresso,
      color: c.amber,
      display: "grid",
      placeItems: "center",
    },

    button: {
      border: `1px solid ${c.border}`,
      background: c.surfaceSoft,
      color: c.brown,
      borderRadius: 9,
      padding: "10px 15px",
      fontSize: 12,
      lineHeight: 1.4,
      fontWeight: 600,
      cursor: "pointer",
    },

    primaryButton: {
      background: c.espresso,
      color: c.white,
      borderColor: c.espresso,
    },

    disabledButton: {
      opacity: 0.5,
      cursor: "not-allowed",
    },

    actions: {
      display: "flex",
      flexWrap: "wrap",
      gap: 8,
    },

    input: {
      display: "block",
      width: "100%",
      minHeight: 43,
      border: `1px solid ${c.border}`,
      borderRadius: 8,
      background: c.surfaceSoft,
      color: c.text,
      padding: "12px 13px",
      fontSize: 14,
    },

    formGrid: {
      display: "grid",
      gridTemplateColumns:
        "repeat(2, minmax(0, 1fr))",
      gap: 18,
      marginTop: 20,
    },

    field: {
      display: "flex",
      flexDirection: "column",
      gap: 8,
      fontSize: 13,
      fontWeight: 550,
    },

    checkboxField: {
      display: "flex",
      alignItems: "center",
      gap: 10,
      fontSize: 13,
      padding: 10,
      accentColor: c.brown,
    },

    formActions: {
      display: "flex",
      justifyContent: "flex-end",
      flexWrap: "wrap",
      gap: 10,
      borderTop: `1px solid ${c.border}`,
      marginTop: 24,
      paddingTop: 20,
    },

    planCard: {
      display: "flex",
      flexDirection: "column",
      gap: 14,
      padding: 28,
      borderRadius: l.radius,
      border: `1px solid ${c.border}`,
    },

    planPrice: {
      color: c.espresso,
      fontSize: 42,
      fontWeight: 600,
      letterSpacing: "-.05em",
    },

    benefit: {
      display: "flex",
      alignItems: "center",
      gap: 10,
      color: c.brown,
      fontSize: 13,
      lineHeight: 1.5,
    },

    currentPlan: {
      textAlign: "center",
      padding: 12,
      borderRadius: 9,
      background: c.surfaceAlt,
      color: c.muted,
      fontSize: 13,
    },

    billingSummary: {
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      background: c.oat,
      color: c.brown,
      borderRadius: l.radius,
      padding: 30,
    },

    dangerPanel: {
      border: "1px solid rgba(163,79,67,.25)",
      background: c.white,
      borderRadius: l.radius,
      padding: 24,
    },

    divider: {
      height: 1,
      background: c.border,
    },

    pill: {
      borderRadius: 999,
      background: c.surfaceAlt,
      color: c.muted,
      padding: "6px 12px",
      fontSize: 11,
    },

    notice: {
      background: c.oat,
      borderRadius: 10,
      padding: 13,
      fontSize: 13,
      color: c.brown,
      marginBottom: 20,
    },

    emptyState: {
      padding: "45px 15px",
      textAlign: "center",
      color: c.muted,
    },

    mobileMenu: {
      display: "none",
      alignItems: "center",
      gap: 10,
      border: `1px solid ${c.border}`,
      borderRadius: 10,
      background: c.surfaceSoft,
      padding: 12,
      width: "100%",
      color: c.brown,
      marginBottom: 16,
      cursor: "pointer",
    },
  };
}
