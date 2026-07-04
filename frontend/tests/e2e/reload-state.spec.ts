import { expect, test } from "@playwright/test";

test("live scoring state survives a hard reload (FR-007)", async ({ page }) => {
  await page.goto("/matches/new");

  await page.getByPlaceholder("Court 3 · Friday Night League").fill("Reload Test Match");
  const fields = page.locator("input[type=text]");
  await fields.nth(1).fill("Net Ninjas"); // Team A name
  await fields.nth(2).fill("Alice"); // Team A player 1
  await fields.nth(3).fill("Ana"); // Team A player 2
  await fields.nth(4).fill("Baseline Bandits"); // Team B name
  await fields.nth(5).fill("Bea"); // Team B player 1
  await fields.nth(6).fill("Bella"); // Team B player 2

  await page.getByRole("button", { name: "Start Match" }).click();
  await page.waitForURL(/\/matches\/[0-9a-f-]+$/);

  const pointButtonA = page.getByRole("button", { name: /^Point Net Ninjas$/ });
  await pointButtonA.click();
  await expect(page.getByText("15", { exact: true })).toBeVisible();
  await pointButtonA.click();
  await expect(page.getByText("30", { exact: true })).toBeVisible();

  await page.reload();

  await expect(page.getByText("30", { exact: true })).toBeVisible();
  await expect(page.getByText("Love", { exact: true })).toBeVisible();
});
