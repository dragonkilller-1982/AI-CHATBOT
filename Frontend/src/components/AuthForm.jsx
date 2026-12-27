import { useEffect, useState } from "react";
import { Eye, EyeOff } from "lucide-react";

import {
    login,
    register,
    verifyRegistrationOTP,
} from "../services/api";

function AuthForm({ onAuthenticated }) {
    const [isRegistering, setIsRegistering] = useState(false);
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);
    const [otp, setOtp] = useState("");
    const [otpSent, setOtpSent] = useState(false);
    const [resendCooldown, setResendCooldown] = useState(0);
    const [status, setStatus] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const passwordRules = [
        { label: "At least 8 characters", valid: password.length >= 8 },
        { label: "One lowercase letter", valid: /[a-z]/.test(password) },
        { label: "One uppercase letter", valid: /[A-Z]/.test(password) },
        { label: "One number", valid: /\d/.test(password) },
        { label: "One special character", valid: /[^A-Za-z0-9]/.test(password) },
    ];
    const passwordIsValid = passwordRules.every((rule) => rule.valid);

    useEffect(() => {
        if (resendCooldown <= 0) {
            return undefined;
        }
        const timer = window.setTimeout(
            () => setResendCooldown((remaining) => remaining - 1),
            1000
        );
        return () => window.clearTimeout(timer);
    }, [resendCooldown]);

    const requestCode = async () => {
        const result = await register(name.trim(), email.trim(), password);
        setOtpSent(true);
        setOtp("");
        setStatus(result.message);
        setResendCooldown(result.resend_after_seconds || 60);
    };

    const handleSubmit = async (event) => {
        event.preventDefault();
        setError("");
        setStatus("");

        if (isRegistering && !otpSent && !passwordIsValid) {
            setError("Please meet all password requirements before creating your account.");
            return;
        }
        if (isRegistering && otpSent && !/^\d{6}$/.test(otp)) {
            setError("Enter the 6-digit code sent to your email.");
            return;
        }

        setLoading(true);

        try {
            if (isRegistering) {
                if (!otpSent) {
                    await requestCode();
                    return;
                }

                const session = await verifyRegistrationOTP(email.trim(), otp);
                await onAuthenticated(session.access_token);
                return;
            }

            const session = await login(email.trim(), password);
            await onAuthenticated(session.access_token);
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setLoading(false);
        }
    };

    const toggleMode = () => {
        setIsRegistering((value) => !value);
        setShowPassword(false);
        setOtp("");
        setOtpSent(false);
        setResendCooldown(0);
        setStatus("");
        setError("");
    };

    const title = isRegistering
        ? otpSent
            ? "Verify your email"
            : "Create your account"
        : "Welcome back";
    const submitLabel = loading
        ? "Please wait..."
        : isRegistering
            ? otpSent
                ? "Verify code & create account"
                : "Send verification code"
            : "Sign in";
    const passwordAutoComplete = isRegistering
        ? "new-password"
        : "current-password";

    return (
        <main className="auth-screen">
            <form className="auth-card" onSubmit={handleSubmit}>
                <h1>{title}</h1>
                <p>
                    {isRegistering
                        ? otpSent
                            ? "Enter the 6-digit code sent to your email."
                            : "Create an account with a verified email address."
                        : "Sign in to use your AI chatbot."}
                </p>

                {isRegistering && (
                    <label>
                        Name
                        <input
                            type="text"
                            value={name}
                            onChange={(event) => setName(event.target.value)}
                            minLength={2}
                            maxLength={100}
                            autoComplete="name"
                            readOnly={otpSent}
                            required
                        />
                    </label>
                )}

                <label>
                    Email
                    <input
                        type="email"
                        value={email}
                        onChange={(event) => setEmail(event.target.value)}
                        autoComplete="email"
                        readOnly={otpSent}
                        required
                    />
                </label>

                <label>
                    Password
                    <span className="password-input-wrapper">
                        <input
                            id="auth-password"
                            type={showPassword ? "text" : "password"}
                            value={password}
                            onChange={(event) => setPassword(event.target.value)}
                            minLength={isRegistering ? 8 : undefined}
                            maxLength={128}
                            autoComplete={passwordAutoComplete}
                            readOnly={otpSent}
                            aria-invalid={Boolean(error) && isRegistering && !otpSent}
                            aria-describedby={isRegistering && !otpSent ? "password-requirements" : undefined}
                            required
                        />
                        <button
                            className="password-visibility-toggle"
                            type="button"
                            onClick={() => setShowPassword((visible) => !visible)}
                            aria-label={showPassword ? "Hide password" : "Show password"}
                            aria-pressed={showPassword}
                            aria-controls="auth-password"
                        >
                            {showPassword
                                ? <EyeOff size={18} aria-hidden="true" />
                                : <Eye size={18} aria-hidden="true" />}
                        </button>
                    </span>
                </label>

                {isRegistering && otpSent && (
                    <>
                        <label htmlFor="registration-otp">
                            6-digit verification code
                            <input
                                id="registration-otp"
                                type="text"
                                value={otp}
                                onChange={(event) =>
                                    setOtp(event.target.value.replace(/\D/g, "").slice(0, 6))
                                }
                                inputMode="numeric"
                                autoComplete="one-time-code"
                                pattern="\d{6}"
                                maxLength={6}
                                aria-invalid={Boolean(error)}
                                required
                            />
                        </label>
                        <button
                            className="auth-toggle"
                            type="button"
                            onClick={async () => {
                                setError("");
                                setStatus("");
                                setLoading(true);
                                try {
                                    await requestCode();
                                } catch (requestError) {
                                    setError(requestError.message);
                                } finally {
                                    setLoading(false);
                                }
                            }}
                            disabled={loading || resendCooldown > 0}
                        >
                            {resendCooldown > 0
                                ? `Resend code in ${resendCooldown}s`
                                : "Resend verification code"}
                        </button>
                    </>
                )}

                {isRegistering && !otpSent && (
                    <div className="password-requirements" id="password-requirements">
                        <p>Password requirements</p>
                        <ul>
                            {passwordRules.map((rule) => (
                                <li
                                    key={rule.label}
                                    className={rule.valid ? "password-rule valid" : "password-rule"}
                                >
                                    <span aria-hidden="true">{rule.valid ? "\u2713" : "\u2022"}</span>
                                    {rule.label}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                {status && (
                    <p className="auth-success" role="status">
                        {status}
                    </p>
                )}

                {error && (
                    <p className="auth-error" role="alert">
                        {error}
                    </p>
                )}

                <button type="submit" disabled={loading}>
                    {submitLabel}
                </button>

                <button
                    className="auth-toggle"
                    type="button"
                    onClick={toggleMode}
                    disabled={loading}
                >
                    {isRegistering
                        ? "Already have an account? Sign in"
                        : "Need an account? Register"}
                </button>
            </form>
        </main>
    );
}

export default AuthForm;
