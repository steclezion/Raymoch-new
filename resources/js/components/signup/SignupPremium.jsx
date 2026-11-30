// resources/js/pages/SignupPremium.jsx
import React, { useEffect, useMemo, useRef, useState } from "react";
import Header from "./Header.jsx";
import Footer from "./Footer.jsx";

import { loadStripe } from "@stripe/stripe-js";
import {
    Elements,
    CardElement,
    useElements,
    useStripe,
} from "@stripe/react-stripe-js";

import { Toaster, toast } from "sonner";
import Tooltip from "@mui/material/Tooltip";
import { ArrowLeft } from "lucide-react";
import IndividualSignupForm, { validateIndividualSignup } from "./IndividualSignupForm.jsx";

const stripePromise = loadStripe(import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY);

function PremiumForm({ routes }) {
    const R = routes || (typeof window !== "undefined" ? window.ROUTES : {});
    const csrf =
        document
            .querySelector('meta[name="csrf-token"]')
            ?.getAttribute("content") ||
        R.csrf ||
        "";

    const [values, setValues] = useState({
        first_name: "",
        last_name: "",
        phone: "",
        email: "",
        display_name: "",
        password: "",
        confirm_password: "",
        company_name: "N/A",
        consent: false,
        plan: "premium",
    });

    const [busy, setBusy] = useState(false);
    const [step, setStep] = useState("form"); // form | otp | pay

    // Terms/Privacy modals
    const consentRef = useRef(null);
    const [phoneCountry, setPhoneCountry] = useState("US");

    // OTP
    const [otp, setOtp] = useState(["", "", "", "", "", ""]);
    const otpRefs = useMemo(
        () => Array.from({ length: 6 }).map(() => React.createRef()),
        []
    );

    const [expiresAt, setExpiresAt] = useState(null);
    const [countdown, setCountdown] = useState(300);

    // Billing for $9 charge
    const [billing, setBilling] = useState({
        name: "",
        email: "",
        phone: "",
        address_line1: "",
        address_line2: "",
        city: "",
        state: "",
        postal_code: "",
        country: "US",
    });

    const setBillingField = (k) => (e) =>
        setBilling((s) => ({ ...s, [k]: e.target.value }));

    useEffect(() => {
        if (step === "pay") {
            setBilling((s) => ({
                ...s,
                name: s.name || `${values.first_name.trim()} ${values.last_name.trim()}`,
                email: s.email || values.email,
            }));
        }
    }, [step, values.first_name, values.last_name, values.email]);

    const set = (k) => (e) => {
        const v = k === "consent" ? e.target.checked : e.target.value;
        setValues((s) => ({ ...s, [k]: v }));
    };


    // Countdown for OTP
    useEffect(() => {
        let t;
        if (step === "otp" && expiresAt) {
            const tick = () => {
                const now = Math.floor(Date.now() / 1000);
                const remaining = Math.max(0, expiresAt - now);
                setCountdown(remaining);

                if (remaining === 0) {
                    toast.error("Code expired. Reloading…");
                    setTimeout(() => window.location.reload(), 900);
                } else {
                    t = setTimeout(tick, 1000);
                }
            };
            tick();
        }
        return () => clearTimeout(t);
    }, [step, expiresAt]);

    // ===== STEP 1 — send OTP =====
    const sendOtp = async (e) => {
        e.preventDefault();
        if (busy) return;
        const phone = validateIndividualSignup(values, phoneCountry, consentRef);
        if (!phone) return;

        setBusy(true);
        try {
            const res = await fetch(
                R.signup?.premium?.send_otp ?? "/signup/premium/send-otp",
                {
                    method: "POST",
                    headers: {
                        "X-CSRF-TOKEN": csrf,
                        Accept: "application/json",
                        "Content-Type": "application/json",
                    },
                    credentials: "same-origin",
                    body: JSON.stringify({
                        first_name: values.first_name.trim(), last_name: values.last_name.trim(),
                        email: values.email.trim(), display_name: values.display_name.trim(),
                        password: values.password, password_confirmation: values.confirm_password,
                        phone, company_name: values.company_name.trim(), consent: values.consent,
                        plan: "premium",
                    }),
                }
            );

            const json = await res.json().catch(() => ({}));

            if (res.ok && json.ok) {
                toast.success("Verification code sent to email.");
                const ts = json.expires
                    ? Math.floor(new Date(json.expires).getTime() / 1000)
                    : Math.floor(Date.now() / 1000) + 300;

                setExpiresAt(ts);
                setCountdown(ts - Math.floor(Date.now() / 1000));
                setStep("otp");

                setTimeout(() => otpRefs[0]?.current?.focus(), 50);
            } else {
                toast.error(json?.message || "Unable to send code.");
            }
        } catch {
            toast.error("Network error. Please try again.");
        } finally {
            setBusy(false);
        }
    };

    // OTP behaviors
    const onOtpChange = (i) => (e) => {
        const val = e.target.value.replace(/\D/g, "").slice(0, 1);
        const next = [...otp];
        next[i] = val;
        setOtp(next);

        if (val && i < 5) otpRefs[i + 1]?.current?.focus();
        if (next.join("").length === 6) verifyOtp(next.join(""));
    };

    const onOtpKeyDown = (i) => (e) => {
        const key = e.key;

        if (key === "Backspace") {
            if (!otp[i] && i > 0) {
                otpRefs[i - 1]?.current?.focus();
            } else {
                const next = [...otp];
                next[i] = "";
                setOtp(next);
            }
        } else if (key === "ArrowLeft" && i > 0) {
            otpRefs[i - 1]?.current?.focus();
            e.preventDefault();
        } else if (key === "ArrowRight" && i < 5) {
            otpRefs[i + 1]?.current?.focus();
            e.preventDefault();
        }

    };

    const onOtpPaste = (e) => {
        const pasted = (e.clipboardData.getData("text") || "")
            .replace(/\D/g, "")
            .slice(0, 6);

        if (!pasted) return;

        e.preventDefault();
        const arr = pasted.split("").concat(Array(6).fill("")).slice(0, 6);
        setOtp(arr);

        const idx = Math.min(5, pasted.length - 1);
        setTimeout(() => otpRefs[idx]?.current?.focus(), 10);
        if (pasted.length === 6) verifyOtp(pasted);
    };

    // ===== STEP 2 — verify OTP =====
    const verifyOtp = async (code = otp.join("")) => {
        if (busy) return;
        if (code.length !== 6) {
            toast.error("Enter the 6-digit code.");
            return;
        }

        setBusy(true);
        try {
            const res = await fetch(
                R.signup?.premium?.verify_otp ?? "/signup/premium/verify-otp",
                {
                    method: "POST",
                    headers: {
                        "X-CSRF-TOKEN": csrf,
                        Accept: "application/json",
                        "Content-Type": "application/json",
                    },
                    credentials: "same-origin",
                    body: JSON.stringify({ code, email: values.email.trim() }),
                }
            );

            const json = await res.json().catch(() => ({}));

            if (res.ok && json.ok) {
                toast.success(
                    "Email verified. Enter card to activate premium."
                );
                setStep("pay");
            } else {
                toast.error(json?.message || "Invalid code.");
            }
        } catch {
            toast.error("Network error. Please try again.");
        } finally {
            setBusy(false);
        }
    };

    // ===== STEP 3 — payment (one-time $9 charge) =====
    const stripe = useStripe();
    const elements = useElements();

    const handlePay = async () => {
        if (!stripe || !elements) return;

        if (
            !billing.name ||
            !billing.email ||
            !billing.postal_code ||
            !billing.country
        ) {
            toast.error(
                "Please complete required billing fields (Name, Email, Postal, Country)."
            );
            return;
        }

        setBusy(true);
        try {
            // 1) Create a $9 PaymentIntent on server
            const piRes = await fetch(
                R.payment?.create_payment_intent ??
                    "/payment/create-payment-intent",
                {
                    method: "POST",
                    headers: {
                        "X-CSRF-TOKEN": csrf,
                        Accept: "application/json",
                        "Content-Type": "application/json",
                    },
                    credentials: "same-origin",
                    body: JSON.stringify({
                        amount: 900,
                        currency: "usd",
                        receipt_email: billing.email,
                        metadata: {
                            plan: "premium",
                            signup_email: values.email,
                        },
                    }),
                }
            );

            const piJson = await piRes.json().catch(() => ({}));
            if (!piRes.ok || !piJson.client_secret) {
                throw new Error(piJson?.message || "Unable to start payment.");
            }

            // 2) Confirm the card with full billing details
            const card = elements.getElement(CardElement);
            const { error, paymentIntent } = await stripe.confirmCardPayment(
                piJson.client_secret,
                {
                    payment_method: {
                        card,
                        billing_details: {
                            name: billing.name,
                            email: billing.email,
                            phone: billing.phone || undefined,
                            address: {
                                line1: billing.address_line1 || undefined,
                                line2: billing.address_line2 || undefined,
                                city: billing.city || undefined,
                                state: billing.state || undefined,
                                postal_code: billing.postal_code,
                                country: billing.country,
                            },
                        },
                    },
                }
            );

            if (error)
                throw new Error(error.message || "Card confirmation failed");
            if (!paymentIntent || paymentIntent.status !== "succeeded") {
                throw new Error("Payment not captured.");
            }

            // 3) Finalize premium signup/upgrade
            const finalRes = await fetch(
                R.signup?.premium?.complete ?? "/signup/premium/complete",
                {
                    method: "POST",
                    headers: {
                        "X-CSRF-TOKEN": csrf,
                        Accept: "application/json",
                        "Content-Type": "application/json",
                    },
                    credentials: "same-origin",
                    body: JSON.stringify({
                        name: `${values.first_name.trim()} ${values.last_name.trim()}`,
                        email: values.email,
                        display_name: values.display_name,
                        company_name: values.company_name,
                        password: values.password,
                        plan: "premium",
                        stripe_payment_intent: paymentIntent.id,
                    }),
                }
            );

            const finalJson = await finalRes.json().catch(() => ({}));
            if (!finalRes.ok || !finalJson.ok) {
                throw new Error(
                    finalJson?.message || "Could not finalize premium account."
                );
            }

            toast.success("Payment received. Premium activated!");
            setTimeout(() => {
                window.location.assign(finalJson.redirect || "/dashboard");
            }, 700);
        } catch (err) {
            toast.error(err?.message || "Payment error.");
        } finally {
            setBusy(false);
        }
    };

    const mm = String(Math.floor(countdown / 60)).padStart(2, "0");
    const ss = String(countdown % 60).padStart(2, "0");

    return (
        <>
            <style>{css}</style>
            

            <Header routes={R} />

            {/* ✅ Sonner Toaster */}
            <Toaster
                position="top-right"
                richColors
                closeButton
                expand={false}
                toastOptions={{ duration: 3500 }}
            />

            <div className="page sb-page">
                <main>
                    <section className="card">
                        <div className="cardHeader">
                            <h1>Premium Account</h1>
                            <Tooltip describeChild title="Return to the previous page.">
                                <button type="button" className="sbBackButton" onClick={() => window.history.back()} aria-label="Go back">
                                    <ArrowLeft size={22} aria-hidden="true" />
                                </button>
                            </Tooltip>
                        </div>

                        {step === "form" && (
                            <IndividualSignupForm
                                values={values} set={set} busy={busy} sendOtp={sendOtp}
                                phoneCountry={phoneCountry} setPhoneCountry={setPhoneCountry}
                                consentRef={consentRef} R={R} planLabel="Premium"
                            />
                        )}

                        {step === "otp" && (
                            <div className="otpWrap">
                                <h2 className="otpTitle">Email Verification</h2>
                                <p className="muted">
                                    Enter the 6-digit code sent to{" "}
                                    <strong>{values.email}</strong>.
                                </p>

                                <div className="otpInputs" onPaste={onOtpPaste}>
                                    {otp.map((d, i) => (
                                        <input
                                            key={i}
                                            ref={otpRefs[i]}
                                            className="otpBox"
                                            inputMode="numeric"
                                            type="text"
                                            maxLength={1}
                                            value={d}
                                            onChange={onOtpChange(i)}
                                            onKeyDown={onOtpKeyDown(i)}
                                        />
                                    ))}
                                </div>

                                <div className="otpMeta">
                                    <div className="timer">
                                        Expires in:{" "}
                                        <strong>
                                            {mm}:{ss}
                                        </strong>
                                    </div>
                                    <Tooltip describeChild title="Check your six-digit email code and continue to payment.">
                                        <span className="sbActionTooltipTarget">
                                            <button
                                                type="button"
                                                className="cta ghost"
                                                disabled={busy || countdown === 0}
                                                onClick={() => verifyOtp()}
                                            >
                                                {busy ? "Verifying…" : "Verify Code"}
                                            </button>
                                        </span>
                                    </Tooltip>
                                </div>
                            </div>
                        )}

                        {step === "pay" && (
                            <div style={{ marginTop: 8 }}>
                                <h2 className="otpTitle">
                                    Card for Premium (one-time $9.00)
                                </h2>
                                <p className="muted">
                                    We’ll charge $9.00 now to activate your
                                    premium account.
                                </p>

                                <div className="row">
                                    <div>
                                        <label>Cardholder name</label>
                                        <input
                                            className="input"
                                            value={billing.name}
                                            onChange={setBillingField("name")}
                                            required
                                        />
                                    </div>
                                    <div>
                                        <label>Billing email</label>
                                        <input
                                            className="input"
                                            type="email"
                                            value={billing.email}
                                            onChange={setBillingField("email")}
                                            required
                                        />
                                    </div>
                                </div>

                                <div className="row">
                                    <div>
                                        <label>Billing phone (optional)</label>
                                        <input
                                            className="input"
                                            value={billing.phone}
                                            onChange={setBillingField("phone")}
                                        />
                                    </div>
                                    <div>
                                        <label>Country</label>
                                        <input
                                            className="input"
                                            value={billing.country}
                                            onChange={setBillingField(
                                                "country"
                                            )}
                                            placeholder="US"
                                            required
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label>Address line 1</label>
                                    <input
                                        className="input"
                                        value={billing.address_line1}
                                        onChange={setBillingField(
                                            "address_line1"
                                        )}
                                    />
                                </div>

                                <div>
                                    <label>Address line 2</label>
                                    <input
                                        className="input"
                                        value={billing.address_line2}
                                        onChange={setBillingField(
                                            "address_line2"
                                        )}
                                    />
                                </div>

                                <div className="row">
                                    <div>
                                        <label>City</label>
                                        <input
                                            className="input"
                                            value={billing.city}
                                            onChange={setBillingField("city")}
                                        />
                                    </div>
                                    <div>
                                        <label>State/Region</label>
                                        <input
                                            className="input"
                                            value={billing.state}
                                            onChange={setBillingField("state")}
                                        />
                                    </div>
                                </div>

                                <div className="row">
                                    <div>
                                        <label>Postal code</label>
                                        <input
                                            className="input"
                                            value={billing.postal_code}
                                            onChange={setBillingField(
                                                "postal_code"
                                            )}
                                            required
                                        />
                                    </div>
                                    <div>
                                        <label>Card</label>
                                        <div
                                            className="input"
                                            style={{ padding: 12 }}
                                        >
                                            <CardElement
                                                options={{
                                                    hidePostalCode: true,
                                                }}
                                            />
                                        </div>
                                    </div>
                                </div>

                                <div
                                    className="actions"
                                    style={{ marginTop: 12 }}
                                >
                                    <Tooltip describeChild title="Pay $9 to activate your Premium account.">
                                        <span className="sbActionTooltipTarget">
                                            <button
                                                type="button"
                                                className="cta"
                                                onClick={handlePay}
                                                disabled={busy || !stripe}
                                            >
                                                {busy
                                                    ? "Processing…"
                                                    : "Pay $9.00 & Activate"}
                                            </button>
                                        </span>
                                    </Tooltip>
                                </div>
                            </div>
                        )}
                    </section>
                </main>

                <Footer routes={R} />
            </div>

        </>
    );
}

export default function SignupPremium(props) {
    return (
        <Elements stripe={stripePromise}>
            <PremiumForm {...props} />
        </Elements>
    );
}

/* ================== INLINE CSS (page styles) ================== */
const css = `

:root{
  --brand-blue:#0328aeed;
  --brand-blue-700:#213bb1;
  --brand-blue-500:#041b64;
  --ink:#101114;
  --bg:#fafafa;
  --border:#e8e8ee;
  --card:#fff;
  --shadow:0 4px 16px rgba(10,42,107,.06);
  --footer-bg:#0b1020;
  --radius:16px;
}

html, body { height:100%; }
*{
  box-sizing:border-box;
  margin:0;
  padding:0;
  font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;
}

.page{
  min-height:100dvh;
  background:var(--bg);
  color:var(--ink);
}

/* Header (same classes as Header.jsx) */
.header{
  height:80px;
  background:#fff;
  border-bottom:1px solid var(--border);
  display:flex;
  align-items:center;
  justify-content:space-between;
  padding:0 24px;
  position:relative;
  flex-shrink:0;
}
.brand{ display:flex; align-items:center; gap:10px; color:var(--brand-blue); text-decoration:none; }
.brand svg{ width:26px; height:26px; display:block; }
.brand span{ font-weight:900; font-size:1.3rem; letter-spacing:.2px; color:var(--brand-blue); }
.iconbtn{ background:transparent; border:0; cursor:pointer; padding:6px; border-radius:8px; display:flex; align-items:center; justify-content:center; position:relative; }
.iconbtn:hover{ background:#f2f4ff; }

/* Main: center card & keep space for fixed footer */
.page > main{
  min-height: calc(100dvh - 80px); /* header is 80px */
  display:flex;
  align-items:center;
  justify-content:center;
  padding:24px;
  padding-bottom: 92px; /* reserve space so footer doesn't cover content */
}

/* Card */
.card{
  background:var(--card);
  border:1px solid var(--border);
  box-shadow:var(--shadow);
  border-radius:var(--radius);
  padding:32px 36px;
  width:100%;
  max-width:820px;
  transition: box-shadow .2s ease, border-color .2s ease;
}
.card:hover{
  border-color:#d9e1ff !important;
  box-shadow:0 10px 28px rgba(10,42,107,.10) !important;
}
.card:focus-within{
  background: var(--card) !important;
  outline:none !important;
}

.cardHeader{
  display:flex;
  align-items:center;
  justify-content:space-between;
  margin-bottom:16px;
}
.cardHeader h1{
  font-size:1.9rem;
  font-weight:900;
  color:#063122;
}
.backBtn{
  background:transparent;
  border:1px solid #d9e1ff;
  color:#041b64;
  font-weight:700;
  border-radius:10px;
  padding:8px 14px;
  cursor:pointer;
  transition:background .25s ease, border-color .25s ease;
}
.backBtn:hover{ background:#eef3ff; border-color:#c9d4ff; }

/* Form */
.row{
  display:grid;
  grid-template-columns:1fr 1fr;
  gap:16px;
  margin-top:6px;
}
@media (max-width:720px){ .row{ grid-template-columns:1fr; } }

label{
  font-weight:700;
  font-size:.95rem;
  display:block;
  margin-top:4px;
}
.input{
  width:100%;
  padding:14px 16px;
  border:1px solid #063122;
  border-radius:10px;
  margin:8px 0 16px;
  font-size:15px;
  background:#fff;
}
.input:focus{
  outline:none;
  box-shadow:0 0 0 3px rgba(3,40,174,.25);
}

/* Consent */
.consent{ display:flex; gap:10px; margin:10px 0 16px; }
.consent input{ width:18px; height:18px; margin-top:3px; }

/* Actions */
.actions{ display:flex; gap:12px; align-items:center; margin-top:6px; }
button.cta{
  padding:14px 18px;
  border:0;
  border-radius:12px;
  background:linear-gradient(135deg,var(--brand-blue-700),var(--brand-blue-500));
  color:#fff;
  font-weight:800;
  font-size:15px;
  cursor:pointer;
}
button.cta[disabled]{ opacity:.7; cursor:not-allowed; }
button.cta.ghost{ background:#f5f8ff; color:#041b64; border:1px solid #d9e1ff; }

.muted{ color:#475569; margin-bottom:12px; }

/* OTP */
.otpWrap{ margin-top:6px; }
.otpTitle{ font-size:1.25rem; font-weight:900; color:#063122; margin-bottom:6px; }
.otpInputs{ display:flex; gap:10px; justify-content:center; margin:14px 0 10px; }
.otpBox{
  width:46px;
  height:52px;
  text-align:center;
  font-weight:900;
  font-size:20px;
  border:1px solid #cbd5e1;
  border-radius:10px;
  background:#fff;
}
.otpBox:focus{ outline:none; box-shadow:0 0 0 3px rgba(3,40,174,.25); }
.otpMeta{ display:flex; align-items:center; justify-content:space-between; gap:12px; }
.timer{ font-weight:800; }

@media (max-width:600px){
  .otpMeta{ flex-direction:column; }
}

/* Password reveal buttons */
.inputWrap{ position:relative; }
.revealBtn{
  position:absolute;
  right:10px;
  top:50%;
  transform:translateY(-50%);
  border:0;
  background:transparent;
  cursor:pointer;
  padding:4px;
  border-radius:8px;
}
.revealBtn:hover{ background:#eef2ff; }

  /* Footer */
.ft{
  margin-top: auto;
  background: var(--footer-bg);
  color:#cbd5e1;
  font-size:.9rem;
  padding:12px 24px;
  display:flex;
  justify-content:space-between;
  align-items:center;
  border-top:1px solid #1f2937;
  flex-shrink:0;
}

.ft a{ color:#cbd5e1; margin-left:14px; text-decoration:none; }
.ft a:hover{ text-decoration:underline; }

@media (max-width:600px){
  .ft{ flex-direction:column; text-align:center; gap:6px; }
}
`;

/* ================== INLINE CSS (modal styles) ================== */
