import { mkdirSync } from "node:fs";
import { expect, test } from "@playwright/test";

const VIEWPORTS = [
  { name: "desktop", width: 1280, height: 800 },
  { name: "mobile", width: 390, height: 844 },
];
const SHOTS = "e2e/screenshots";
mkdirSync(SHOTS, { recursive: true });

for (const vp of VIEWPORTS) {
  test.describe(vp.name, () => {
    test.use({ viewport: { width: vp.width, height: vp.height } });

    test(`pages at ${vp.width}x${vp.height}`, async ({ page }) => {
      const shot = async (name, options = {}) => {
        // Let images and the shimmer settle before capturing.
        await page.waitForLoadState("networkidle").catch(() => {});
        await page
          .waitForFunction(() => [...document.images].every((img) => img.complete), null, {
            timeout: 8_000,
          })
          .catch(() => {});
        await page.waitForTimeout(1200);
        await page.screenshot({ path: `${SHOTS}/${vp.name}-${name}.png`, ...options });
      };
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));

      // Login
      await page.goto("/login");
      await expect(page.getByRole("heading", { name: "Connexion" })).toBeVisible();
      await shot("01-login");
      await page.getByLabel("Nom d'utilisateur").fill("theo");
      await page.getByLabel("Mot de passe").fill("theotheo");
      await page.getByRole("button", { name: "Se connecter" }).click();

      // Profiles
      await expect(page.getByRole("heading", { name: "Qui regarde ?" })).toBeVisible();
      await expect(page.getByRole("button", { name: "Theo" })).toBeVisible();
      await shot("02-profiles");
      await page.getByRole("button", { name: "Theo" }).click();

      // Home
      await expect(page.locator("section[aria-label] h1")).toBeVisible();
      await expect(page.locator("a[data-card-cover]").first()).toBeVisible();
      await shot("03-home");
      await page.mouse.wheel(0, 600);
      await page.waitForTimeout(300);
      await shot("03b-home-scrolled");
      await page.evaluate(() => window.scrollTo(0, 0));

      // Library
      await page.goto("/library");
      await expect(page.getByRole("heading", { name: "Ma bibliothèque", level: 1 })).toBeVisible();
      await expect(page.locator("a[data-card-cover]").first()).toBeVisible();
      await shot("04-library");

      // Movie detail
      await page.locator("a[data-card-cover]").first().click();
      await expect(page).toHaveURL(/\/movie\/\d+/);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await expect(page.getByRole("button", { name: /Marquer comme (non )?vu/ })).toBeVisible();
      await shot("05-movie");
      const movieUrl = page.url();

      // Series detail
      await page.goto("/library?type=series");
      await expect(page.locator("a[data-card-cover]").first()).toBeVisible();
      await page.locator("a[data-card-cover]").first().click();
      await expect(page).toHaveURL(/\/series\/\d+/);
      await expect(page.getByRole("heading", { name: "Épisodes" })).toBeVisible();
      await shot("06-series");
      await page.evaluate(() => window.scrollTo(0, 500));
      await shot("06b-series-episodes");

      // Discover (TMDB; tolerate an unreachable TMDB: just check the page renders)
      await page.goto("/discover");
      await expect(page.getByRole("heading", { name: "Découvrir", level: 1 })).toBeVisible();
      await page
        .locator("a[data-card-cover]")
        .first()
        .waitFor({ timeout: 20_000 })
        .catch(() => {});
      await shot("07-discover");

      // Watch page
      await page.goto(movieUrl);
      await page
        .getByRole("link", { name: /Lecture|Reprendre/ })
        .first()
        .click();
      await expect(page).toHaveURL(/\/watch\/movie\/\d+/);
      await expect(page.locator("video")).toBeAttached({ timeout: 15_000 });
      await shot("08-watch");

      expect(errors).toEqual([]);
    });
  });
}

test("player: old link, subtitles off by default, shortcuts and next-episode countdown", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/login");
  await page.getByLabel("Nom d'utilisateur").fill("theo");
  await page.getByLabel("Mot de passe").fill("theotheo");
  await page.getByRole("button", { name: "Se connecter" }).click();
  await page.getByRole("button", { name: "Theo" }).click();
  await expect(page.locator("a[data-card-cover]").first()).toBeVisible();

  // Old links with ?series= keep working.
  await page.goto("/watch/episode/1?series=1");
  const video = page.locator("video");
  await expect(video).toBeAttached({ timeout: 15_000 });
  await expect(page.getByText("Breaking Bad — S1E1")).toBeVisible();
  await expect(page.getByRole("status")).toHaveCount(0); // no incompatibility warning

  // Subtitles: a menu is offered, nothing is shown by default, the choice is remembered.
  const subs = page.locator("div.vjs-subs-caps-button");
  await expect(subs).toBeAttached({ timeout: 10_000 });
  expect(await page.evaluate(() => localStorage.getItem("subtitle_pref:1"))).toBeNull();
  await expect(page.locator(".vjs-text-track-display")).toBeEmpty();
  await page.locator(".vjs-big-play-button").click();
  await page.locator(".vjs-control-bar").hover();
  await subs.locator("button").click({ force: true });
  await page.locator("div.vjs-subs-caps-button .vjs-menu-item", { hasText: "Français" }).click();
  await expect.poll(() => page.evaluate(() => localStorage.getItem("subtitle_pref:1"))).toBe("fr");
  await page.locator("div.vjs-subs-caps-button button").click({ force: true });
  await page
    .locator("div.vjs-subs-caps-button .vjs-menu-item", { hasText: /désactiv|off/i })
    .first()
    .click();
  await expect.poll(() => page.evaluate(() => localStorage.getItem("subtitle_pref:1"))).toBe("off");

  // Keyboard shortcuts.
  await expect.poll(() => video.evaluate((v) => !v.paused)).toBe(true); // playing since the big button
  await page.keyboard.press("k");
  await expect.poll(() => video.evaluate((v) => v.paused)).toBe(true);
  await page.keyboard.press("k");
  await expect.poll(() => video.evaluate((v) => !v.paused)).toBe(true);
  await page.keyboard.press("m");
  await expect.poll(() => video.evaluate((v) => v.muted)).toBe(true);
  await page.keyboard.press("m");
  await page.keyboard.press("ArrowDown");
  await expect.poll(() => video.evaluate((v) => v.volume)).toBeLessThan(1);
  await page.keyboard.press("k");
  await expect.poll(() => video.evaluate((v) => v.paused)).toBe(true);
  expect(await page.evaluate(() => localStorage.getItem("player_volume"))).toContain("volume");

  // End of episode: countdown overlay, then cancel.
  await video.evaluate((v) => {
    v.currentTime = Math.max(0, v.duration - 1);
    return v.play();
  });
  const countdown = page.getByText(/Épisode suivant dans \d+ s/);
  await expect(countdown).toBeVisible({ timeout: 15_000 });
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${SHOTS}/desktop-09-countdown.png` });
  await page.getByRole("button", { name: "Annuler" }).click();
  await expect(countdown).toHaveCount(0);
  await page.waitForTimeout(1500);
  await expect(page).toHaveURL(/\/watch\/episode\/1(\?|$)/);
});
