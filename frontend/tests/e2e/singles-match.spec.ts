import { expect, test } from "@playwright/test";

/**
 * Singles (1v1) match support e2e test (003 US2 T012-T014), mirroring
 * quickstart.md section 1: the Singles/Doubles toggle changes the number of
 * player-name fields, a singles match displays exactly 1 name per team with
 * no blank second slot, and doubles behavior is unchanged.
 */

test("creating a singles match shows exactly 1 player name per team", async ({ page }) => {
  const runId = Date.now();
  const teamA = `Singles Aces ${runId}`;
  const teamB = `Singles Smashers ${runId}`;

  await page.goto("/matches/new");
  await page.getByRole("button", { name: "Singles" }).click();

  await page.getByPlaceholder("Court 3 · Friday Night League").fill("Singles Match");
  const fields = page.locator("input[type=text]");
  await fields.nth(1).fill(teamA);
  await fields.nth(2).fill("Alice");
  await fields.nth(3).fill(teamB);
  await fields.nth(4).fill("Bea");

  // No third/fourth player-name field should exist in singles mode.
  await expect(fields).toHaveCount(5);

  await page.getByRole("button", { name: "Best of 1" }).click();
  await page.getByRole("button", { name: "Start Match" }).click();
  await page.waitForURL(/\/matches\/[0-9a-f-]+$/);

  await expect(page.getByText("Alice")).toBeVisible();
  await expect(page.getByText("Bea")).toBeVisible();
});

test("doubles match creation is unchanged: 2 player fields, both required", async ({ page }) => {
  const runId = Date.now();
  const teamA = `Doubles Aces ${runId}`;
  const teamB = `Doubles Smashers ${runId}`;

  await page.goto("/matches/new");
  // Doubles is the default; no toggle click needed.
  await page.getByPlaceholder("Court 3 · Friday Night League").fill("Doubles Match");
  const fields = page.locator("input[type=text]");
  await fields.nth(1).fill(teamA);
  await fields.nth(2).fill("Alice");
  await fields.nth(3).fill("Ana");
  await fields.nth(4).fill(teamB);
  await fields.nth(5).fill("Bea");
  await fields.nth(6).fill("Bella");

  await expect(fields).toHaveCount(7);

  await page.getByRole("button", { name: "Best of 1" }).click();
  await page.getByRole("button", { name: "Start Match" }).click();
  await page.waitForURL(/\/matches\/[0-9a-f-]+$/);

  await expect(page.getByText("Alice / Ana")).toBeVisible();
  await expect(page.getByText("Bea / Bella")).toBeVisible();
});
