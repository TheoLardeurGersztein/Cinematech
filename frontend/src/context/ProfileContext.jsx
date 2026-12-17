import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { listProfiles } from "../api/profiles";
import { setProfileId } from "../api/client";
import { useAuth } from "./AuthContext";

const PROFILE_KEY = "profile_id";

const ProfileContext = createContext(null);

function readStoredId() {
  try {
    return localStorage.getItem(PROFILE_KEY);
  } catch {
    return null;
  }
}

function persistId(id) {
  try {
    if (id != null) localStorage.setItem(PROFILE_KEY, String(id));
    else localStorage.removeItem(PROFILE_KEY);
  } catch {
    /* ignore */
  }
}

export function ProfileProvider({ children }) {
  const { isAuthenticated } = useAuth();
  const [storedId, setStoredId] = useState(readStoredId);

  const profilesQuery = useQuery({
    queryKey: ["profiles"],
    queryFn: listProfiles,
    enabled: isAuthenticated,
  });
  const profiles = profilesQuery.data;

  // Effective selection: none when logged out, or when the stored profile is not one of ours.
  const valid = !profiles || profiles.some((p) => String(p.id) === storedId);
  const profileId = isAuthenticated && valid ? storedId : null;
  // Idempotent write to the API client, done during render so children's first requests carry it.
  setProfileId(profileId);

  useEffect(() => {
    if (storedId != null && profileId == null) persistId(null);
  }, [storedId, profileId]);

  const selectProfile = useCallback((id) => {
    const next = id != null ? String(id) : null;
    setProfileId(next);
    persistId(next);
    setStoredId(next);
  }, []);

  const profile = useMemo(
    () => (profiles || []).find((p) => String(p.id) === profileId) || null,
    [profiles, profileId],
  );

  const value = useMemo(
    () => ({ profileId, profile, profilesQuery, selectProfile }),
    [profileId, profile, profilesQuery, selectProfile],
  );
  return <ProfileContext.Provider value={value}>{children}</ProfileContext.Provider>;
}

export function useProfile() {
  const ctx = useContext(ProfileContext);
  if (!ctx) throw new Error("useProfile must be used inside <ProfileProvider>");
  return ctx;
}
