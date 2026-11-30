// resources/js/pages/SignupBasic.jsx
import React, { useEffect, useRef, useState } from "react";
import { Toaster, toast } from "sonner";
import { ArrowLeft } from "lucide-react";
import Tooltip from "@mui/material/Tooltip";

import Header from "./Header.jsx";
import Footer from "./Footer.jsx";
import IndividualSignupForm, { validateIndividualSignup } from "./IndividualSignupForm.jsx";
import "./css/SignupBasic.css";

export default function SignupBasic({ routes }) {
    const R =
        routes || (typeof window !== "undefined" ? window.ROUTES : {}) || {};

    const [values, setValues] = useState({
        first_name: "",
        last_name: "",
        email: "",
        display_name: "",
        password: "",
        confirm_password: "",
        phone: "",
        company_name: "N/A",
        consent: false,
    });

    const [busy, setBusy] = useState(false);
    const [step, setStep] = useState("form"); // "form" | "otp"
    const consentRef = useRef(null);


    // OTP state
    const [otp, setOtp] = useState(["", "", "", "", "", ""]);
    const otpRefs = useRef(Array.from({ length: 6 }, () => React.createRef()));
    const [expiresAt, setExpiresAt] = useState(null);
    const [countdown, setCountdown] = useState(300);

    const [phoneCountry, setPhoneCountry] = useState("US");
    // countdown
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

    const set = (k) => (e) => {
        const v = k === "consent" ? e.target.checked : e.target.value;
        setValues((s) => ({ ...s, [k]: v }));
    };



    const sendOtp = async (e) => {
        e.preventDefault();
        if (busy) return;
        const formattedPhone = validateIndividualSignup(values, phoneCountry, consentRef);
        if (!formattedPhone) return;

        setBusy(true);
        try {
            const csrf =
                document
                    .querySelector('meta[name="csrf-token"]')
                    ?.getAttribute("content") ||
                R.csrf ||
                "";



            const res = await fetch(
                R.signup?.basic?.send_otp ?? "/signup/basic/send-otp",
                {
                    method: "POST",
                    headers: {
                        "X-CSRF-TOKEN": csrf,
                        "X-Requested-With": "XMLHttpRequest",
                        Accept: "application/json",
                        "Content-Type": "application/json",
                    },
            
                    body: JSON.stringify({
                        first_name: values.first_name.trim(),
                        last_name: values.last_name.trim(),
                        email: values.email.trim(),
                        display_name: values.display_name.trim(),
                        password: values.password,
                        password_confirmation: values.confirm_password,
                        phone: formattedPhone,
                        company_name: values.company_name.trim(),
                        consent: values.consent ? 1 : 0,
                        plan: "basic",
                    }),
                    credentials: "same-origin",
                },
            );

            const json = await res.json().catch(() => ({}));

            if (res.ok && json.ok) {
                toast.success("Verification code sent to your email.");
                const ts = json.expires
                    ? Math.floor(new Date(json.expires).getTime() / 1000)
                    : Math.floor(Date.now() / 1000) + 300;

                setExpiresAt(ts);
                setCountdown(ts - Math.floor(Date.now() / 1000));
                setStep("otp");
                setTimeout(() => otpRefs.current[0]?.current?.focus(), 60);
            } else {
                if (json?.errors) {
                    const first = Object.values(json.errors)[0]?.[0];
                    toast.error(first || "Unable to send code.");
                } else {
                    toast.error(json?.message || "Unable to send code.");
                }
            }
        } catch {
            toast.error("Network error. Please try again.");
        } finally {
            setBusy(false);
        }
    };

    const verifyOtp = async (code) => {
        if (!code || code.length !== 6)
            return (toast.error("Enter the 6-digit code."), null);

        setBusy(true);
        try {
            const csrf =
                document
                    .querySelector('meta[name="csrf-token"]')
                    ?.getAttribute("content") ||
                R.csrf ||
                "";

            const res = await fetch(
                R.signup?.basic?.verify_otp ?? "/signup/basic/verify-otp",
                {
                    method: "POST",
                           headers: {
                        "X-CSRF-TOKEN": csrf,
                        "X-Requested-With": "XMLHttpRequest",
                        Accept: "application/json",
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({ code, email: values.email.trim() }),
                    credentials: "same-origin",
                },
            );

            const json = await res.json().catch(() => ({}));
            if (res.ok && json.ok) {
                toast.success("Verified! Redirecting…");
                setTimeout(
                    () => window.location.assign(json.redirect || "/dashboard"),
                    700,
                );
            } else {
                toast.error(json?.message || "Invalid code.");
            }
        } catch {
            toast.error("Network error.");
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

        if (val && i < 5) otpRefs.current[i + 1]?.current?.focus();
        if (i === 5 && val && next.join("").length === 6)
            verifyOtp(next.join(""));
    };

    const onOtpKeyDown = (i) => (e) => {
        if (e.key === "Backspace" && !otp[i] && i > 0)
            otpRefs.current[i - 1]?.current?.focus();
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
        setTimeout(() => otpRefs.current[idx]?.current?.focus(), 10);

        if (arr.join("").length === 6) verifyOtp(arr.join(""));
    };

    const mm = String(Math.floor(countdown / 60)).padStart(2, "0");
    const ss = String(countdown % 60).padStart(2, "0");
    const verificationCode = otp.join("");
    const verifyDisabled = busy || countdown <= 0 || verificationCode.length !== 6;
    const verifyHint = countdown <= 0
        ? "This verification code has expired."
        : busy
          ? "Your verification code is being checked."
          : verificationCode.length !== 6
            ? "Enter all six digits to enable verification."
            : "Check your six-digit email code and complete signup.";

    return (
        <>
            <Header routes={R} />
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
                            <div>
                                <h1>Individual Account</h1>
                                <p className="cardSub">
                                    Create a basic account and verify your email
                                    in seconds.
                                </p>
                            </div>

                            <Tooltip describeChild title="Return to the previous page.">
                                <button
                                    type="button"
                                    className="sbBackButton"
                                    aria-label="Go back"
                                    onClick={() => window.history.back()}
                                >
                                    <ArrowLeft size={22} aria-hidden="true" />
                                </button>
                            </Tooltip>
                        </div>

                        {step === "form" && (
                            <IndividualSignupForm
                                values={values} set={set} busy={busy} sendOtp={sendOtp}
                                phoneCountry={phoneCountry} setPhoneCountry={setPhoneCountry}
                                consentRef={consentRef} R={R} planLabel="Basic"
                            />
                        )}

                        {step === "otp" && (
                            <div className="otpWrap">
                                <h2 className="otpTitle">Email Verification</h2>
                                <p className="muted">
                                    We’ve sent a 6-digit code to{" "}
                                    <strong>{values.email}</strong>. Enter it
                                    below.
                                </p>

                                <div className="otpInputs" onPaste={onOtpPaste}>
                                    {otp.map((d, i) => (
                                        <input
                                            key={i}
                                            ref={otpRefs.current[i]}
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

                                    <Tooltip describeChild title={verifyHint}>
                                        <span className="sbActionTooltipTarget" tabIndex={verifyDisabled ? 0 : undefined}>
                                            <button
                                                type="button"
                                                className="btn btnPrimary cta"
                                                disabled={verifyDisabled}
                                                onClick={() => verifyOtp(verificationCode)}
                                            >
                                                {busy ? "Verifying…" : "Verify Code"}
                                            </button>
                                        </span>
                                    </Tooltip>
                                </div>
                            </div>
                        )}
                    </section>
                </main>

                <Footer routes={routes} />
            </div>

        </>
    );
}
