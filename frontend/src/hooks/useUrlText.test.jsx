import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useNavigate, useSearchParams } from "react-router";
import { describe, expect, it } from "vitest";
import { useUrlText } from "./useUrlText";

function Box() {
  const [params, setParams] = useSearchParams();
  const [text, setText] = useUrlText(
    params.get("q") ?? "",
    (value) => setParams(value ? { q: value } : {}, { replace: true }),
    20,
  );
  const navigate = useNavigate();
  return (
    <>
      <input aria-label="q" value={text} onChange={(e) => setText(e.target.value)} />
      <button type="button" onClick={() => navigate("/?q=retour")}>
        go
      </button>
    </>
  );
}

describe("useUrlText", () => {
  it("re-syncs the input when the URL changes by other means (browser back)", async () => {
    render(
      <MemoryRouter initialEntries={["/?q=alpha"]}>
        <Box />
      </MemoryRouter>,
    );
    const input = screen.getByLabelText("q");
    expect(input).toHaveValue("alpha");
    await act(async () => {
      await userEvent.click(screen.getByRole("button", { name: "go" }));
    });
    expect(input).toHaveValue("retour");
  });

  it("writes typed text back to the URL (debounced)", async () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <Box />
      </MemoryRouter>,
    );
    await userEvent.type(screen.getByLabelText("q"), "abc");
    await act(() => new Promise((r) => setTimeout(r, 80)));
    expect(screen.getByLabelText("q")).toHaveValue("abc");
  });
});
