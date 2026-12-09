import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";
import { LocationDisplay } from "../test/utils";
import MediaCard, { mediaPath } from "./MediaCard";

async function clickCard(media) {
  render(
    <MemoryRouter>
      <MediaCard media={media} />
      <LocationDisplay />
    </MemoryRouter>,
  );
  await userEvent.click(screen.getByRole("link", { name: media.title }));
  return screen.getByTestId("location").textContent;
}

describe("MediaCard", () => {
  it("opens library pages according to media_type", async () => {
    expect(await clickCard({ id: 12, media_type: "movie", title: "A", poster: null })).toBe(
      "/movie/12",
    );
  });

  it("opens a series (no number_of_episodes needed)", async () => {
    expect(await clickCard({ id: 5, media_type: "series", title: "B", poster: "x.jpg" })).toBe(
      "/series/5",
    );
  });

  it("opens TMDB pages for TMDB items", () => {
    expect(mediaPath({ tmdb_id: 603, media_type: "movie", library_id: null })).toBe(
      "/tmdb/movie/603",
    );
    expect(mediaPath({ tmdb_id: 7, media_type: "tv", library_id: 2 })).toBe("/tmdb/tv/7");
  });

  it("shows a placeholder when the poster is null", () => {
    render(
      <MemoryRouter>
        <MediaCard media={{ id: 1, media_type: "movie", title: "Sans affiche", poster: null }} />
      </MemoryRouter>,
    );
    expect(screen.getByText("Pas d'affiche")).toBeInTheDocument();
  });

  it("renders a progress bar when the movie has progress", () => {
    render(
      <MemoryRouter>
        <MediaCard
          media={{
            id: 1,
            media_type: "movie",
            title: "Film",
            progress: { percent: 42, position: 10 },
          }}
        />
      </MemoryRouter>,
    );
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "42");
  });

  it("uses next_episode progress and shows the S2E1 badge for series", () => {
    render(
      <MemoryRouter>
        <MediaCard
          media={{
            id: 5,
            media_type: "series",
            title: "Serie",
            next_episode: {
              id: 9,
              season_number: 2,
              episode_number: 1,
              progress: { percent: 60, position: 30 },
            },
          }}
        />
      </MemoryRouter>,
    );
    expect(screen.getByText("S2E1")).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "60");
    expect(screen.getByRole("link", { name: /Lecture/ })).toHaveAttribute(
      "href",
      "/watch/episode/9",
    );
  });

  it("renders no progress bar without progress", () => {
    render(
      <MemoryRouter>
        <MediaCard media={{ id: 1, media_type: "movie", title: "Film", progress: null }} />
      </MemoryRouter>,
    );
    expect(screen.queryByRole("progressbar")).toBeNull();
  });
});
