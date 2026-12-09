import { beforeEach, describe, expect, it } from "vitest";
import {
  getSubtitlePreference,
  getVolumePreference,
  pickSubtitle,
  setSubtitlePreference,
  setVolumePreference,
} from "./playerPrefs";

beforeEach(() => localStorage.clear());

const subtitles = [
  { id: 1, lang: "fr", label: "Français", url: "/a" },
  { id: 2, lang: "en", label: "English", url: "/b" },
];

describe("subtitle preference", () => {
  it("is empty by default (subtitles off)", () => {
    expect(getSubtitlePreference(3)).toBeNull();
    expect(pickSubtitle(subtitles, getSubtitlePreference(3))).toBeNull();
  });

  it("remembers the last choice per profile", () => {
    setSubtitlePreference(3, "fr");
    setSubtitlePreference(4, "en");
    expect(getSubtitlePreference(3)).toBe("fr");
    expect(getSubtitlePreference(4)).toBe("en");
    expect(pickSubtitle(subtitles, "fr")?.id).toBe(1);
  });

  it("remembers an explicit 'off' and ignores languages that are not available", () => {
    setSubtitlePreference(3, null);
    expect(getSubtitlePreference(3)).toBe("off");
    expect(pickSubtitle(subtitles, "off")).toBeNull();
    expect(pickSubtitle(subtitles, "de")).toBeNull();
    expect(pickSubtitle(undefined, "fr")).toBeNull();
  });
});

describe("volume preference", () => {
  it("round-trips and clamps", () => {
    expect(getVolumePreference()).toBeNull();
    setVolumePreference(0.4, true);
    expect(getVolumePreference()).toEqual({ volume: 0.4, muted: true });
    localStorage.setItem("player_volume", "not json");
    expect(getVolumePreference()).toBeNull();
  });
});
