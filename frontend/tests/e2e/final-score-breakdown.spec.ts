import { expect, test } from "@playwright/test";

/**
 * Final score breakdown e2e test (003 US3 T021), mirroring quickstart.md
 * section 3: once a match completes, the full set-by-set score is shown on
 * both the organizer's Live Scoring page and the spectator view.
 */

test("completed match shows the full set-by-set breakdown, straight sets", async ({
  browser,
}) => {
  const runId = Date.now();
  const teamA = `Breakdown Aces ${runId}`;
  const teamB = `Breakdown Smashers ${runId}`;

  const organizerContext = await browser.newContext();
  const organizerPage = await organizerContext.newPage();

  await organizerPage.goto("/matches/new");
  await organizerPage.getByPlaceholder("Court 3 · Friday Night League").fill("Breakdown Match");
  const fields = organizerPage.locator("input[type=text]");
  await fields.nth(1).fill(teamA);
  await fields.nth(2).fill("Alice");
  await fields.nth(3).fill("Ana");
  await fields.nth(4).fill(teamB);
  await fields.nth(5).fill("Bea");
  await fields.nth(6).fill("Bella");
  await organizerPage.getByRole("button", { name: "Best of 3" }).click();
  await organizerPage.getByRole("button", { name: "Start Match" }).click();
  await organizerPage.waitForURL(/\/matches\/[0-9a-f-]+$/);
  const matchId = organizerPage.url().split("/matches/")[1];

  const pointA = organizerPage.getByRole("button", { name: new RegExp(`^Point ${teamA}$`) });
  const pointB = organizerPage.getByRole("button", { name: new RegExp(`^Point ${teamB}$`) });

  async function playStraightGame(winner: "A" | "B") {
    const button = winner === "A" ? pointA : pointB;
    for (let i = 0; i < 4; i++) {
      await button.click();
    }
  }

  // Set 1: Team A wins 6-4.
  for (const winner of ["B", "B", "B", "B", "A", "A", "A", "A", "A", "A"] as const) {
    await playStraightGame(winner);
  }
  // Set 2: Team A wins 6-3, clinching the BEST_OF_3 match 2-0.
  for (const winner of ["B", "B", "B", "A", "A", "A", "A", "A", "A"] as const) {
    await playStraightGame(winner);
  }

  await expect(organizerPage.getByText(`${teamA} won the match`)).toBeVisible();
  await organizerPage.getByRole("button", { name: "End match" }).click();

  await expect(organizerPage.getByTestId("set-breakdown")).toHaveText("6-4, 6-3");

  const spectatorContext = await browser.newContext();
  const spectatorPage = await spectatorContext.newPage();
  await spectatorPage.goto(`/matches/${matchId}/watch`);
  await expect(spectatorPage.getByTestId("set-breakdown")).toHaveText("6-4, 6-3");

  await organizerContext.close();
  await spectatorContext.close();
});
