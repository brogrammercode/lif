import { useEffect, useRef, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Button } from "../../components/ui/Button";
import { Icon } from "../../components/ui/Icon";
import { Skeleton } from "../../components/ui/Skeleton";
import { InlineError } from "../../components/feedback/StateCard";
import { useAuth } from "./AuthProvider";
import { AUTH_COPY } from "./auth.constant";
import {
  clearLoginDestination,
  googleReturnDestination,
  loginDestination,
  rememberLoginDestination,
} from "./auth-redirect";
import { loadGoogleIdentity } from "./google";

export function AuthPage() {
  const auth = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const host = useRef<HTMLDivElement>(null);
  const loginState = useRef<unknown>(location.state);
  const [error, setError] = useState<string | null>(null);
  const [googleError, setGoogleError] = useState(false);
  const [loading, setLoading] = useState(true);
  const [attempt, setAttempt] = useState(0);
  const googleReturn =
    new URLSearchParams(location.search).get("google") === "success";
  const destination = googleReturn
    ? googleReturnDestination()
    : loginDestination(location.state);
  useEffect(() => {
    loginState.current = location.state;
    if (auth.user) clearLoginDestination();
  }, [auth.user, location.state]);
  useEffect(() => {
    if (auth.user) return;
    const params = new URLSearchParams(location.search);
    const googleError = params.get("google_error");
    if (!googleError && !googleReturn) return;
    setError(
      googleError === "denied"
        ? "This Google account does not have access to the admin workspace."
        : "Google sign-in could not be completed. Please try again.",
    );
    params.delete("google_error");
    params.delete("google");
    navigate(
      {
        pathname: location.pathname,
        search: params.size ? `?${params.toString()}` : "",
        hash: location.hash,
      },
      { replace: true, state: location.state },
    );
  }, [
    auth.user,
    googleReturn,
    location.hash,
    location.pathname,
    location.search,
    location.state,
    navigate,
  ]);
  useEffect(() => {
    if (auth.user) return;
    let cancelled = false;
    const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID as
      string | undefined;
    async function initialize() {
      setLoading(true);
      setGoogleError(false);
      if (!clientId) {
        setLoading(false);
        setGoogleError(true);
        return;
      }
      try {
        await loadGoogleIdentity();
        if (cancelled || !host.current || !window.google) return;
        window.google.accounts.id.initialize({
          client_id: clientId,
          auto_select: false,
          ux_mode: "redirect",
          login_uri: `${window.location.origin}/api/v2/admin/auth/google/redirect`,
        });
        host.current.replaceChildren();
        window.google.accounts.id.renderButton(host.current, {
          theme: "outline",
          size: "large",
          width: Math.min(
            360,
            Math.max(200, (host.current.parentElement?.clientWidth ?? 360) - 8),
          ),
          text: "continue_with",
          shape: "pill",
          click_listener: () => rememberLoginDestination(loginState.current),
        });
      } catch {
        if (!cancelled) setGoogleError(true);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void initialize();
    return () => {
      cancelled = true;
    };
  }, [attempt, auth.user]);
  if (auth.user) return <Navigate to={destination} replace />;
  return (
    <main className="auth-page">
      <div className="auth-orbit orbit-one" />
      <div className="auth-orbit orbit-two" />
      <div className="auth-orbit orbit-three" />
      <div className="auth-layout">
        <section className="auth-story">
          <a className="auth-brand" href="/login">
            <span className="brand-mark">
              <img
                src="/logo.png"
                alt=""
                className="h-full w-full rounded-[10px] object-cover"
              />
            </span>
            <span>
              1More Admin<span className="brand-dot">.</span>
            </span>
            <span className="auth-brand-caption">ADMIN WORKSPACE</span>
          </a>
          <div className="auth-story-content">
            <span className="auth-eyebrow">
              <span className="h-1.5 w-1.5 rounded-full bg-amber-500" /> A
              LITTLE CONTROL. A LOT OF POSSIBILITY.
            </span>
            <h1>{AUTH_COPY.TITLE}</h1>
            <p>{AUTH_COPY.DESCRIPTION}</p>
            <div className="auth-caption">
              <Icon name="layers" size={18} />
              <span>Thoughtfully connected. Effortlessly managed.</span>
            </div>
          </div>
          <p className="auth-copyright">
            © {new Date().getFullYear()} 1More Admin. Every journey starts
            somewhere.
          </p>
        </section>
        <section className="auth-form-panel">
          <div className="auth-form-icon">
            <Icon name="shield" size={28} />
          </div>
          <p className="eyebrow">YOUR WORKSPACE AWAITS</p>
          <h2>{AUTH_COPY.SIGN_IN_TITLE}</h2>
          <p className="auth-form-description">
            {AUTH_COPY.SIGN_IN_DESCRIPTION}
          </p>
          <div className="google-button-area" aria-busy={loading}>
            <div
              ref={host}
              className={`google-button-host ${loading || googleError ? "hidden" : ""}`}
            />
            {loading && (
              <div
                className="auth-loading"
                role="status"
                aria-label="Preparing Google sign-in"
              >
                <span className="sr-only">Preparing Google sign-in…</span>
                <Skeleton className="skeleton-control" />
              </div>
            )}
          </div>
          {googleError && (
            <div className="space-y-3">
              <InlineError message={AUTH_COPY.GOOGLE_UNAVAILABLE} />
              <Button
                variant="secondary"
                onClick={() => setAttempt((value) => value + 1)}
              >
                <Icon name="refresh" size={16} />
                Retry Google sign-in
              </Button>
            </div>
          )}
          {error && <InlineError message={error} />}
          <p className="auth-location-note">
            The login record may include an approximate location based on your
            public IP address.
          </p>
          <div className="auth-access-note">
            <Icon name="shield" size={18} />
            <p>{AUTH_COPY.ACCESS_NOTE}</p>
          </div>
          <p className="auth-support">
            Need access? Ask your workspace administrator.
          </p>
        </section>
      </div>
    </main>
  );
}
