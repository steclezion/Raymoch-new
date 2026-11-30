// resources/js/pages/companies/Main_load_panel.jsx
import React, { useEffect, useState } from "react";
import { BadgeCheck, Layers3, Search } from "lucide-react";
import TrustTierIcon from "../../components/companies/TrustTierIcon.jsx";
import { companyVerificationBadge } from "../../components/companies/companyVerificationBadge.js";
import "../../styles/Main_load_panel.css";
import {
  Box,
  Button,
  CircularProgress,
  Fade,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";

const GROUP_LABELS = {
  region: "Region",
  country: "Country",
  state: "State",
  city: "City",
  sector: "Sector",
};

/* ---------------------------- UI COMPONENTS ---------------------------- */
function CompanyCard({ company, onOpen }) {
  const [VerificationIcon, verificationLabel, verificationColor] = companyVerificationBadge(company.verification_status);

  return (
    <div
      className={`rmx-card professional-card${
        company.verified ? " professional-card--verified" : ""
      }`}
      onClick={() => onOpen(company)}
      onKeyDown={(event) => {
        if (event.target === event.currentTarget && (event.key === "Enter" || event.key === " ")) {
          event.preventDefault();
          onOpen(company);
        }
      }}
      role="button"
      tabIndex={0}
    >
      <Tooltip describeChild title={`Verification: ${verificationLabel}`} arrow>
        <span className="rmx-verification-icon" role="img" tabIndex={0} aria-label={`Verification: ${verificationLabel}`} style={{ color: verificationColor }}>
          <VerificationIcon size={17} aria-hidden="true" />
        </span>
      </Tooltip>

      <div className="rmx-card-top">
        <h3 className="rmx-card-title">{company.name || "—"}</h3>
        <p className="rmx-card-sub">
          {company.sector || "—"} • {company.country || "—"}
        </p>
      </div>

      <div className="rmx-meta">
        <Tooltip describeChild title={`Stage: ${company.stage || "Not recorded"}`} arrow>
          <span className="rmx-stage-icon" role="img" tabIndex={0} aria-label={`Stage: ${company.stage || "Not recorded"}`}>
            <Layers3 size={18} aria-hidden="true" />
          </span>
        </Tooltip>
        <TrustTierIcon tier={company.cti?.tier} />
        {company.city && <span className="rmx-pill">{company.city}</span>}
      </div>
    </div>
  );
}

export default function MainLoadPanel({
  keyword = "",
  companyName,
  onKeywordSearch,
  loading,
  progress,
  hasResults,
  groupedCompanies = [],
  groupBy = "country",
  setGroupBy,
  visibleCount = 0,
  openDetailDialog,
  totalPages,
  page,
  total = 0,
  pageNumbers,
  goToPage,
  goPrev,
  goNext,
  lockCountryGrouping = false,
  hideGroupingSummary = false,
}) {
  const [keywordInput, setKeywordInput] = useState(keyword);
  useEffect(() => setKeywordInput(keyword), [keyword]);
  const [nameInput, setNameInput] = useState(companyName ?? "");
  useEffect(() => setNameInput(companyName ?? ""), [companyName]);

  return (
    <>
      <section className="rmx-results-guide" aria-labelledby="rmx-result-icons">
        <Typography id="rmx-result-icons" component="h3" variant="subtitle2">Company tile icons</Typography>
        <ul className="rmx-icon-legend">
          <li>
            <BadgeCheck size={19} aria-hidden="true" />
            <span><strong>Verification</strong> · The top-right badge shows the recorded status, such as verified, unverified, or pending.</span>
          </li>
          <li>
            <Layers3 size={19} aria-hidden="true" />
            <span><strong>Stage</strong> · The layers icon shows the company’s recorded business stage.</span>
          </li>
          <li>
            <TrustTierIcon tier="Gold" />
            <span><strong>CTI trust tier</strong> · The badge color identifies Platinum, Gold, Bronze, or Silver. A clock means in progress, and a shield means no tier is recorded.</span>
          </li>
        </ul>
        <Typography variant="caption" component="p">Hover over or focus an icon on a tile to see its label.</Typography>
      </section>

      {onKeywordSearch && (
        <Box component="form" role="search" aria-label="Search company profiles" className={`rmx-keyword-search ${companyName !== undefined ? "rmx-keyword-search--with-name" : ""}`}
          onSubmit={(event) => {
            event.preventDefault();
            const query = keywordInput.trim();
            setKeywordInput(query);
            const name = companyName === undefined ? undefined : nameInput.trim();
            if (name !== undefined) setNameInput(name);
            onKeywordSearch(query, name);
          }}>
          {companyName !== undefined && (
            <TextField
              fullWidth
              size="small"
              type="search"
              label="Company name"
              value={nameInput}
              onChange={(event) => setNameInput(event.target.value)}
              slotProps={{ htmlInput: { maxLength: 200 } }}
            />
          )}
          <TextField
            fullWidth
            size="small"
            type="search"
            label="Keyword"
            placeholder="Company, city, or industry"
            value={keywordInput}
            onChange={(event) => setKeywordInput(event.target.value)}
            slotProps={{ htmlInput: { maxLength: 255 } }}
          />
          <Button type="submit" variant="contained" startIcon={<Search size={17} />}
            sx={{ bgcolor: "#5b3825", "&:hover": { bgcolor: "#382116" }, textTransform: "none" }}>
            Search
          </Button>
        </Box>
      )}

      {/* ---------------------------- LOADING ---------------------------- */}
      {loading && (
        <Box className="companies-loading">
          <div className="rmx-loading-wrap" aria-live="polite">
            <span className="rmx-loading-dot" />
            <span className="rmx-loading-text">Loading companies</span>
            <span style={{ width: 10 }} />
            <CircularProgress size={18} />
            <Typography variant="caption" sx={{ fontWeight: 800, color: "#0f172a" }}>
              {`${Math.round(progress)}%`}
            </Typography>
          </div>
          <div className="rmx-loading-sub">Fetching and grouping results…</div>
        </Box>
      )}

      {/* ----------------------------- GRID ----------------------------- */}
      {!loading && (
        <>
          {!hasResults ? (
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1.5 }}>
              No companies match the selected search parameters.
            </Typography>
          ) : (
            <>
              {!hideGroupingSummary && <div className="results-grouping-bar">
                <div className="results-count" role="status" aria-live="polite">
                  <strong>{total.toLocaleString()}</strong>
                  <span>{total === 1 ? "matching company" : "matching companies"}</span>
                  {total !== visibleCount && <span>({visibleCount.toLocaleString()} shown)</span>}
                  <span className="results-count-separator" aria-hidden="true">•</span>
                  <span>
                    {groupedCompanies.length.toLocaleString()} {groupedCompanies.length === 1 ? "group" : "groups"}
                  </span>
                </div>

                {lockCountryGrouping ? (
                  <div className="group-by-control" aria-label="Companies grouped by country">
                    <span>Grouped by</span>
                    <strong>Country</strong>
                  </div>
                ) : (
                  <label className="group-by-control" htmlFor="company-group-by">
                    <span>Group companies by</span>
                    <select
                      id="company-group-by"
                      value={groupBy}
                      onChange={(event) => setGroupBy(event.target.value)}
                    >
                      {Object.entries(GROUP_LABELS).map(([value, label]) => (
                        <option key={value} value={value}>{label}</option>
                      ))}
                    </select>
                  </label>
                )}
              </div>}

              {groupedCompanies.map((group) => (
                <section className="company-group" key={`${groupBy}-${group.label}`}>
                  <div className="group-heading-row">
                    <h2 className="country-heading">
                      <span>{GROUP_LABELS[groupBy]}:</span> {group.label}
                    </h2>
                    <span className="group-count">
                      {group.companies.length.toLocaleString()} {group.companies.length === 1 ? "company" : "companies"}
                    </span>
                  </div>

                  <div className="gridx">
                    {group.companies.map((company) => (
                      <Tooltip
                        key={company.id}
                        title={company.name}
                        arrow
                        TransitionComponent={Fade}
                        TransitionProps={{ timeout: 200 }}
                      >
                        <Box>
                          <CompanyCard
                            company={company}
                            onOpen={openDetailDialog}
                          />
                        </Box>
                      </Tooltip>
                    ))}
                  </div>
                </section>
              ))}
            </>
          )}

          {/* Pagination */}
          {totalPages > 1 && (
            <Box sx={{ mt: 3, textAlign: "center" }}>
              <Stack
                direction="row"
                spacing={1}
                justifyContent="center"
                flexWrap="wrap"
                className="pagination"
                sx={{ mb: 1 }}
              >
                <Button size="small" onClick={() => goToPage(1)} disabled={page === 1}>
                  «
                </Button>
                <Button size="small" onClick={goPrev} disabled={page === 1}>
                  ‹
                </Button>

                {pageNumbers.map((n) => (
                  <Button
                    key={n}
                    size="small"
                    variant={n === page ? "contained" : "outlined"}
                    onClick={() => goToPage(n)}
                  >
                    {n}
                  </Button>
                ))}

                <Button size="small" onClick={goNext} disabled={page === totalPages}>
                  ›
                </Button>
                <Button
                  size="small"
                  onClick={() => goToPage(totalPages)}
                  disabled={page === totalPages}
                >
                  »
                </Button>
              </Stack>

              <div className="page-info">
                Page {page.toLocaleString()} of {totalPages.toLocaleString()} • {total.toLocaleString()} total companies
              </div>
            </Box>
          )}
        </>
      )}
    </>
  );
}


