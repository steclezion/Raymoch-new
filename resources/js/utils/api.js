// resources/js/utils/api.js
// Centralized API and Google Maps helpers.

export const API_BASE = "/api";
export const GOOGLE_MAPS_KEY = import.meta.env.VITE_GOOGLE_MAPS_KEY;

export function getCsrfToken() {
  return (
    document.querySelector('meta[name="csrf-token"]')?.getAttribute("content") ||
    ""
  );
}

export async function fetchJSON(url, options = {}) {
  const { headers: suppliedHeaders = {}, ...requestOptions } = options;
  const method = String(requestOptions.method || "GET").toUpperCase();
  const csrfToken = getCsrfToken();
  const needsCsrfToken = !["GET", "HEAD", "OPTIONS"].includes(method);

  const res = await fetch(url, {
    credentials: "same-origin",
    ...requestOptions,
    headers: {
      Accept: "application/json",
      "X-Requested-With": "XMLHttpRequest",
      ...(needsCsrfToken && csrfToken ? { "X-CSRF-TOKEN": csrfToken } : {}),
      ...suppliedHeaders,
    },
  });

  const text = await res.text();

  if (!res.ok) {
    const snippet = text ? text.slice(0, 160) : "";
    throw new Error(`HTTP ${res.status}${snippet ? `: ${snippet}` : ""}`);
  }

  try {
    return JSON.parse(text);
  } catch (error) {
    console.error("JSON parse error", url, error, text);
    throw new Error("Bad JSON from server");
  }
}

export function fetchSectors() {
  return fetchJSON(`${API_BASE}/business-sectors`);
}

export function fetchCountries() {
  return fetchJSON(`${API_BASE}/countries`);
}

export function fetchCompanies(filters = {}) {
  const params = new URLSearchParams();
  const cleanValue = (value) => {
    if (value === undefined || value === null) return "";
    const normalized = String(value).trim();
    return /^(all|any)$/i.test(normalized) ? "" : normalized;
  };
  const country = cleanValue(filters.country);
  const sector = cleanValue(filters.sector);
  const countryId = cleanValue(filters.countryId) || (/^\d+$/.test(country) ? country : "");
  const sectorId = cleanValue(filters.sectorId) || (/^\d+$/.test(sector) ? sector : "");
  const supportedFilters = {
    page: filters.page,
    per_page: filters.perPage,
    q: filters.q,
    company_name: filters.companyName,
    region_ids: filters.regionId,
    country_ids: countryId,
    state_ids: filters.stateId,
    city_ids: filters.cityId,
    sector_ids: sectorId,
    industry_ids: filters.industryId,
    verification_status: filters.verificationStatus || (filters.verified ? "verified" : ""),
    country: /^\d+$/.test(country) ? "" : country,
    sector: /^\d+$/.test(sector) ? "" : sector,
  };

  Object.entries(supportedFilters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, String(value));
    }
  });

  const query = params.toString();
  return fetchJSON(`${API_BASE}/companies${query ? `?${query}` : ""}`);
}

export const GOOGLE_MAPS_AUTH_FAILURE = "raymoch:google-maps-auth-failure";
const GOOGLE_MAPS_AUTH_MESSAGE = "Google Maps could not authorize the embedded map.";
let googleMapsLoadingPromise = null;
let googleMapsAuthFailed = false;
let googleMapsAuthHandlerInstalled = false;
let googleMapsLoadAttempt = 0;

export function loadGoogleMapsScript() {
  const key = GOOGLE_MAPS_KEY?.trim();
  if (!key) return Promise.reject(new Error("The embedded map is not configured."));
  if (googleMapsAuthFailed) return Promise.reject(new Error(GOOGLE_MAPS_AUTH_MESSAGE));

  if (!googleMapsAuthHandlerInstalled) {
    googleMapsAuthHandlerInstalled = true;
    const previousHandler = window.gm_authFailure;
    window.gm_authFailure = () => {
      googleMapsAuthFailed = true;
      window.dispatchEvent(new Event(GOOGLE_MAPS_AUTH_FAILURE));
      previousHandler?.();
    };
  }

  if (googleMapsLoadingPromise) return googleMapsLoadingPromise;
  if (window.google?.maps?.Map) return Promise.resolve();

  googleMapsLoadingPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    const callback = `__raymochGoogleMapsReady${++googleMapsLoadAttempt}`;
    const parameters = new URLSearchParams({ key, callback, loading: "async" });
    const onAuthFailure = () => fail(GOOGLE_MAPS_AUTH_MESSAGE);
    const timer = window.setTimeout(() => fail("The embedded map took too long to load."), 15000);

    function cleanup() {
      window.clearTimeout(timer);
      window.removeEventListener(GOOGLE_MAPS_AUTH_FAILURE, onAuthFailure);
      delete window[callback];
    }

    function fail(message) {
      cleanup();
      script.remove();
      reject(new Error(message));
    }

    window.addEventListener(GOOGLE_MAPS_AUTH_FAILURE, onAuthFailure, { once: true });
    window[callback] = () => {
      if (!window.google?.maps?.Map) return fail("Google Maps could not initialize.");
      cleanup();
      resolve();
    };
    script.src = `https://maps.googleapis.com/maps/api/js?${parameters}`;
    script.async = true;
    script.onerror = () => fail("Could not load the embedded Google map.");
    document.head.appendChild(script);
  }).catch((error) => {
    googleMapsLoadingPromise = null;
    throw error;
  });

  return googleMapsLoadingPromise;
}

export function getSessionId() {
  try {
    const key = "raymoch_company_detail_sid";
    let sid = window.localStorage.getItem(key);

    if (!sid) {
      sid = `${Math.random().toString(36).slice(2)}-${Date.now().toString(36)}`;
      window.localStorage.setItem(key, sid);
    }

    return sid;
  } catch {
    return null;
  }
}
