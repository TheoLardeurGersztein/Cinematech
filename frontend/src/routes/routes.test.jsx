import { screen } from "@testing-library/react";
import { Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { renderWithProviders } from "../test/utils";
import ProfileRoute from "./ProfileRoute";
import ProtectedRoute from "./ProtectedRoute";

vi.mock("../api/profiles", () => ({
  listProfiles: vi.fn(() => Promise.resolve([{ id: 3, name: "Théo", avatar: "violet" }])),
}));

const tree = (
  <Routes>
    <Route path="/login" element={<div>login page</div>} />
    <Route element={<ProtectedRoute />}>
      <Route path="/profiles" element={<div>profiles page</div>} />
      <Route element={<ProfileRoute />}>
        <Route path="/" element={<div>home page</div>} />
      </Route>
    </Route>
  </Routes>
);

beforeEach(() => localStorage.clear());

describe("route guards", () => {
  it("ProtectedRoute sends visitors without a token to /login", async () => {
    renderWithProviders(null, { route: "/", routes: tree });
    expect(await screen.findByText("login page")).toBeInTheDocument();
    expect(screen.getByTestId("location")).toHaveTextContent("/login");
  });

  it("ProfileRoute sends a logged-in user without profile to /profiles", async () => {
    localStorage.setItem("access_token", "a");
    localStorage.setItem("refresh_token", "r");
    renderWithProviders(null, { route: "/", routes: tree });
    expect(await screen.findByText("profiles page")).toBeInTheDocument();
  });

  it("lets a user with token and selected profile through", async () => {
    localStorage.setItem("access_token", "a");
    localStorage.setItem("refresh_token", "r");
    localStorage.setItem("profile_id", "3");
    renderWithProviders(null, { route: "/", routes: tree });
    expect(await screen.findByText("home page")).toBeInTheDocument();
  });
});
