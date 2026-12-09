import { Navigate, Outlet } from "react-router-dom";
import { useProfile } from "../context/ProfileContext";

export default function ProfileRoute() {
  const { profileId } = useProfile();
  if (profileId == null) return <Navigate to="/profiles" replace />;
  return <Outlet />;
}
