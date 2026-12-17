import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import NextEpisodeCountdown from "./NextEpisodeCountdown";

beforeEach(() => vi.useFakeTimers({ shouldAdvanceTime: true }));
afterEach(() => vi.useRealTimers());

describe("NextEpisodeCountdown", () => {
  it("counts down then goes to the next episode", () => {
    const onComplete = vi.fn();
    render(<NextEpisodeCountdown seconds={3} onComplete={onComplete} onCancel={vi.fn()} />);
    expect(screen.getByText("Épisode suivant dans 3 s")).toBeInTheDocument();
    act(() => vi.advanceTimersByTime(2000));
    expect(screen.getByText("Épisode suivant dans 1 s")).toBeInTheDocument();
    expect(onComplete).not.toHaveBeenCalled();
    act(() => vi.advanceTimersByTime(1000));
    expect(onComplete).toHaveBeenCalledTimes(1);
  });

  it("'Annuler' cancels and never advances", async () => {
    const onComplete = vi.fn();
    const onCancel = vi.fn();
    render(<NextEpisodeCountdown seconds={3} onComplete={onComplete} onCancel={onCancel} />);
    await userEvent.click(screen.getByRole("button", { name: "Annuler" }));
    expect(onCancel).toHaveBeenCalledTimes(1);
    expect(onComplete).not.toHaveBeenCalled();
  });

  it("Escape cancels too", async () => {
    const onCancel = vi.fn();
    render(<NextEpisodeCountdown onComplete={vi.fn()} onCancel={onCancel} />);
    await userEvent.keyboard("{Escape}");
    expect(onCancel).toHaveBeenCalled();
  });
});
