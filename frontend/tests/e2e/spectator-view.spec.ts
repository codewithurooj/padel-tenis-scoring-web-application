import { expect, test } from "@playwright/test";

/**
 * Spectator live view e2e test (003 US1, T001): two independent browser
 * contexts simulate the organizer's device and a spectator's device. The
 * spectator's tab is opened once and never reloaded — every assertion after
 * that relies solely on polling (research.md #1) picking up the organizer's
 * actions.
 */

test("spectator view stays in sync with the organizer without reloading", async ({ browser }) => {
  const runId = Date.now();
  const teamA = `Spectator Aces ${runId}`;
  const teamB = `Spectator Smashers ${runId}`;

  const organizerContext = await browser.newContext();
  const organizerPage = await organizerContext.newPage();

  // 1. Organizer creates a BEST_OF_1 match.
  await organizerPage.goto("/matches/new");
  await organizerPage.getByPlaceholder("Court 3 · Friday Night League").fill("Spectator Match");
  const fields = organizerPage.locator("input[type=text]");
  await fields.nth(1).fill(teamA);
  await fields.nth(2).fill("Alice");
  await fields.nth(3).fill("Ana");
  await fields.nth(4).fill(teamB);
  await fields.nth(5).fill("Bea");
  await fields.nth(6).fill("Bella");
  await organizerPage.getByRole("button", { name: "Best of 1" }).click();
  await organizerPage.getByRole("button", { name: "Start Match" }).click();
  await organizerPage.waitForURL(/\/matches\/[0-9a-f-]+$/);
  const matchId = organizerPage.url().split("/matches/")[1];

  // 2. Spectator opens the read-only link in a separate browser context
  //    (simulating a different device with no shared state) and never
  //    reloads for the rest of the test.
  const spectatorContext = await browser.newContext();
  const spectatorPage = await spectatorContext.newPage();
  await spectatorPage.goto(`/matches/${matchId}/watch`);

  await expect(spectatorPage.getByText(teamA)).toBeVisible();
  await expect(spectatorPage.getByText(teamB)).toBeVisible();

  // No scoring controls anywhere on the spectator page, ever.
  for (const name of [/^Point /, "Undo last point", "Pause match", "Resume match", "End match"]) {
    await expect(spectatorPage.getByRole("button", { name })).toHaveCount(0);
  }

  // 3. Organizer scores a point; spectator's already-open tab picks it up.
  const organizerPointA = organizerPage.getByRole("button", { name: new RegExp(`^Point ${teamA}$`) });
  await organizerPointA.click();
  await expect(spectatorPage.getByTestId("points-a")).toHaveText("15", { timeout: 10_000 });

  // 4. Organizer pauses; spectator sees a paused indication without reloading.
  await organizerPage.getByRole("button", { name: "Pause match" }).click();
  await expect(spectatorPage.getByText("Match Paused")).toBeVisible({ timeout: 10_000 });
  await expect(spectatorPage.getByRole("button", { name: /^Point /})).toHaveCount(0);

  // 5. Organizer resumes; spectator reflects it.
  await organizerPage.getByRole("button", { name: "Resume match" }).click();
  await expect(spectatorPage.getByText("Match Paused")).not.toBeVisible({ timeout: 10_000 });

  // 6. Drive the match to a win (Team A takes the set 6-0, straight games, no
  //    deuces since Team B never scores) and end it; spectator sees
  //    completion and the final score breakdown, still without reloading.
  await organizerPointA.click(); // finishes game 1 (already at 15 from step 3)
  await organizerPointA.click();
  await organizerPointA.click();
  for (let game = 0; game < 5; game++) {
    await organizerPointA.click();
    await organizerPointA.click();
    await organizerPointA.click();
    await organizerPointA.click();
  }
  await expect(organizerPage.getByText(`${teamA} won the match`)).toBeVisible();
  await organizerPage.getByRole("button", { name: "End match" }).click();
  await expect(spectatorPage.getByText(/Completed/i)).toBeVisible({ timeout: 10_000 });
  await expect(spectatorPage.getByRole("button", { name: /^Point /})).toHaveCount(0);

  // 7. A fresh spectator tab opened after completion shows the final result immediately.
  const freshSpectatorPage = await spectatorContext.newPage();
  await freshSpectatorPage.goto(`/matches/${matchId}/watch`);
  await expect(freshSpectatorPage.getByText(/Completed/i)).toBeVisible();

  await organizerContext.close();
  await spectatorContext.close();
});

test("spectator link for a nonexistent match shows a not-found message", async ({ page }) => {
  await page.goto("/matches/00000000-0000-0000-0000-000000000000/watch");
  await expect(page.getByText("Match not found")).toBeVisible();
  await expect(page.getByRole("button", { name: /^Point /})).toHaveCount(0);
});
