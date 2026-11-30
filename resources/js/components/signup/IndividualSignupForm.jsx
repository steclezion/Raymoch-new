import React, { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import Select from "react-select";
import { CircleAlert, ExternalLink, FileText, ShieldCheck, X } from "lucide-react";
import Tooltip from "@mui/material/Tooltip";
import Dialog from "@mui/material/Dialog";
import DialogContent from "@mui/material/DialogContent";
import { getCountries, getCountryCallingCode, parsePhoneNumberFromString, validatePhoneNumberLength } from "libphonenumber-js/max";
import "./css/SignupBasic.css";

function PasswordHint({ label, text }) {
    return (
        <Tooltip title={text} describeChild>
            <button type="button" className="sbPasswordHint" aria-label={`${label} help`}>
                <CircleAlert size={16} aria-hidden="true" />
            </button>
        </Tooltip>
    );
}

const signupPolicies = {
    terms: {
        title: "Terms of Use",
        href: "/terms",
        icon: FileText,
        sections: [
            ["Your account", "Provide accurate signup information, protect your credentials, and let Raymoch know if you suspect someone else has accessed your account."],
            ["Using Raymoch responsibly", "Use the platform lawfully. Do not misrepresent yourself or a business, submit misleading material, or interfere with platform security."],
            ["Making decisions", "Business information and verification signals help you review opportunities. They do not guarantee performance or investment suitability. Make your own checks before acting."],
        ],
    },
    privacy: {
        title: "Privacy Notice",
        href: "/privacy",
        icon: ShieldCheck,
        sections: [
            ["What Raymoch collects", "During signup, you provide your name, email, display name, phone number, and company name. Raymoch may also collect business information, documents, and activity depending on how you use the service."],
            ["How it is used", "Raymoch uses relevant information to manage and secure accounts, provide services, respond to requests, and prevent misuse. The full notice explains when information may be shared."],
            ["Your choices", "Depending on applicable law, you can ask about your information, request a correction or deletion where available, and withdraw certain permissions."],
        ],
    },
};

function SignupPolicyDialog({ policy, onClose }) {
    const Icon = policy?.icon;
    return (
        <Dialog open={Boolean(policy)} onClose={onClose} fullWidth maxWidth="sm"
            aria-labelledby="signup-policy-title" slotProps={{ paper: { className: "sbPolicyDialog" } }}>
            {policy && (
                <>
                    <header className="sbPolicyHeader">
                        <span className="sbPolicyIcon"><Icon size={21} aria-hidden="true" /></span>
                        <div>
                            <p>Signup summary</p>
                            <h2 id="signup-policy-title">{policy.title}</h2>
                        </div>
                        <Tooltip describeChild title="Close this summary and return to signup.">
                            <button type="button" className="sbPolicyClose" onClick={onClose} aria-label="Close policy summary">
                                <X size={19} aria-hidden="true" />
                            </button>
                        </Tooltip>
                    </header>
                    <DialogContent className="sbPolicyBody" dividers>
                        {policy.sections.map(([title, text]) => (
                            <section key={title}>
                                <h3>{title}</h3>
                                <p>{text}</p>
                            </section>
                        ))}
                    </DialogContent>
                    <footer className="sbPolicyFooter">
                        <a href={policy.href} target="_blank" rel="noopener noreferrer">
                            Read the full {policy.title} <ExternalLink size={15} aria-hidden="true" />
                            <span className="sr-only"> (opens in a new tab)</span>
                        </a>
                    </footer>
                </>
            )}
        </Dialog>
    );
}

const countryNames = new Intl.DisplayNames(["en"], { type: "region" });
const countryOptions = getCountries()
    .map((code) => ({
        code,
        name: countryNames.of(code),
        dial: `+${getCountryCallingCode(code)}`,
    }))
    .sort((a, b) => a.name.localeCompare(b.name));

function isSignupEmailValid(value) {
    const email = value.trim();
    const [local, domain, extra] = email.split("@");
    return email.length <= 255 && local.length <= 64 && extra === undefined &&
        /^[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*$/i.test(local) &&
        Boolean(domain && domain.includes(".") && domain.split(".").every(
            (label) => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(label),
        ));
}

const validName = (value) =>
    [...value.trim()].length <= 100 &&
    /^\p{L}[\p{L}\p{M}]*\.?(?:[ ’'\-]\p{L}[\p{L}\p{M}]*\.?)*$/u.test(value.trim());

function signupPhone(value, country) {
    const phone = parsePhoneNumberFromString(value, { defaultCountry: country, extract: false });
    if (!phone?.isValid() || phone.ext || phone.countryCallingCode !== getCountryCallingCode(country)
        || (phone.country && phone.country !== country)) return null;
    return phone.number;
}

const strongPassword = (password) =>
    [...password].length >= 8 &&
    new TextEncoder().encode(password).length <= 72 &&
    /[A-Z]/.test(password) &&
    /[0-9]/.test(password) &&
    /[^\p{L}\p{N}\s]/u.test(password);

export function validateIndividualSignup(values, phoneCountry, consentRef) {
        if (![values.first_name, values.last_name].every(validName))
            return (toast.error("Enter valid first and last names using letters and standard name punctuation."), false);
        if (!isSignupEmailValid(values.email))
            return (toast.error("Please enter a valid email."), false);

        if (!values.display_name.trim())
            return (toast.error("Please enter a display name."), false);

        if (!strongPassword(values.password))
            return (toast.error("Use at least 8 characters, an uppercase letter, a number, and a special character. Keep the password within 72 bytes."), false);

        if (values.password !== values.confirm_password)
            return (toast.error("Passwords do not match."), false);

        const phone = signupPhone(values.phone, phoneCountry);
        if (!phone)
            return (toast.error("Enter a valid phone number for the selected country."), false);
        if (!values.company_name.trim())
            return (
                toast.error(
                    "Please enter your company name (type N/A if none).",
                ),
                false
            );

        if (!values.consent) {
            toast.error("Please accept the Terms & Privacy to continue.");
            consentRef.current?.focus();
            consentRef.current?.scrollIntoView({
                behavior: "smooth",
                block: "center",
            });
            return false;
        }

        return phone;
}

export default function IndividualSignupForm({ values, set, busy, sendOtp, phoneCountry, setPhoneCountry, consentRef, R, planLabel }) {
    const [showPass, setShowPass] = useState(false);
    const [showPass2, setShowPass2] = useState(false);
    const [passwordTouched, setPasswordTouched] = useState(false);
    const [confirmationTouched, setConfirmationTouched] = useState(false);
    const [touched, setTouched] = useState({});
    const markTouched = (field) => setTouched((current) => ({ ...current, [field]: true }));
    const [emailCheck, setEmailCheck] = useState(null);
    const [emailCheckAttempt, setEmailCheckAttempt] = useState(0);
    const email = values.email.trim();
    const emailValid = isSignupEmailValid(email);
    const emailStatus = emailValid && emailCheck?.email === email ? emailCheck.status : null;
    const emailPending = emailValid && !emailStatus;
    const emailTaken = emailStatus === "taken";
    const emailCheckUnavailable = emailStatus === "unavailable";
    const showEmailError = emailTaken || (!emailValid && (touched.email || Boolean(values.email)));
    const namesValid = [values.first_name, values.last_name].every(validName);
    const phoneValid = Boolean(signupPhone(values.phone, phoneCountry));
    const showPhoneError = !phoneValid && (touched.phone || Boolean(values.phone));
    const phoneLength = showPhoneError && values.phone.trim()
        ? validatePhoneNumberLength(values.phone, phoneCountry) : null;
    const phoneError = !values.phone.trim()
        ? "Enter your phone number."
        : phoneLength === "TOO_SHORT" ? "Too few digits for the selected country."
          : phoneLength === "TOO_LONG" ? "Too many digits for the selected country."
            : "Enter a valid phone number for the selected country.";

    const emailCheckUrl = R.auth?.check_email ?? "/auth/check-email";
    const csrf = R.csrf;
    useEffect(() => {
        if (!emailValid) {
            setEmailCheck(null);
            return;
        }
        const controller = new AbortController();
        const timer = window.setTimeout(async () => {
            try {
                const response = await fetch(emailCheckUrl, {
                    method: "POST",
                    credentials: "same-origin",
                    signal: controller.signal,
                    headers: {
                        Accept: "application/json",
                        "Content-Type": "application/json",
                        "X-CSRF-TOKEN": document.querySelector('meta[name="csrf-token"]')?.content || csrf || "",
                    },
                    body: JSON.stringify({ email }),
                });
                if (!response.ok) throw new Error("Email check unavailable");
                const { taken } = await response.json();
                if (typeof taken !== "boolean") throw new Error("Invalid email check response");
                if (!controller.signal.aborted) setEmailCheck({ email, status: taken ? "taken" : "available" });
            } catch {
                if (!controller.signal.aborted) setEmailCheck({ email, status: "unavailable" });
            }
        }, 450);
        return () => {
            window.clearTimeout(timer);
            controller.abort();
        };
    }, [email, emailValid, emailCheckUrl, csrf, emailCheckAttempt]);
    const passwordValid = strongPassword(values.password);
    const confirmationMatches = Boolean(values.confirm_password) && values.password === values.confirm_password;
    const showPasswordError = !passwordValid && (passwordTouched || Boolean(values.password));
    const showConfirmationError = !confirmationMatches && (confirmationTouched || Boolean(values.confirm_password));
    const blockedReason = busy ? "A verification code is being sent."
        : !namesValid ? "Enter valid first and last names."
          : !emailValid ? "Enter a valid email address."
            : emailPending ? "Checking whether this email can be used."
              : emailTaken ? "This email is already registered."
                : emailCheckUnavailable ? "Retry the email availability check to continue."
                : !passwordValid ? "Enter a password that meets all the requirements."
                  : !confirmationMatches ? "Repeat your password exactly."
                    : !phoneValid ? "Enter a valid phone number for the selected country."
                      : "";
    const submitDisabled = Boolean(blockedReason);
    const submitHint = blockedReason || "Validate your details and email a verification code.";
    const [openPolicy, setOpenPolicy] = useState(null);
    const selectedCC = countryOptions.find((option) => option.code === phoneCountry);
    const selectStyles = useMemo(
        () => ({
            control: (base, state) => ({
                ...base,
                minHeight: 48,
                height: 48,
                borderRadius: 10,
                borderColor: state.isFocused
                    ? "rgba(3,40,174,.55)"
                    : "rgba(6,49,34,.35)",
                boxShadow: state.isFocused
                    ? "0 0 0 4px rgba(3,40,174,.15)"
                    : "none",
                backgroundColor: "#fff",
                cursor: "pointer",
            }),
            valueContainer: (base) => ({ ...base, padding: "0 12px" }),
            input: (base) => ({ ...base, margin: 0, padding: 0 }),
            singleValue: (base) => ({
                ...base,
                fontWeight: 700,
                color: "#0f172a",
            }),
            placeholder: (base) => ({
                ...base,
                color: "#64748b",
                fontWeight: 700,
            }),
            indicatorsContainer: (base) => ({ ...base, height: 48 }),
            menu: (base) => ({
                ...base,
                zIndex: 50,
                borderRadius: 12,
                overflow: "hidden",
            }),
            option: (base, state) => ({
                ...base,
                padding: "10px 12px",
                fontWeight: 700,
                backgroundColor: state.isSelected
                    ? "#eef2ff"
                    : state.isFocused
                      ? "#f1f5ff"
                      : "#fff",
                color: "#0f172a",
            }),
        }),
        [],
    );
    return (
        <>
        <form
            noValidate
            onSubmit={(event) => {
                if (submitDisabled) event.preventDefault();
                else sendOtp(event);
            }}
            className="sbForm"
            autoComplete="on"
        >
            {/* ✅ ONE consistent grid */}
            <div className="grid2">
                {[
                    ["first_name", "First name", "given-name"],
                    ["last_name", "Last name", "family-name"],
                ].map(([field, label, autoComplete]) => {
                    const invalid = !validName(values[field]) && (touched[field] || Boolean(values[field]));
                    const errorId = `b-${field}-error`;
                    return (
                        <div className="field" key={field}>
                            <label htmlFor={`b-${field}`}>{label}</label>
                            <input
                                id={`b-${field}`}
                                className="input"
                                type="text"
                                name={field}
                                autoComplete={autoComplete}
                                placeholder={label}
                                maxLength={100}
                                value={values[field]}
                                onChange={set(field)}
                                onBlur={() => markTouched(field)}
                                aria-invalid={invalid || undefined}
                                aria-describedby={invalid ? errorId : undefined}
                                required
                            />
                            {invalid && <p className="sbFieldError" id={errorId}>
                                {values[field].trim()
                                    ? "Use letters, spaces, apostrophes, hyphens, or periods."
                                    : `Enter your ${label.toLowerCase()}.`}
                            </p>}
                        </div>
                    );
                })}
    
                <div className="field">
                    <label htmlFor="b-email">Email</label>
                    <input
                        id="b-email"
                        className="input"
                        type="email"
                        name="email"
                        autoComplete="email"
                        placeholder="name@example.com"
                        value={values.email}
                        onChange={set("email")}
                        onBlur={() => markTouched("email")}
                        maxLength={255}
                        aria-invalid={showEmailError || undefined}
                        aria-describedby={showEmailError ? "b-email-error" : undefined}
                        required
                    />
                    {emailPending && <small role="status">Checking email availability…</small>}
                    {emailCheckUnavailable && (
                        <div className="sbConsentLinks">
                            <small role="status">Could not check email availability.</small>
                            <Tooltip describeChild title="Check this email address again.">
                                <button type="button" onClick={() => {
                                    setEmailCheck(null);
                                    setEmailCheckAttempt((attempt) => attempt + 1);
                                }}>Retry</button>
                            </Tooltip>
                        </div>
                    )}
                    {showEmailError && (
                        <p className="sbFieldError" id="b-email-error">
                            {emailTaken ? "This email is already registered."
                                : values.email.trim() ? "Enter a valid email address, such as name@example.com." : "Enter your email address."}
                        </p>
                    )}
                </div>
    
                <div className="field">
                    <label htmlFor="b-username">
                        Display name
                    </label>
                    <input
                        id="b-username"
                        className="input"
                        type="text"
                        name="nickname"
                        autoComplete="nickname"
                        placeholder="@handle"
                        value={values.display_name}
                        onChange={set("display_name")}
                        required
                    />
                </div>
    
                <div className="field">
                    <div className="sbPasswordLabel">
                        <label htmlFor="b-pass">Password</label>
                        <PasswordHint label="Password" text="8+ characters, including A–Z, 0–9, and a symbol" />
                    </div>
                    <div className="inputWrap">
                        <input
                            id="b-pass"
                            className="input"
                            type={
                                showPass
                                    ? "text"
                                    : "password"
                            }
                            name="password"
                            autoComplete="new-password"
                            value={values.password}
                            onChange={set("password")}
                            onBlur={() => setPasswordTouched(true)}
                            aria-invalid={showPasswordError || undefined}
                            aria-describedby={showPasswordError ? "b-pass-error" : undefined}
                            required
                        />
                        <Tooltip describeChild title={showPass ? "Hide the characters in your password." : "Show the characters in your password."}>
                            <button
                                type="button"
                                className="revealBtn"
                                aria-label={
                                    showPass
                                        ? "Hide password"
                                        : "Show password"
                                }
                                onClick={() =>
                                    setShowPass((v) => !v)
                                }
                            >
                                <svg
                                    width="22"
                                    height="22"
                                    viewBox="0 0 24 24"
                                    aria-hidden="true"
                                >
                                    <path
                                        d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12Z"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="1.5"
                                    />
                                    <circle
                                        cx="12"
                                        cy="12"
                                        r="3"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="1.5"
                                    />
                                </svg>
                            </button>
                        </Tooltip>
                    </div>
                    {showPasswordError && (
                        <p className="sbFieldError" id="b-pass-error">
                            {values.password
                                ? "Use at least 8 characters, including an uppercase letter, a number, and a symbol. Maximum 72 bytes."
                                : "Enter a password."}
                        </p>
                    )}
                </div>
    
                <div className="field">
                    <div className="sbPasswordLabel">
                        <label htmlFor="b-pass2">Confirm password</label>
                        <PasswordHint label="Confirm password" text="Re-enter your password" />
                    </div>
                    <div className="inputWrap">
                        <input
                            id="b-pass2"
                            className="input"
                            type={
                                showPass2
                                    ? "text"
                                    : "password"
                            }
                            name="password_confirmation"
                            autoComplete="new-password"
                            value={values.confirm_password}
                            onChange={set(
                                "confirm_password",
                            )}
                            onBlur={() => setConfirmationTouched(true)}
                            aria-invalid={showConfirmationError || undefined}
                            aria-describedby={showConfirmationError ? "b-pass2-error" : undefined}
                            required
                        />
                        <Tooltip describeChild title={showPass2 ? "Hide the characters in your confirmation password." : "Show the characters in your confirmation password."}>
                            <button
                                type="button"
                                className="revealBtn"
                                aria-label={
                                    showPass2
                                        ? "Hide password"
                                        : "Show password"
                                }
                                onClick={() =>
                                    setShowPass2((v) => !v)
                                }
                            >
                                <svg
                                    width="22"
                                    height="22"
                                    viewBox="0 0 24 24"
                                    aria-hidden="true"
                                >
                                    <path
                                        d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12Z"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="1.5"
                                    />
                                    <circle
                                        cx="12"
                                        cy="12"
                                        r="3"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="1.5"
                                    />
                                </svg>
                            </button>
                        </Tooltip>
                    </div>
                    {showConfirmationError && (
                        <p className="sbFieldError" id="b-pass2-error">
                            {values.confirm_password ? "Passwords do not match." : "Confirm your password."}
                        </p>
                    )}
                </div>
    
                <div className="field">
                    <label htmlFor="b-phone">
                        Phone number
                    </label>
    
                    {/* ✅ phone layout matches CSS class names */}
                    <div className="phoneRow">
                        <div className="phoneDial">
                            <Select
                                classNamePrefix="rs"
                                options={countryOptions}
                                value={selectedCC}
                                onChange={(option) => setPhoneCountry(option.code)}
                                getOptionValue={(option) => option.code}
                                getOptionLabel={(option) => `${option.name} (${option.dial})`}
                                isSearchable
                                menuPlacement="auto"
                                placeholder="Country code"
                                noOptionsMessage={() =>
                                    "No codes found"
                                }
                                styles={selectStyles}
                                aria-label="Country telephone code"
                            />
                        </div>
    
                        <div className="phoneNum">
                            <input
                                id="b-phone"
                                className="input"
                                inputMode="tel"
                                autoComplete="tel-national"
                                name="phone"
                                type="tel"
                                placeholder="555 555 5555"
                                value={values.phone}
                                onChange={set("phone")}
                                onBlur={() => markTouched("phone")}
                                aria-invalid={showPhoneError || undefined}
                                aria-describedby={showPhoneError ? "b-phone-error" : undefined}
                                required
                            />
                        </div>
                    </div>
                    {showPhoneError && <p className="sbFieldError" id="b-phone-error">{phoneError}</p>}
                </div>
    
                <div className="field">
                    <label htmlFor="b-company">
                        Company name
                    </label>
                    <input
                        id="b-company"
                        className="input"
                        type="text"
                        name="organization"
                        autoComplete="organization"
                        placeholder="Your company or N/A"
                        value={values.company_name}
                        onChange={set("company_name")}
                        required
                    />
                </div>
            </div>
    
            <div className="consent sbConsent">
                <input
                    id="b-consent"
                    type="checkbox"
                    checked={values.consent}
                    onChange={set("consent")}
                    ref={consentRef}
                    aria-describedby="b-consent-description"
                    required
                />
                <div>
                    <label htmlFor="b-consent">I agree to the Terms of Use and acknowledge the Privacy Notice.</label>
                    <p id="b-consent-description">
                        Review the rules for using Raymoch and how your information is handled.
                    </p>
                    <div className="sbConsentLinks">
                        <Tooltip describeChild title="Read a summary of the rules for using Raymoch.">
                            <button type="button" aria-haspopup="dialog" onClick={() => setOpenPolicy("terms")}>Terms of Use</button>
                        </Tooltip>
                        <Tooltip describeChild title="Read a summary of how Raymoch handles your information.">
                            <button type="button" aria-haspopup="dialog" onClick={() => setOpenPolicy("privacy")}>Privacy Notice</button>
                        </Tooltip>
                    </div>
                </div>
            </div>
    
            <div className="actions">
                <Tooltip describeChild title={submitHint}>
                    <span className="sbActionTooltipTarget" tabIndex={submitDisabled ? 0 : undefined}>
                        <button
                            type="submit"
                            className="btn btnPrimary cta"
                            disabled={submitDisabled}
                        >
                            {busy
                                ? "Sending Code…"
                                : `Create ${planLabel} Account`}
                        </button>
                    </span>
                </Tooltip>
    
                <div className="subtle">
                    Wrong Turn?{" "}
                    <a href={R.signup?.index ?? "/signup"}>
                        Choose another role
                    </a>
                </div>
            </div>
        </form>
            <SignupPolicyDialog policy={signupPolicies[openPolicy]} onClose={() => setOpenPolicy(null)} />
        </>
    );
}
