import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { login } from "../../api/account";
import { renderWithProviders } from "../../test/utils";
import LoginPage from "./LoginPage";

vi.mock("../../api/account", () => ({
  login: vi.fn(() => Promise.resolve({ access: "a", refresh: "r" })),
}));

describe("LoginPage", () => {
  it("submits when pressing Enter in the password field", async () => {
    const user = userEvent.setup();
    renderWithProviders(null, {
      route: "/login",
      routes: (
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<div>home</div>} />
        </Routes>
      ),
    });
    await user.type(screen.getByLabelText("Nom d'utilisateur"), "theo");
    await user.type(screen.getByLabelText("Mot de passe"), "secret{Enter}");
    await waitFor(() => expect(login).toHaveBeenCalledWith("theo", "secret"));
    expect(await screen.findByText("home")).toBeInTheDocument();
    expect(localStorage.getItem("access_token")).toBe("a");
  });
});
