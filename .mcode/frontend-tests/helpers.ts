import { Page, expect } from "@playwright/test";

export const USER = process.env.USERNAME1 || "bob";
export const PASS = process.env.PASSWORD || "Pass123$";

export async function signIn(page: Page) {
  await page.goto("/");
  await page.getByRole("link", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/localhost:5223\/Account\/Login/);
  await page.getByRole("textbox", { name: "Username" }).fill(USER);
  await page.getByRole("textbox", { name: "Password" }).fill(PASS);
  await page.getByRole("button", { name: "Login" }).click();
  await expect(page).toHaveURL(/localhost:5045\//);
  await expect(page.getByRole("button", { name: "Account" })).toBeVisible();
}

export async function addWatchToBag(page: Page) {
  await page.goto("/item/99");
  await expect(page.getByRole("heading", { level: 1, name: "Adventurer GPS Watch" })).toBeVisible();
  await page.getByRole("button", { name: "Add to shopping bag" }).click();
  await expect(page.getByRole("link", { name: /Shopping bag, \d+ item/ })).toBeVisible();
}

// Empty the bag so tests do not depend on state left by earlier tests.
export async function emptyBag(page: Page) {
  await page.goto("/cart");
  const remove = page.getByRole("button", { name: /^Remove .* from your bag$/ });
  await page.waitForLoadState("networkidle");
  while ((await remove.count()) > 0) {
    await remove.first().click();
    await page.waitForTimeout(800);
  }
}
