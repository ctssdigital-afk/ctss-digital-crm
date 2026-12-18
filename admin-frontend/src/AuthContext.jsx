import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiRequest, jsonBody } from "./api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    let mounted = true;
    apiRequest("/auth/session")
      .then((session) => {
        if (mounted) setUser(session);
      })
      .catch(() => {
        if (mounted) setUser(null);
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    const handleUnauthorized = () => {
      setUser(null);
      navigate("/login", { replace: true });
    };
    window.addEventListener("ctss:unauthorized", handleUnauthorized);
    return () => {
      mounted = false;
      window.removeEventListener("ctss:unauthorized", handleUnauthorized);
    };
  }, [navigate]);

  const signIn = useCallback(async (credential) => {
    const session = await apiRequest("/auth/google", {
      method: "POST",
      body: jsonBody({ credential }),
    });
    setUser(session);
    return session;
  }, []);

  const signOut = useCallback(async () => {
    await apiRequest("/auth/logout", { method: "POST" });
    setUser(null);
    navigate("/login", { replace: true });
  }, [navigate]);

  const value = useMemo(
    () => ({ user, loading, signIn, signOut }),
    [user, loading],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
