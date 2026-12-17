import { describe, expect, it, vi } from "vitest";
import { applyShortcut, shortcutAction } from "./playerShortcuts";

const key = (k, extra = {}) => ({ key: k, target: { tagName: "BODY" }, ...extra });

describe("shortcutAction", () => {
  it("maps the documented keys", () => {
    expect(shortcutAction(key(" "))).toEqual({ type: "togglePlay" });
    expect(shortcutAction(key("k"))).toEqual({ type: "togglePlay" });
    expect(shortcutAction(key("f"))).toEqual({ type: "fullscreen" });
    expect(shortcutAction(key("M"))).toEqual({ type: "mute" });
    expect(shortcutAction(key("ArrowLeft"))).toEqual({ type: "seek", delta: -10 });
    expect(shortcutAction(key("ArrowRight"))).toEqual({ type: "seek", delta: 10 });
    expect(shortcutAction(key("ArrowUp"))).toEqual({ type: "volume", delta: 0.1 });
    expect(shortcutAction(key("ArrowDown"))).toEqual({ type: "volume", delta: -0.1 });
    expect(shortcutAction(key("x"))).toBeNull();
  });

  it("ignores typing in fields, modified keys, and Space on a focused button", () => {
    expect(shortcutAction({ key: "k", target: { tagName: "INPUT" } })).toBeNull();
    expect(shortcutAction(key("k", { ctrlKey: true }))).toBeNull();
    expect(shortcutAction({ key: " ", target: { tagName: "BUTTON" } })).toBeNull();
    expect(shortcutAction({ key: "k", target: { tagName: "BUTTON" } })).toEqual({
      type: "togglePlay",
    });
  });
});

function fakePlayer(overrides = {}) {
  return {
    paused: vi.fn(() => true),
    play: vi.fn(),
    pause: vi.fn(),
    muted: vi.fn(() => false),
    volume: vi.fn(() => 0.5),
    currentTime: vi.fn(() => 100),
    duration: vi.fn(() => 120),
    isFullscreen: vi.fn(() => false),
    requestFullscreen: vi.fn(),
    exitFullscreen: vi.fn(),
    ...overrides,
  };
}

describe("applyShortcut", () => {
  it("toggles play / pause", () => {
    const p = fakePlayer();
    applyShortcut(p, { type: "togglePlay" });
    expect(p.play).toHaveBeenCalled();
    const q = fakePlayer({ paused: vi.fn(() => false) });
    applyShortcut(q, { type: "togglePlay" });
    expect(q.pause).toHaveBeenCalled();
  });

  it("seeks within bounds", () => {
    const p = fakePlayer();
    applyShortcut(p, { type: "seek", delta: 10 });
    expect(p.currentTime).toHaveBeenLastCalledWith(110);
    applyShortcut(p, { type: "seek", delta: 50 });
    expect(p.currentTime).toHaveBeenLastCalledWith(120);
    const start = fakePlayer({ currentTime: vi.fn(() => 3) });
    applyShortcut(start, { type: "seek", delta: -10 });
    expect(start.currentTime).toHaveBeenLastCalledWith(0);
  });

  it("changes volume within 0..1, unmuting when raised", () => {
    const p = fakePlayer({ volume: vi.fn(() => 0.95), muted: vi.fn(() => true) });
    applyShortcut(p, { type: "volume", delta: 0.1 });
    expect(p.volume).toHaveBeenLastCalledWith(1);
    expect(p.muted).toHaveBeenLastCalledWith(false);
  });

  it("toggles mute and fullscreen", () => {
    const p = fakePlayer();
    applyShortcut(p, { type: "mute" });
    expect(p.muted).toHaveBeenLastCalledWith(true);
    applyShortcut(p, { type: "fullscreen" });
    expect(p.requestFullscreen).toHaveBeenCalled();
  });
});
