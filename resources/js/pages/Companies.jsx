// resources/js/pages/companies/Companies.jsx
import React, { useEffect, useMemo, useState } from "react";
import { ShieldCheck } from "lucide-react";

// MUI
import { Box, Alert, Breadcrumbs, Link as MLink, Typography } from "@mui/material";

// Local
import "../styles/companies.css";
import "../styles/companies-dashboard.css";
import CompanyDetailDialog from "../components/companies/CompanyDetailDialog.jsx";
import HorizontalNavigation from "../components/HorizontalNavigation.jsx";
import { fetchCompanies } from "../utils/api.js";

// import FilterPanel from "../pages/companies/Filter_panel.jsx"; // removed
import TopSearchForm from "./explore/Top_Search_Form..jsx";
import MainLoadPanel from "../pages/companies/Main_load_panel.jsx";

function ascii(s) {
  return (s || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/’/g, "'")
    .trim();
}

function lowerAscii(s) {
  return ascii(s).toLowerCase();
}

const COUNTRY_ALIASES = new Map([
  ["côte d’ivoire", "Cote d'Ivoire"],
  ["cote d’ivoire", "Cote d'Ivoire"],
  ["côte d'ivoire", "Cote d'Ivoire"],
  ["dr congo", "Democratic Republic of the Congo"],
  ["drc", "Democratic Republic of the Congo"],
  ["congo-kinshasa", "Democratic Republic of the Congo"],
  ["democratic republic of congo", "Democratic Republic of the Congo"],
  ["republic of congo", "Republic of the Congo"],
  ["congo-brazzaville", "Republic of the Congo"],
  ["são tome and príncipe", "Sao Tome and Principe"],
  ["sao tome & principe", "Sao Tome and Principe"],
  ["western sahara", "Sahrawi Arab Democratic Republic"],
  ["eswatini (swaziland)", "Eswatini"],
]);

function canonicalizeCountry(input) {
  if (!input) return "";
  const key = lowerAscii(input);
  if (COUNTRY_ALIASES.has(key)) return COUNTRY_ALIASES.get(key);
  return ascii(input);
}

function normalizeCompany(c) {
  if (!c) return {};

  const rawStatus = String(c.VerificationStatus ?? "").trim();
  const statusStr = rawStatus.toLowerCase();
  const isVerified = statusStr === "verified";

  return {
    id: c.id ?? c.company_id ?? null,
    name: c.CompanyName ?? "—",
    sector: c.sector_title ?? "",
    sector_id: c.sector_id ?? null,
    industry: c.industry_name ?? "",
    industry_id: c.industry_id ?? null,
    region: c.region_name ?? "",
    region_id: c.region_id ?? null,
    country: c.country_name ?? "",
    country_id: c.country_id ?? null,
    state: c.state_name ?? "",
    state_id: c.state_id ?? null,
    city: c.city_name ?? "",
    city_id: c.city_id ?? null,
    stage: c.stage_name ?? (/^\d+$/.test(String(c.Stage ?? "")) ? "" : c.Stage ?? ""),
    verified: isVerified,
    verification_status: rawStatus,
    cti: {
      tier: c.CTI_Tier ?? "",
      score: c.CTI_Score ?? "",
    },
    logo_url: c.Logo ?? null,
  };
}

const GROUP_FIELDS = {
  region: { field: "region", fallback: "Unspecified region" },
  country: { field: "country", fallback: "Unspecified country" },
  state: { field: "state", fallback: "Unspecified state" },
  city: { field: "city", fallback: "Unspecified city" },
  sector: { field: "sector", fallback: "Unspecified sector" },
};

function groupCompanies(items, groupBy) {
  const config = GROUP_FIELDS[groupBy] || GROUP_FIELDS.country;
  const groups = new Map();

  items.forEach((company) => {
    const value = String(company[config.field] || "").trim() || config.fallback;
    if (!groups.has(value)) groups.set(value, []);
    groups.get(value).push(company);
  });

  return Array.from(groups.entries())
    .sort(([left], [right]) => left.localeCompare(right))
    .map(([label, groupCompanies]) => ({
      label,
      companies: groupCompanies
        .slice()
        .sort((left, right) => (left.name || "").localeCompare(right.name || "")),
    }));
}

function groupByCountry(items) {
  const groups = new Map();

  items.forEach((x) => {
    const key = (x.country || "Unspecified country").trim() || "Unspecified country";
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(x);
  });

  const out = Array.from(groups.entries()).sort((a, b) =>
    a[0].localeCompare(b[0])
  );

  out.forEach(([_, arr]) =>
    arr.sort((u, v) => (u.name || "").localeCompare(v.name || ""))
  );

  return out;
}

function groupBySector(items) {
  const groups = new Map();

  items.forEach((x) => {
    const key = (x.sector || "Unspecified sector").trim() || "Unspecified sector";
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(x);
  });

  const out = Array.from(groups.entries()).sort((a, b) =>
    a[0].localeCompare(b[0])
  );

  out.forEach(([_, arr]) =>
    arr.sort((u, v) => (u.name || "").localeCompare(v.name || ""))
  );

  return out;
}

function groupByCountryAndSector(items) {
  const countryMap = new Map();

  items.forEach((c) => {
    const country = (c.country || "Unspecified country").trim() || "Unspecified country";
    const sector = (c.sector || "Unspecified sector").trim() || "Unspecified sector";

    if (!countryMap.has(country)) countryMap.set(country, new Map());

    const sectorMap = countryMap.get(country);
    if (!sectorMap.has(sector)) sectorMap.set(sector, []);
    sectorMap.get(sector).push(c);
  });

  const countries = Array.from(countryMap.entries()).sort((a, b) =>
    a[0].localeCompare(b[0])
  );

  return countries.map(([countryName, sectorMap]) => {
    const sectors = Array.from(sectorMap.entries())
      .sort((a, b) => a[0].localeCompare(b[0]))
      .map(([sectorName, companies]) => ({
        sector: sectorName,
        companies: companies
          .slice()
          .sort((u, v) => (u.name || "").localeCompare(v.name || "")),
      }));

    return { country: countryName, sectors };
  });
}

export default function Companies({ launchInvoker = "", selectionCompanies = null }) {
  const ROUTES = useMemo(
    () => ({
      privacy: "/privacy",
      terms: "/terms",
      cookies: "/cookies",
      signup: "/signup",
      login: "/login",
      explore: "/explore",
      services: "/services",
      insights: "/insights",
      about: "/about",
      trial: "/request-trial",
      home: "/",
    }),
    []
  );

  const [q, setQ] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [sector, setSector] = useState("");
  const [country, setCountry] = useState("");
  const [verified, setVerified] = useState(false);
  const [unverifiedOnly, setUnverifiedOnly] = useState(false);
  const [regionId, setRegionId] = useState("");
  const [countryId, setCountryId] = useState("");
  const [stateId, setStateId] = useState("");
  const [cityId, setCityId] = useState("");
  const [sectorId, setSectorId] = useState("");
  const [industryId, setIndustryId] = useState("");
  const [groupBy, setGroupBy] = useState("country");

  const [companies, setCompanies] = useState([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);

  const [loading, setLoading] = useState(true);
  const [progress, setProgress] = useState(10);
  const [error, setError] = useState("");
  const [fromParam, setFromParam] = useState("");
  const [searchToken, setSearchToken] = useState("");
  const [urlReady, setUrlReady] = useState(false);
  const [invoker, setInvoker] = useState(
    () => (
      launchInvoker ||
      new URLSearchParams(window.location.search).get("invoker") ||
      ""
    ).toLowerCase()
  );

  const [dialogOpen, setDialogOpen] = useState(false);
  const [selectedCompany, setSelectedCompany] = useState(null);

  useEffect(() => {
    if (invoker !== "main-panel") return;

    window.sessionStorage.removeItem("raymoch.search.active");
    const csrfToken =
      document.querySelector('meta[name="csrf-token"]')?.getAttribute("content") || "";

    fetch("/search-session/current", {
      method: "DELETE",
      credentials: "same-origin",
      headers: {
        Accept: "application/json",
        "X-Requested-With": "XMLHttpRequest",
        ...(csrfToken ? { "X-CSRF-TOKEN": csrfToken } : {}),
      },
    }).catch(() => {
      // The card's new task is already isolated locally even if cleanup fails.
    });
  }, [invoker]);

  useEffect(() => {
    const qs = new URLSearchParams(window.location.search);

    const qParam = (qs.get("q") || qs.get("keyword") || "").trim();
    const regionIdParam = (qs.get("region_ids") || qs.get("region_id") || "").trim();
    const countryIdParam = (qs.get("country_ids") || qs.get("country_id") || "").trim();
    const stateIdParam = (qs.get("state_ids") || qs.get("state_id") || "").trim();
    const cityIdParam = (qs.get("city_ids") || qs.get("city_id") || "").trim();
    const sectorIdParam = (qs.get("sector_ids") || qs.get("sector_id") || "").trim();
    const industryIdParam = (qs.get("industry_ids") || qs.get("industry_id") || "").trim();
    const pageParam = parseInt(qs.get("page") || "1", 10);
    const verifiedParam = qs.get("verification_status") || qs.get("verification");
    const from = (qs.get("from") || "").toLowerCase();
    const requestedStatus = String(verifiedParam ?? "").trim().toLowerCase();
    const explicitlyUnverified = ["unverified", "0", "false", "off"].includes(requestedStatus);
    const requestedInvoker = (
      launchInvoker || qs.get("invoker") || ""
    ).toLowerCase();

    if (qParam) setQ(qParam);
    const nameParam = qs.get("company_name") || "";
    setCompanyName(nameParam);
    setRegionId(regionIdParam);
    setCountryId(countryIdParam);
    setStateId(stateIdParam);
    setCityId(cityIdParam);
    setSectorId(sectorIdParam);
    setIndustryId(industryIdParam);
    if (!Number.isNaN(pageParam) && pageParam > 0) setPage(pageParam);
    if (/^(1|true|on|verified)$/i.test(verifiedParam || "")) {
      setVerified(true);
    }

    setUnverifiedOnly(explicitlyUnverified);
    setFromParam(from);
    setSearchToken(qs.get("search_token") || "");
    setInvoker(requestedInvoker);

    // A taxonomy card always opens the full matching directory: geography and
    // verification are intentionally unrestricted, and results are grouped by country.
    if (requestedInvoker === "main-panel") {
      setRegionId("");
      setCountryId("");
      setStateId("");
      setCityId("");
      setVerified(false);
      setUnverifiedOnly(false);
      setGroupBy("country");
    }

    // Keep the submitted search context when normalizing the browser URL.
    const cleanParams = new URLSearchParams();
    if (qParam) cleanParams.set("q", qParam);
    if (nameParam) cleanParams.set("company_name", nameParam);
    if (sectorIdParam) cleanParams.set("sector_ids", sectorIdParam);
    if (regionIdParam) cleanParams.set("region_ids", regionIdParam);
    if (countryIdParam) cleanParams.set("country_ids", countryIdParam);
    if (stateIdParam) cleanParams.set("state_ids", stateIdParam);
    if (cityIdParam) cleanParams.set("city_ids", cityIdParam);
    if (industryIdParam) cleanParams.set("industry_ids", industryIdParam);
    if (!Number.isNaN(pageParam) && pageParam > 1) cleanParams.set("page", String(pageParam));
    if (/^(1|true|on|verified)$/i.test(verifiedParam || "")) {
      cleanParams.set("verification_status", "verified");
    } else if (explicitlyUnverified || from === "explore") {
      cleanParams.set("verification_status", "unverified");
    }

    if (from) cleanParams.set("from", from);
    if (qs.get("search_token")) cleanParams.set("search_token", qs.get("search_token"));
    const cleanQuery = cleanParams.toString();
    window.history.replaceState(
      null,
      "",
      window.location.pathname + (cleanQuery ? `?${cleanQuery}` : "")
    );
    setUrlReady(true);
  }, []);

  useEffect(() => {
    if (!loading) {
      setProgress(100);
      return;
    }

    setProgress(10);

    const id = setInterval(() => {
      setProgress((p) => (p < 90 ? p + 10 : p));
    }, 200);

    return () => clearInterval(id);
  }, [loading]);

  const verificationStatus = verified ? "verified" : (unverifiedOnly || fromParam === "explore" ? "unverified" : "");

  const isAllInputsEmpty = !companyName && !q && !sector && !country && !regionId && !countryId && !stateId && !cityId && !sectorId && !industryId && !verified;

  useEffect(() => {
    if (!urlReady) return;
    let cancelled = false;

    async function loadCompanies() {
      try {
        setLoading(true);
        setError("");

        const selectionMode = invoker === "main-panel";
        const requestFilters = {
          page,
          perPage: selectionMode ? 100 : undefined,
          q,
          companyName,
          sector,
          country,
          regionId,
          countryId,
          stateId,
          cityId,
          sectorId,
          industryId,
          verificationStatus,
        };
        const js = selectionMode && Array.isArray(selectionCompanies) && !q && !companyName
          ? {
              data: {
                data: selectionCompanies,
                current_page: 1,
                last_page: 1,
                total: selectionCompanies.length,
              },
            }
          : await fetchCompanies(requestFilters);

        if (cancelled) return;

        let payload = js.data;
        let list = [];

        if (payload && Array.isArray(payload.data)) {
          list = payload.data;
        } else if (Array.isArray(payload)) {
          list = payload;
          payload = { current_page: page, last_page: 1, total: payload.length };
        } else if (Array.isArray(js)) {
          list = js;
          payload = { current_page: page, last_page: 1, total: js.length };
        }

        // A Main Panel card represents the whole selected taxonomy box. Load
        // every API page so /companies_selection contains every matching
        // company and can group the complete result by country.
        if (selectionMode && Number(payload?.last_page || 1) > 1) {
          const lastPage = Number(payload.last_page);
          for (let nextPage = 2; nextPage <= lastPage; nextPage += 1) {
            const nextResponse = await fetchCompanies({
              ...requestFilters,
              page: nextPage,
            });
            if (cancelled) return;

            const nextPayload = nextResponse?.data;
            if (Array.isArray(nextPayload?.data)) {
              list.push(...nextPayload.data);
            } else if (Array.isArray(nextPayload)) {
              list.push(...nextPayload);
            } else if (Array.isArray(nextResponse)) {
              list.push(...nextResponse);
            }
          }
        }

        const normalized = list.map(normalizeCompany);

        setCompanies(normalized);
        setPage(selectionMode ? 1 : (payload.current_page || 1));
        setTotalPages(selectionMode ? 1 : (payload.last_page || 1));
        setTotal(payload.total || normalized.length || 0);

        // Write canonical search parameters only. Legacy `sector`, `country`,
        // and navigation-only `from` values are intentionally excluded.
        const qp = new URLSearchParams();
        const setOrDelete = (key, value) => {
          if (value !== undefined && value !== null && String(value) !== "") {
            qp.set(key, String(value));
          } else {
            qp.delete(key);
          }
        };

        setOrDelete("page", page > 1 ? page : "");
        setOrDelete("q", q);
        setOrDelete("company_name", companyName);

        setOrDelete("sector_ids", sectorId);
        setOrDelete("region_ids", regionId);
        setOrDelete("country_ids", countryId);
        setOrDelete("state_ids", stateId);
        setOrDelete("city_ids", cityId);
        setOrDelete("industry_ids", industryId);
        setOrDelete("verification_status", verificationStatus);
        setOrDelete("from", fromParam);
        setOrDelete("search_token", searchToken);

        const qs = qp.toString();
        const newUrl = window.location.pathname + (qs ? `?${qs}` : "");

        window.history.replaceState(null, "", newUrl);
      } catch (e) {
        if (cancelled) return;
        console.error(e);
        setError(`Failed to load companies: ${e.message}`);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadCompanies();

    return () => {
      cancelled = true;
    };
  }, [page, q, companyName, sector, country, regionId, countryId, stateId, cityId, sectorId, industryId, verificationStatus, fromParam, searchToken, invoker, selectionCompanies, urlReady]);

  const visibleCompanies = useMemo(
    () => verificationStatus
      ? companies.filter((company) => company.verification_status.toLowerCase() === verificationStatus)
      : companies,
    [companies, verificationStatus]
  );

  const shouldGroupBySector = useMemo(
    () => !q && !!(country || countryId) && !(sector || sectorId) && !isAllInputsEmpty,
    [q, country, countryId, sector, sectorId, isAllInputsEmpty]
  );

  const flatGrouped = useMemo(
    () =>
      shouldGroupBySector
        ? groupBySector(visibleCompanies)
        : groupByCountry(visibleCompanies),
    [visibleCompanies, shouldGroupBySector]
  );

  const nestedGrouped = useMemo(
    () => (isAllInputsEmpty ? groupByCountryAndSector(visibleCompanies) : []),
    [isAllInputsEmpty, visibleCompanies]
  );

  const groupedCompanies = useMemo(
    () => groupCompanies(visibleCompanies, groupBy),
    [visibleCompanies, groupBy]
  );

  const hasResults = isAllInputsEmpty
    ? nestedGrouped.length > 0
    : flatGrouped.length > 0;

  const pageNumbers = useMemo(() => {
    const pages = [];
    const max = 7;

    if (totalPages <= max) {
      for (let i = 1; i <= totalPages; i += 1) pages.push(i);
    } else {
      let start = Math.max(1, page - 2);
      let end = Math.min(totalPages, page + 2);

      if (start === 1) end = 5;
      if (end === totalPages) start = totalPages - 4;

      for (let i = start; i <= end; i += 1) pages.push(i);
    }

    return pages;
  }, [page, totalPages]);

  const goToPage = (n) => setPage(n);
  const goPrev = () => page > 1 && setPage(page - 1);
  const goNext = () => page < totalPages && setPage(page + 1);

  const { backHref } = useMemo(() => {
    function baseFor(from) {
      switch (from) {
        case "services":
          return { href: "/services" };
        case "insights":
          return { href: "/insights" };
        case "verification":
          return { href: "/verification" };
        case "matching":
          return { href: "/matching" };
        case "policy":
          return { href: "/incentives" };
        case "whitespace":
          return { href: "/whitespace" };
        case "explore":
        default:
          return { href: "/explore" };
      }
    }

    const dest = baseFor(fromParam || "explore");
    const p = new URLSearchParams();

    if (q) p.set("q", q);
    if (sector) p.set("sector", sector);
    if (country) p.set("country", country);
    if (regionId) p.set("region_id", regionId);
    if (countryId) p.set("country_id", countryId);
    if (stateId) p.set("state_id", stateId);
    if (cityId) p.set("city_ids", cityId);
    if (sectorId) p.set("sector_id", sectorId);
    if (industryId) p.set("industry_id", industryId);
    if (verificationStatus) p.set("verification_status", verificationStatus);

    const extra = p.toString();

    return {
      backHref: dest.href + (extra ? `?${extra}` : ""),
    };
  }, [fromParam, q, sector, country, regionId, countryId, stateId, cityId, sectorId, industryId, verificationStatus]);

  const openDetailDialog = (company) => {
    setSelectedCompany(company);
    setDialogOpen(true);
  };

  return (
    <div className="dashboard-shell companies-dashboard">
      <HorizontalNavigation activePath="/explore" />

      <main className="dashboard-main">
        {/* <section className="dashboard-hero" aria-labelledby="companies-title">
          <div className="hero-copy">
            <span className="hero-kicker"><ShieldCheck size={15} /> Trusted company intelligence</span>
            <h2 id="companies-title">Companies</h2>
            <p>
              Filter and browse African businesses by country, sector, and
              verification status, then open a complete company profile from one workspace.
            </p>
          </div>
          <div className="hero-count" aria-live="polite">
            <strong>{loading ? "—" : total.toLocaleString()}</strong>
            <span>{loading ? "loading directory" : "matching companies"}</span>
          </div>
        </section> */}

      <Box className="dashboard-content">
        {/* <Box className="dashboard-panel breadcrumbs-panel">
          <Breadcrumbs aria-label="breadcrumb" separator="›">
            <MLink color="inherit" underline="hover" href={ROUTES.home} sx={{ fontSize: 13 }}>
              Home
            </MLink>

            <MLink color="inherit" underline="hover" href={backHref} sx={{ fontSize: 13 }}>
              Explore businesses
            </MLink>

            <Typography color="text.primary" sx={{ fontSize: 13, fontWeight: 600 }}>
              Companies
            </Typography>
          </Breadcrumbs>
        </Box> */}

        {error && (
          <Box sx={{ my: 1 }}>
            <Alert severity="error" variant="filled">
              {error}
            </Alert>
          </Box>
        )}

        <section className="dashboard-panel workspace-panel search-workspace" aria-label="Company search filters">
          {urlReady && <TopSearchForm
          q={q}
          setQ={(value) => {
            setQ(value);
            setPage(1);
          }}
          region={regionId || "all"}
          setRegion={(value) => {
            setRegionId(value === "all" ? "" : String(value));
            setCountryId("");
            setStateId("");
            setCityId("");
            setPage(1);
          }}
          country={countryId || "all"}
          setCountry={(value) => {
            setCountryId(value === "all" ? "" : String(value));
            setStateId("");
            setCityId("");
            setCountry("");
            setPage(1);
          }}
          stateItem={stateId || "all"}
          setStateItem={(value) => {
            setStateId(value === "all" ? "" : String(value));
            setCityId("");
            setPage(1);
          }}
          city={cityId || "all"}
          setCity={(value) => {
            setCityId(value === "all" ? "" : String(value));
            setPage(1);
          }}
          sector={sectorId || ""}
          setSector={(value) => {
            setSectorId(value === "all" ? "" : String(value));
            setSector("");
            setPage(1);
          }}
          industry={industryId || "all"}
          ignoreStoredSearch={invoker === "main-panel" || fromParam === "explore" || fromParam === "ai-business-search" || Boolean(searchToken)}
          useDirectoryResults={fromParam === "ai-business-search"}
          onClearFilters={() => setCompanyName("")}
          initiallyCollapsed={invoker === "main-panel"}
          initiallySelectionsCollapsed={invoker === "main-panel"}
          setIndustry={(value) => {
            setIndustryId(value === "all" ? "" : String(value));
            setPage(1);
          }}
          verified={verified}
          setVerified={(value) => {
            setVerified(Boolean(value));
            setPage(1);
          }}
          />}
        </section>

        <section className="dashboard-panel workspace-panel results-workspace" aria-labelledby="company-results-title">
          <div className="panel-heading">
            <div>
              <h2 id="company-results-title">Browse profiles</h2>
            </div>
          </div>

          <MainLoadPanel
          keyword={q}
          companyName={fromParam === "ai-business-search" || companyName ? companyName : undefined}
          onKeywordSearch={(keyword, name) => {
            setQ(keyword);
            if (name !== undefined) setCompanyName(name);
            setPage(1);
          }}
          loading={loading}
          progress={progress}
          hasResults={hasResults}
          isAllInputsEmpty={isAllInputsEmpty}
          nestedGrouped={nestedGrouped}
          flatGrouped={flatGrouped}
          groupedCompanies={groupedCompanies}
          groupBy={groupBy}
          setGroupBy={setGroupBy}
          visibleCount={visibleCompanies.length}
          shouldGroupBySector={shouldGroupBySector}
          openDetailDialog={openDetailDialog}
          totalPages={totalPages}
          page={page}
          total={total}
          pageNumbers={pageNumbers}
          goToPage={goToPage}
          goPrev={goPrev}
          goNext={goNext}
          />
        </section>
      </Box>
      </main>

      {dialogOpen && selectedCompany && (
        <CompanyDetailDialog
          key={selectedCompany.id}
          open
          onClose={() => setDialogOpen(false)}
          company={selectedCompany}
        />
      )}
    </div>
  );
}

