import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";
import MediaRow from "./MediaRow";

describe("MediaRow", () => {
  it("moves focus between cards with the arrow keys", () => {
    const items = [1, 2, 3].map((id) => ({
      id,
      media_type: "movie",
      title: `Film ${id}`,
      poster: null,
    }));
    render(
      <MemoryRouter>
        <MediaRow title="Rangée" items={items} />
      </MemoryRouter>,
    );
    const first = screen.getByRole("link", { name: "Film 1" });
    first.focus();
    fireEvent.keyDown(first, { key: "ArrowRight" });
    expect(screen.getByRole("link", { name: "Film 2" })).toHaveFocus();
    fireEvent.keyDown(document.activeElement, { key: "End" });
    expect(screen.getByRole("link", { name: "Film 3" })).toHaveFocus();
    fireEvent.keyDown(document.activeElement, { key: "ArrowLeft" });
    expect(screen.getByRole("link", { name: "Film 2" })).toHaveFocus();
  });
});
