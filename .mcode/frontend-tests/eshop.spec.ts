import { test, expect, type Page } from "@playwright/test";
import { signIn, addWatchToBag, emptyBag } from "./helpers";

const PRODUCT_LINK = 'a[href^="item/"], a[href^="/item/"]';
const ORDER_ROWS = ".orders-item:not(.orders-header)";

async function readOrderNumbers(page: Page): Promise<string[]> {
  return (await page.locator(ORDER_ROWS).locator(".order-number").allInnerTexts()).map((s) => s.trim());
}

test.describe("Catalog (anonymous)", () => {
  test("home page renders catalog, filters, sort and pager", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1, name: "Ready for a new adventure?" })).toBeVisible();
    await expect(page.getByRole("banner").getByRole("link", { name: "AdventureWorks home" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
    await expect(page.getByRole("link", { name: /^All \d+/ }).first()).toBeVisible();
    await expect(page.getByRole("combobox", { name: "Sort" })).toBeVisible();
    await expect(page.locator(PRODUCT_LINK)).toHaveCount(9);
    await expect(page.getByRole("navigation", { name: "Catalog pages" })).toBeVisible();
  });

  test("pagination and brand filter URLs render products", async ({ page }) => {
    await page.goto("/?page=2&brand=1");
    await expect(page.getByRole("heading", { level: 1, name: "Ready for a new adventure?" })).toBeVisible();
    await expect(page.locator(PRODUCT_LINK).first()).toBeVisible();
  });

  test("product detail page shows item and add button", async ({ page }) => {
    await page.goto("/item/99");
    await expect(page.getByRole("heading", { level: 1, name: "Adventurer GPS Watch" })).toBeVisible();
    // Anonymous users get a "Log in to purchase" submit button instead of "Add to shopping bag".
    await expect(page.getByRole("button", { name: "Log in to purchase" })).toBeVisible();
  });

  test("orders page redirects anonymous users to Identity login", async ({ page }) => {
    await page.goto("/user/orders");
    await expect(page).toHaveURL(/localhost:5223\/Account\/Login/);
  });
});

test.describe("Sign in (Identity.API on identitydb)", () => {
  test("valid credentials sign in and log out is offered", async ({ page }) => {
    await signIn(page);
    await page.getByRole("button", { name: "Account" }).click();
    await expect(page.getByRole("button", { name: "Log out" })).toBeVisible();
  });

  test("invalid password is rejected", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("link", { name: "Sign in" }).click();
    await page.getByRole("textbox", { name: "Username" }).fill("bob");
    await page.getByRole("textbox", { name: "Password" }).fill("WrongPass1$");
    await page.getByRole("button", { name: "Login" }).click();
    await expect(page).toHaveURL(/localhost:5223\/Account\/Login/);
    await expect(page.getByRole("button", { name: "Account" })).toHaveCount(0);
  });
});

test.describe("Cart and checkout (signed in)", () => {
  test("add to bag, change quantity, and remove", async ({ page }) => {
    await signIn(page);
    await emptyBag(page);
    await addWatchToBag(page);
    await expect(page.getByRole("link", { name: "Shopping bag, 1 item" })).toBeVisible();
    await page.goto("/cart");
    await expect(page.getByRole("heading", { level: 1, name: "Shopping bag" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Decrease quantity of Adventurer GPS Watch" })).toBeDisabled();
    await page.getByRole("button", { name: "Increase quantity of Adventurer GPS Watch" }).click();
    await expect(page.getByRole("link", { name: "Shopping bag, 2 items" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Check out" })).toBeVisible();
    await page.getByRole("button", { name: "Remove Adventurer GPS Watch from your bag" }).click();
    await expect(page.getByRole("button", { name: /^Remove .* from your bag$/ })).toHaveCount(0);
  });

  test("checkout page shows prefilled address and place order button", async ({ page }) => {
    await signIn(page);
    await emptyBag(page);
    await addWatchToBag(page);
    await page.goto("/checkout");
    await expect(page.getByRole("heading", { level: 1, name: "Checkout" })).toBeVisible();
    await expect(page.getByRole("textbox", { name: "Address" })).toHaveValue("15703 NE 61st Ct");
    await expect(page.getByRole("textbox", { name: "City" })).toHaveValue("Redmond");
    await expect(page.getByRole("link", { name: "Back to the shopping bag" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Place order" })).toBeVisible();
    await emptyBag(page);
  });
});

test.describe("Order lifecycle", () => {
  test("placed order is Submitted and then reaches Paid (PaymentProcessor OrderId fix)", async ({ page }) => {
    test.setTimeout(6 * 60_000);
    await signIn(page);
    await emptyBag(page);

    await page.goto("/user/orders");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const numbersBefore = await readOrderNumbers(page);

    await addWatchToBag(page);
    await page.goto("/checkout");
    await page.getByRole("button", { name: "Place order" }).click();
    await expect(page).toHaveURL(/\/user\/orders/);

    // Find the newly created order row.
    const rowsLoc = page.locator(ORDER_ROWS);
    let newNumber = "";
    await expect(async () => {
      await page.reload();
      const nums = await readOrderNumbers(page);
      const fresh = nums.filter((n) => n && !numbersBefore.includes(n));
      expect(fresh.length).toBeGreaterThan(0);
      newNumber = fresh[0];
    }).toPass({ timeout: 30_000 });

    const row = rowsLoc.filter({ has: page.locator(".order-number", { hasText: new RegExp(`^\\s*${newNumber}\\s*$`) }) });
    await expect(row).toContainText("$199.99");
    await expect(row.locator("span.status")).toHaveText("Submitted");

    // Poll up to ~3.5 minutes for Paid (grace period is ~1 min).
    await expect(async () => {
      await page.reload();
      await expect(row.locator("span.status")).toHaveText("Paid", { timeout: 5_000 });
    }).toPass({ timeout: 210_000, intervals: [5_000] });
    await expect(row.locator("span.status.paid")).toBeVisible();
  });
});
