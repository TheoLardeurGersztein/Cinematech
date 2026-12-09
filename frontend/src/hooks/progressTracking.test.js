import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { attachProgressTracking, resumePosition } from "./progressTracking";

function fakePlayer() {
  const handlers = {};
  const p = {
    time: 0,
    isPaused: true,
    isEnded: false,
    total: 100,
    on: (e, fn) => (handlers[e] ||= new Set()).add(fn),
    off: (e, fn) => handlers[e]?.delete(fn),
    emit: (e) => handlers[e]?.forEach((fn) => fn()),
    currentTime: () => p.time,
    duration: () => p.total,
    paused: () => p.isPaused,
    ended: () => p.isEnded,
  };
  return p;
}

describe("attachProgressTracking", () => {
  let player;
  let save;
  beforeEach(() => {
    vi.useFakeTimers();
    player = fakePlayer();
    save = vi.fn(() => Promise.resolve({}));
  });
  afterEach(() => vi.useRealTimers());

  it("saves every 10 s while playing", () => {
    attachProgressTracking(player, save);
    player.isPaused = false;
    player.emit("play");
    player.time = 10;
    vi.advanceTimersByTime(10_000);
    player.time = 20;
    vi.advanceTimersByTime(10_000);
    expect(save).toHaveBeenCalledTimes(2);
    expect(save).toHaveBeenLastCalledWith({ position: 20 });
  });

  it("saves on pause, then never while paused", () => {
    attachProgressTracking(player, save);
    player.isPaused = false;
    player.emit("play");
    player.time = 12;
    player.isPaused = true;
    player.emit("pause");
    expect(save).toHaveBeenCalledWith({ position: 12 });
    save.mockClear();
    vi.advanceTimersByTime(60_000);
    expect(save).not.toHaveBeenCalled();
  });

  it("saves completed on ended (and ignores the pause fired just before)", () => {
    attachProgressTracking(player, save);
    player.isPaused = false;
    player.emit("play");
    player.time = 99.5;
    player.isPaused = true;
    player.isEnded = true;
    player.emit("pause");
    player.emit("ended");
    expect(save).toHaveBeenCalledTimes(1);
    expect(save).toHaveBeenCalledWith({ position: 100, completed: true });
  });

  it("flushes once when detached while playing and stops the timer", () => {
    const detach = attachProgressTracking(player, save);
    player.isPaused = false;
    player.emit("play");
    player.time = 5;
    detach();
    expect(save).toHaveBeenCalledWith({ position: 5 });
    save.mockClear();
    vi.advanceTimersByTime(60_000);
    expect(save).not.toHaveBeenCalled();
  });

  it("does not send a position of 0", () => {
    attachProgressTracking(player, save);
    player.emit("pause");
    expect(save).not.toHaveBeenCalled();
  });
});

describe("resumePosition", () => {
  it("resumes in the middle only", () => {
    expect(resumePosition(null, 100)).toBe(0);
    expect(resumePosition({ position: 40, completed: false }, 100)).toBe(40);
    expect(resumePosition({ position: 40, completed: true }, 100)).toBe(0);
    expect(resumePosition({ position: 98, completed: false }, 100)).toBe(0);
  });
});
