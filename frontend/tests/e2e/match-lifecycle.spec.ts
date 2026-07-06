import { expect, test, type Page } from "@playwright/test";

/**
 * Full lifecycle e2e test mirroring quickstart.md's golden path (T073):
 * create -> score -> deuce -> tie-break -> pause/resume -> undo -> end.
 *
 * Uses BEST_OF_1 so a single set decides the match, and drives games with an
 * exact win/loss sequence per game (no accidental deuces) so the running
 * games tally lands on precisely 6-6 without either side clinching the set
 * early (scoring_engine.py's set-win check only fires once a side reaches
 * 6 games with a 2-game lead).
 */

async function awardPoints(page: Page, buttonName: RegExp, count: number) {
  const button = page.getByRole("button", { name: buttonName });
  for (let i = 0; i < count; i++) {
    await button.click();
  }
}

test("full match lifecycle: create, score, deuce, tie-break, pause/resume, undo, end", async ({
  page,
}) => {
  const runId = Date.now();
  const teamA = `Lifecycle Aces ${runId}`;
  const teamB = `Lifecycle Smashers ${runId}`;

  // 1. Create match (BEST_OF_1, tie-break enabled by default).
  await page.goto("/matches/new");
  await page.getByPlaceholder("Court 3 · Friday Night League").fill("Lifecycle Match");
  const fields = page.locator("input[type=text]");
  await fields.nth(1).fill(teamA);
  await fields.nth(2).fill("Alice");
  await fields.nth(3).fill("Ana");
  await fields.nth(4).fill(teamB);
  await fields.nth(5).fill("Bea");
  await fields.nth(6).fill("Bella");
  await page.getByRole("button", { name: "Best of 1" }).click();
  await page.getByRole("button", { name: "Start Match" }).click();
  await page.waitForURL(/\/matches\/[0-9a-f-]+$/);

  const pointA = page.getByRole("button", { name: new RegExp(`^Point ${teamA}$`) });
  const pointB = page.getByRole("button", { name: new RegExp(`^Point ${teamB}$`) });
  const gamesA = page.getByTestId("games-a");
  const gamesB = page.getByTestId("games-b");
  const pointsA = page.getByTestId("points-a");
  const pointsB = page.getByTestId("points-b");

  await expect(pointsA).toHaveText("Love");
  await expect(pointsB).toHaveText("Love");

  // 2. Score a straight game for Team A: 15 -> 30 -> 40 -> Game.
  await pointA.click();
  await expect(pointsA).toHaveText("15");
  await pointA.click();
  await expect(pointsA).toHaveText("30");
  await pointA.click();
  await expect(pointsA).toHaveText("40");
  await pointA.click();
  await expect(gamesA).toHaveText("1");
  await expect(pointsA).toHaveText("Love");

  // 3. Drive to deuce, then Advantage, back to Deuce, then Team A closes the game.
  await awardPoints(page, new RegExp(`^Point ${teamA}$`), 3);
  await awardPoints(page, new RegExp(`^Point ${teamB}$`), 3);
  await expect(page.getByTestId("deuce-advantage-banner").getByText("Deuce")).toBeVisible();
  await pointA.click();
  await expect(page.getByText(`Advantage ${teamA}`)).toBeVisible();
  await pointB.click();
  await expect(page.getByTestId("deuce-advantage-banner").getByText("Deuce")).toBeVisible();
  await pointA.click();
  await expect(page.getByText(`Advantage ${teamA}`)).toBeVisible();
  await pointA.click();
  await expect(gamesA).toHaveText("2");
  await expect(pointsA).toHaveText("Love");

  // 4. Reload mid-game to prove score state survives a hard refresh (FR-007).
  await pointA.click();
  await expect(pointsA).toHaveText("15");
  await page.reload();
  await expect(gamesA).toHaveText("2");
  await expect(pointsA).toHaveText("15");

  // 5. Undo the last point.
  await page.getByRole("button", { name: "Undo last point" }).click();
  await expect(pointsA).toHaveText("Love");
  await expect(gamesA).toHaveText("2");

  // 6. Drive games to exactly 6-6 to trigger a tie-break, alternating winners
  //    so neither side ever holds a 2-game lead at >=6 games.
  const gameWinners: Array<"A" | "B"> = ["B", "B", "A", "B", "A", "B", "A", "B", "A", "B"];
  for (const winner of gameWinners) {
    await awardPoints(page, new RegExp(`^Point ${winner === "A" ? teamA : teamB}$`), 4);
  }
  await expect(gamesA).toHaveText("6");
  await expect(gamesB).toHaveText("6");
  await expect(page.getByTestId("points-header")).toHaveText("Tie-break");
  await expect(pointsA).toHaveText("0");
  await expect(pointsB).toHaveText("0");

  // Reload mid-tie-break: numeric display (not Love/15/30/40) must survive (FR-007).
  await pointA.click();
  await pointA.click();
  await expect(pointsA).toHaveText("2");
  await page.reload();
  await expect(page.getByTestId("points-header")).toHaveText("Tie-break");
  await expect(pointsA).toHaveText("2");

  // 7. Pause mid-tie-break: banner shown, scoring disabled, Home labels it Paused.
  await page.getByRole("button", { name: "Pause match" }).click();
  await expect(page.getByText("Match Paused")).toBeVisible();
  await expect(pointA).toBeDisabled();
  await expect(pointB).toBeDisabled();

  await page.goto("/");
  const matchCard = page.locator("a").filter({ hasText: teamA });
  await expect(matchCard.getByText("Paused")).toBeVisible();
  await matchCard.click();
  await page.waitForURL(/\/matches\/[0-9a-f-]+$/);

  // 8. Resume: banner gone, buttons re-enabled, score unchanged.
  await page.getByRole("button", { name: "Resume match" }).click();
  await expect(page.getByText("Match Paused")).not.toBeVisible();
  await expect(pointsA).toHaveText("2");
  await expect(pointA).toBeEnabled();

  // 9. Finish the tie-break (win by 2, min 7) to complete the BEST_OF_1 match.
  await awardPoints(page, new RegExp(`^Point ${teamA}$`), 5);
  await expect(page.getByText(`${teamA} won the match`)).toBeVisible();
  const endButton = page.getByRole("button", { name: "End match" });
  await expect(endButton).toBeEnabled();

  // 10. End the match.
  await endButton.click();
  await expect(page.getByText("Match Ended")).toBeVisible();
  await expect(pointA).toBeDisabled();

  // 11. Home screen now lists it under Past Matches only.
  await page.goto("/");
  const pastCard = page.locator("a").filter({ hasText: teamA });
  await expect(pastCard.getByText("Completed")).toBeVisible();
});
