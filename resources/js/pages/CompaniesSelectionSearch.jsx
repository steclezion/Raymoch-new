import React, { useId, useMemo, useState } from "react";
import { BarChart3, Bookmark, Building2, ExternalLink, Layers3, Search, ShieldCheck, SlidersHorizontal, Sprout, Sun } from "lucide-react";
import HorizontalNavigation from "../components/HorizontalNavigation.jsx";
import CompanyDetailDialog from "../components/companies/CompanyDetailDialog.jsx";
import TrustTierIcon, { TRUST_TIERS, trustTierLabel } from "../components/companies/TrustTierIcon.jsx";
import "../styles/companies-selection-search.css";
import "../styles/companies-selection-explorer.css";

const ORBIT_PALETTES = [
  { key: "amber", country: ["#aa713b", "#d19e65"], company: ["#bb884f", "#e5be8d"], alternate: ["#c4945c", "#ebc99c"] },
  { key: "espresso", country: ["#604331", "#9b765a"], company: ["#87624a", "#c0a387"], alternate: ["#947056", "#cab094"] },
  { key: "honey", country: ["#b28a50", "#dbb77b"], company: ["#c5a064", "#ead3a7"], alternate: ["#cfac75", "#efe0ba"] },
];

function OrbitGradient({ id, inner, outer, colors }) {
  return (
    <radialGradient id={id} gradientUnits="userSpaceOnUse" cx="315" cy="315" r={outer}>
      <stop offset={inner / outer} stopColor={colors[0]} />
      <stop offset="100%" stopColor={colors[1]} />
    </radialGradient>
  );
}
const clean = (value, fallback = "") => String(value ?? "").trim() || fallback;
const companyId = (company) => company.id;

function companyFilterValue(company, field, fallback) {
  return field === "CTI_Tier" ? trustTierLabel(company[field]) : clean(company[field], fallback);
}
const COMPANY_FILTERS = [
  { field: "industry_name", label: "Industry", fallback: "Other" },
  { field: "CTI_Tier", label: "Trust tier", fallback: "Not tiered" },
  { field: "Stage", label: "Stage", fallback: "Not specified" },
];

function orbitPoint(radius, turn) {
  const angle = (turn - 0.25) * 2 * Math.PI;
  return [315 + radius * Math.cos(angle), 315 + radius * Math.sin(angle)].join(" ");
}

function orbitSlice(inner, outer, start, end) {
  const middle = (start + end) / 2;
  return [
    `M ${orbitPoint(outer, start)}`,
    `A ${outer} ${outer} 0 0 1 ${orbitPoint(outer, middle)}`,
    `A ${outer} ${outer} 0 0 1 ${orbitPoint(outer, end)}`,
    `L ${orbitPoint(inner, end)}`,
    `A ${inner} ${inner} 0 0 0 ${orbitPoint(inner, middle)}`,
    `A ${inner} ${inner} 0 0 0 ${orbitPoint(inner, start)} Z`,
  ].join(" ");
}

function OrbitSlice({ inner, outer, start, end, fill, label, kind, detail, instruction, onClick, onTooltip, ...props }) {
  const path = orbitSlice(inner, outer, start, end);
  const angle = ((start + end) / 2 - 0.25) * 2 * Math.PI;
  const dx = 4 * Math.cos(angle);
  const dy = 4 * Math.sin(angle) - 2;
  const showTooltip = (event) => {
    let [x, y] = orbitPoint((inner + outer) / 2, (start + end) / 2)
      .split(" ").map((coordinate) => Number(coordinate) / 6.3);

    if (event.type === "mouseenter") {
      const bounds = event.currentTarget.ownerSVGElement.getBoundingClientRect();
      x = (event.clientX - bounds.left) / bounds.width * 100;
      y = (event.clientY - bounds.top) / bounds.height * 100;
    }

    onTooltip({ label, kind, detail, instruction, path, fill, dx, dy, x, y });
  };

  return (
    <path
      d={path}
      fill={fill}
      role="button"
      tabIndex={0}
      aria-label={`${kind}: ${label}. ${detail} ${instruction}`}
      data-orbit-caption={label}
      data-orbit-kind={kind}
      data-orbit-detail={detail}
      data-orbit-instruction={instruction}
      data-orbit-dx={dx}
      data-orbit-dy={dy}
      onClick={onClick}
      onMouseEnter={showTooltip}
      onMouseLeave={() => onTooltip(null)}
      onFocus={showTooltip}
      onBlur={() => onTooltip(null)}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          onClick();
        }
      }}
      {...props}
    />
  );
}

function distribute(items, getter, fallback) {
  const counts = new Map();
  items.forEach((item) => { const label = clean(getter(item), fallback); counts.set(label, (counts.get(label) || 0) + 1); });
  return [...counts.entries()].sort((a, b) => b[1] - a[1]);
}

function normalizeCompany(company) {
  if (!company) return null;
  return { ...company, id: companyId(company), name: clean(company.CompanyName || company.name, "Unnamed company"), sector: clean(company.sector_title || company.sector), industry: clean(company.industry_name || company.industry), region: clean(company.region_name || company.region), country: clean(company.country_name || company.country), state: clean(company.state_name || company.state), city: clean(company.city_name || company.city), stage: clean(company.Stage || company.stage), verified: /^verified$/i.test(clean(company.VerificationStatus || company.verification_status)), cti: { tier: clean(company.CTI_Tier || company.cti?.tier), score: company.CTI_Score || company.cti?.score }, logo_url: company.Logo || company.logo_url || null };
}

function CompanyMark({ company }) { return /energy|power|solar|renew/i.test(clean(company.industry_name || company.sector_title)) ? <Sun /> : <Building2 />; }

export default function CompaniesSelectionSearch({ bootData }) {
  const boot = bootData || window.COMPANY_SELECTION_SEARCH_BOOT || {};
  const sector = boot.sector || {};
  const sectors = boot.sectors || [];
  const companies = boot.companies || [];
  const sectorName = clean(sector.title, "Business Sector");
  const tiers = useMemo(() => distribute(companies, (c) => trustTierLabel(c.CTI_Tier), "Not tiered"), [companies]);
  const stages = useMemo(() => distribute(companies, (c) => c.Stage, "Not specified"), [companies]);
  const [activeView, setActiveView] = useState("tier");
  const [query, setQuery] = useState("");
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [filters, setFilters] = useState({});
  const filtersId = useId();
  const orbitGradientId = `atlas-orbit-${filtersId.replace(/[^a-zA-Z0-9_-]/g, "")}`;
  const orbitFill = (name) => `url(#${orbitGradientId}-${name})`;
  const filterCount = Object.values(filters).filter(Boolean).length;
  const filterOptions = useMemo(() => COMPANY_FILTERS.map(({ field, fallback }) =>
    [...new Set(companies.map((company) => companyFilterValue(company, field, fallback)))]
      .sort((a, b) => a.localeCompare(b))
  ), [companies]);
  const [selectedCountry, setSelectedCountry] = useState("");
  const [tooltip, setTooltip] = useState(null);
  const [inspectSlices, setInspectSlices] = useState(false);
  const showHoverTooltip = (caption) => {
    if (!inspectSlices) setTooltip(caption);
  };
  const inspectAtPointer = (event) => {
    const chart = event.currentTarget;
    const target = document.elementFromPoint(event.clientX, event.clientY)
      ?.closest("[data-orbit-caption]");
    if (!target || !chart.contains(target)) {
      setTooltip(null);
      return;
    }

    const bounds = chart.getBoundingClientRect();
    setTooltip({
      label: target.dataset.orbitCaption,
      kind: target.dataset.orbitKind,
      detail: target.dataset.orbitDetail,
      instruction: target.dataset.orbitInstruction,
      path: target.getAttribute("d"),
      fill: target.getAttribute("fill"),
      dx: Number(target.dataset.orbitDx || 0),
      dy: Number(target.dataset.orbitDy || 0),
      action: target.dataset.orbitAction,
      value: target.dataset.orbitValue,
      x: (event.clientX - bounds.left) / bounds.width * 100,
      y: (event.clientY - bounds.top) / bounds.height * 100,
    });
  };
  const [selectedCompany, setSelectedCompany] = useState(companies[0] || null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saved, setSaved] = useState(() => new Set());
  const countryCompanies = useMemo(() => {
    if (!selectedCountry) return companies;
    return companies.filter((company) => clean(company.country_name, "Unspecified country") === selectedCountry);
  }, [companies, selectedCountry]);
  const visibleCompanies = useMemo(() => {
    const term = query.trim().toLowerCase();
    return countryCompanies.filter((company) => {
      const matchesSearch = !term || [company.CompanyName, company.industry_name, company.country_name]
        .some((value) => clean(value).toLowerCase().includes(term));
      return matchesSearch && COMPANY_FILTERS.every(({ field, fallback }) =>
        !filters[field] || companyFilterValue(company, field, fallback) === filters[field]
      );
    });
  }, [countryCompanies, filters, query]);
  const distribution = activeView === "tier" ? tiers : stages;
  const distributionTitle = activeView === "tier" ? "Trust Tier Distribution" : "Stage Distribution";
  const maxDistribution = Math.max(1, ...distribution.map(([, count]) => count));
  const countryGroups = useMemo(() => {
    const groups = new Map();
    for (const company of companies) {
      const country = clean(company.country_name, "Unspecified country");
      if (!groups.has(country)) groups.set(country, []);
      groups.get(country).push(company);
    }
    let offset = 0;
    return [...groups].map(([country, businesses]) => {
      const group = { country, businesses, offset };
      offset += businesses.length;
      return group;
    });
  }, [companies]);
  const distinctSectors = useMemo(() => {
    const unique = new Map();
    for (const item of [sector, ...sectors]) {
      const title = clean(item.title);
      if (item.id != null && title && !unique.has(title.toLowerCase())) {
        unique.set(title.toLowerCase(), item);
      }
    }
    return [...unique.values()];
  }, [sector, sectors]);
  const changeSector = (id) => {
    if (id && String(id) !== String(sector.id)) {
      window.location.assign(`/companies_selection?sector_id=${encodeURIComponent(id)}`);
    }
  };
  const openCompany = (company) => { setSelectedCompany(company); setDialogOpen(true); };
  const selectCountry = (country) => {
    setSelectedCountry((current) => current === country ? "" : country);
    setQuery("");
  };
  const resetSectorView = () => {
    setSelectedCountry("");
    setInspectSlices(false);
    setTooltip(null);
  };
  const selectInspectedSlice = () => {
    if (!tooltip?.action) return;
    const { action, value } = tooltip;
    if (action === "reset") {
      resetSectorView();
      return;
    }
    setInspectSlices(false);
    setTooltip(null);

    if (action === "sector") changeSector(value);
    if (action === "country") selectCountry(value);
    if (action === "company") {
      const [countryIndex, companyIndex] = value.split(":").map(Number);
      const company = countryGroups[countryIndex]?.businesses[companyIndex];
      if (company) openCompany(company);
    }
  };
  const toggleSaved = (id) => setSaved((current) => { const next = new Set(current); next.has(id) ? next.delete(id) : next.add(id); return next; });

  return <div className="atlas-page">
    <HorizontalNavigation activePath="/explore" showBreadcrumbs={false} />
    <main className="atlas-shell">
      <header className="atlas-sector atlas-page-title">
        <span><Sprout aria-hidden="true" /></span>
        <div><small>Sector</small><h1>{sectorName}</h1></div>
      </header>
      <section className="atlas-workspace">
        <section className="atlas-orbit" aria-label={`${sectorName} business map: sectors, countries, companies`}>
          <button className="atlas-inspect-control" type="button" aria-pressed={inspectSlices}
            onClick={() => {
              setInspectSlices((current) => !current);
              setTooltip(null);
            }}>
            {inspectSlices ? "Done inspecting" : "Inspect slices"}
          </button>
          {inspectSlices && (
            <>
              <button className="atlas-inspect-control" type="button" disabled={!tooltip?.action}
                onClick={selectInspectedSlice}>
                Select slice
              </button>
              <p className="atlas-inspect-hint">Touch or drag to preview, then tap Select slice.</p>
            </>
          )}
          <div className={`atlas-ring-map${inspectSlices ? " is-inspecting" : ""}`}
            onPointerDown={(event) => {
              if (!inspectSlices || !event.isPrimary || event.button !== 0) return;
              event.currentTarget.setPointerCapture(event.pointerId);
              inspectAtPointer(event);
            }}
            onPointerMove={(event) => {
              if (inspectSlices && event.currentTarget.hasPointerCapture(event.pointerId)) {
                inspectAtPointer(event);
              }
            }}
            onPointerCancel={() => { if (inspectSlices) setTooltip(null); }}
            onClickCapture={(event) => {
              if (inspectSlices && event.detail > 0) event.stopPropagation();
            }}>
            <svg viewBox="0 0 630 630" aria-label="Business rings">
              <defs>
                <OrbitGradient id={`${orbitGradientId}-backdrop`} inner={88} outer={309} colors={["#eddfce", "#f5ecde"]} />
                <OrbitGradient id={`${orbitGradientId}-sector`} inner={88} outer={153} colors={["#8b684d", "#b39473"]} />
                <OrbitGradient id={`${orbitGradientId}-sector-alt`} inner={88} outer={153} colors={["#9b7a5f", "#c2a383"]} />
                <OrbitGradient id={`${orbitGradientId}-sector-active`} inner={88} outer={153} colors={["#9e632f", "#d4a266"]} />
                {ORBIT_PALETTES.map(({ key, country, company, alternate }) => (
                  <React.Fragment key={key}>
                    <OrbitGradient id={`${orbitGradientId}-${key}-country`} inner={153} outer={225} colors={country} />
                    <OrbitGradient id={`${orbitGradientId}-${key}-company`} inner={225} outer={309} colors={company} />
                    <OrbitGradient id={`${orbitGradientId}-${key}-company-alt`} inner={225} outer={309} colors={alternate} />
                  </React.Fragment>
                ))}
              </defs>
              <circle cx="315" cy="315" r="309" fill={orbitFill("backdrop")} />
              {distinctSectors.map((item, index) => {
                const start = index / distinctSectors.length;
                const end = (index + 1) / distinctSectors.length;
                const active = String(item.id) === String(sector.id);
                return (
                  <OrbitSlice key={item.id} className="atlas-sector-slice"
                    inner={88} outer={153} start={start} end={end}
                    fill={orbitFill(active ? "sector-active" : index % 2 ? "sector-alt" : "sector")}
                    label={item.title} aria-pressed={active}
                    kind="Sector · Inner ring"
                    detail={active ? "This sector is selected." : "This slice represents a business sector."}
                    instruction="Select to explore its companies and countries."
                    data-orbit-action="sector" data-orbit-value={item.id}
                    onClick={() => changeSector(item.id)} onTooltip={showHoverTooltip}
                  />
                );
              })}
              {countryGroups.flatMap(({ country, businesses, offset }, index) => {
                if (selectedCountry && country !== selectedCountry) return [];

                const ringOffset = selectedCountry ? 0 : offset;
                const ringCount = selectedCountry ? businesses.length : companies.length;
                const { key } = ORBIT_PALETTES[index % ORBIT_PALETTES.length];
                return businesses.map((company, companyIndex) => (
                  <OrbitSlice key={`${country}-${companyId(company)}-${companyIndex}`}
                    inner={225} outer={309}
                    start={(ringOffset + companyIndex) / ringCount}
                    end={(ringOffset + companyIndex + 1) / ringCount}
                    fill={orbitFill(`${key}-company${companyIndex % 2 ? "-alt" : ""}`)}
                    label={clean(company.CompanyName, "Unnamed company")} onClick={() => openCompany(company)}
                    kind="Company · Outer ring"
                    detail={`${country} · ${clean(company.industry_name || company.sector_title, "Industry not recorded")} · Verification: ${clean(company.VerificationStatus, "Not recorded")}`}
                    instruction="Select to open the company profile."
                    data-orbit-action="company" data-orbit-value={`${index}:${companyIndex}`}
                    onTooltip={showHoverTooltip}
                  />
                ));
              })}
              {countryGroups.map(({ country, businesses, offset }, index) => (
                <OrbitSlice key={country} className="atlas-country-slice" inner={153} outer={225}
                  start={offset / companies.length} end={(offset + businesses.length) / companies.length}
                  fill={orbitFill(`${ORBIT_PALETTES[index % ORBIT_PALETTES.length].key}-country`)}
                  label={country}
                  kind="Country · Middle ring"
                  detail={`${businesses.length} ${businesses.length === 1 ? "company" : "companies"} in ${sectorName}.`}
                  instruction={selectedCountry === country ? "Select again to show all countries." : "Select to focus on this country’s companies."}
                  aria-pressed={selectedCountry === country}
                  data-orbit-action="country" data-orbit-value={country}
                  onTooltip={showHoverTooltip}
                  onClick={() => selectCountry(country)}
                />
              ))}
              {tooltip?.path && (
                <g key={tooltip.path} className="atlas-slice-lift" aria-hidden="true"
                  style={{ "--slice-x": `${tooltip.dx}px`, "--slice-y": `${tooltip.dy}px` }}>
                  <path d={tooltip.path} className="atlas-slice-depth" />
                  <path d={tooltip.path} fill={tooltip.fill} className="atlas-slice-face" />
                </g>
              )}
            </svg>
            <button type="button" className="atlas-orbit-center"
              aria-label={`Reset explorer for ${sectorName}`}
              data-orbit-action="reset" data-orbit-caption={`Reset ${sectorName} view`}
              data-orbit-kind="Chart control" data-orbit-instruction="Select to show all countries in this sector."
              onMouseEnter={() => showHoverTooltip({ label: `Reset ${sectorName} view`, kind: "Chart control", instruction: "Select to show all countries in this sector.", x: 50, y: 36 })}
              onFocus={() => showHoverTooltip({ label: `Reset ${sectorName} view`, kind: "Chart control", instruction: "Select to show all countries in this sector.", x: 50, y: 36 })}
              onMouseLeave={() => showHoverTooltip(null)}
              onBlur={() => showHoverTooltip(null)}
              onClick={resetSectorView}>
              <strong>{sectorName}</strong>
            </button>
            {tooltip && (
              <div className={`atlas-orbit-tooltip${tooltip.y < 34 ? " atlas-orbit-tooltip--below" : ""}`} role="tooltip"
                style={{ left: `${tooltip.x}%`, top: `${tooltip.y}%`, "--tooltip-shift": `${-tooltip.x}%` }}>
                <span className="atlas-tooltip-kind">{tooltip.kind}</span>
                <strong>{tooltip.label}</strong>
                {tooltip.detail && <span>{tooltip.detail}</span>}
                {tooltip.instruction && <span className="atlas-tooltip-action">{tooltip.instruction}</span>}
              </div>
            )}
            {inspectSlices && tooltip && (
              <span className="atlas-inspect-pointer" aria-hidden="true"
                style={{ left: `${tooltip.x}%`, top: `${tooltip.y}%` }} />
            )}
          </div>
        </section>
        <aside className="atlas-side">
          <h2 className="atlas-analysis-title">Analysis</h2>
          <div className="atlas-view-tabs" role="group" aria-label="Distribution view">{[{ id: "tier", label: "By Tier", icon: ShieldCheck }, { id: "stage", label: "By Stage", icon: Layers3 }].map(({ id, label, icon: Icon }) => <button type="button" key={id} className={activeView === id ? "is-active" : ""} aria-pressed={activeView === id} onClick={() => setActiveView(id)}><Icon />{label}</button>)}</div>
          <section className="atlas-distribution"><h2><BarChart3 />{distributionTitle}</h2><div>{distribution.slice(0, 6).map(([label, count], index) => <div className="atlas-bar" key={label}>{activeView === "tier" ? <TrustTierIcon tier={label} /> : <span title={label}>{label}</span>}<b><i style={{ width: `${(count / maxDistribution) * 100}%`, opacity: 1 - index * .08 }} /></b><strong>{companies.length ? Math.round((count / companies.length) * 100) : 0}%</strong></div>)}</div></section>
          <section className="atlas-companies">
            <header>
              <h2 aria-live="polite"><Building2 />{selectedCountry || "Companies"} <span>({visibleCompanies.length})</span></h2>
              <label><Search aria-hidden="true" /><input value={query} onChange={(event) => setQuery(event.target.value)} aria-label="Search companies" placeholder="Search" /></label>
              <button type="button" className="atlas-filter-toggle" aria-label={filterCount ? `Filters (${filterCount} active)` : "Filters"}
                aria-expanded={filtersOpen} aria-controls={filtersId} onClick={() => setFiltersOpen((open) => !open)}>
                <SlidersHorizontal aria-hidden="true" />
                {filterCount > 0 && <span aria-hidden="true">{filterCount}</span>}
              </button>
            </header>
            <div id={filtersId} className="atlas-company-filters" hidden={!filtersOpen}>
              {COMPANY_FILTERS.map(({ field, label }, index) => (
                <label key={field}>
                  {label}
                  <select value={filters[field] || ""} onChange={(event) => {
                    const { value } = event.target;
                    setFilters((current) => ({ ...current, [field]: value }));
                  }}>
                    <option value="">Any</option>
                    {filterOptions[index].map((option) => <option key={option} value={option}>{option}</option>)}
                  </select>
                </label>
              ))}
              <button type="button" onClick={() => setFilters({})} disabled={!filterCount}>Clear filters</button>
            </div>
            <div className="atlas-company-list" key={selectedCountry}>{visibleCompanies.map((company, index) => { const id = companyId(company); return <article key={`${id}-${index}`} className={selectedCompany && companyId(selectedCompany) === id ? "is-selected" : ""}><span className="atlas-company-mark"><CompanyMark company={company} /></span><button type="button" className="atlas-company-name" onClick={() => openCompany(company)}><strong>{clean(company.CompanyName, "Unnamed company")}</strong><small>{clean(company.industry_name || company.sector_title, sectorName)}</small></button><TrustTierIcon tier={company.CTI_Tier} /><button type="button" className="atlas-profile" onClick={() => openCompany(company)}>Visit Profile <ExternalLink /></button><button type="button" className={`atlas-save${saved.has(id) ? " is-saved" : ""}`} onClick={() => toggleSaved(id)} aria-label={saved.has(id) ? "Remove bookmark" : "Bookmark company"}><Bookmark /></button></article>; })}{!visibleCompanies.length && <p className="atlas-empty">No companies match your search.</p>}</div>
            <div className="atlas-tier-legend" role="group" aria-label="Trust tier legend">
              {TRUST_TIERS.map((tier) => (
                <span key={tier}>
                  <TrustTierIcon tier={tier} />
                  {tier}
                </span>
              ))}
            </div>
          </section>
        </aside>
      </section>
    </main>
    {dialogOpen && selectedCompany && (
      <CompanyDetailDialog
        key={companyId(selectedCompany)}
        open
        onClose={() => setDialogOpen(false)}
        company={normalizeCompany(selectedCompany)}
      />
    )}
  </div>;
}
