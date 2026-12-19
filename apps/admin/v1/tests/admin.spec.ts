import { entityAction } from "./fixtures";
import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";
import type { VehicleCategory } from "../src/types/domain";

const path = "/app/user/vehicle-categories";
const token = `e30.${Buffer.from(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + 3600 })).toString("base64url")}.signature`;
const user = {
  id: "test-admin",
  role: "ADMIN",
  first_name: "Test",
  last_name: "Admin",
  email: "admin@example.test",
  avatar_url: null,
};
function category(
  id: string,
  name: string,
  parent?: VehicleCategory,
): VehicleCategory {
  return {
    id,
    code: id,
    name,
    description: "Comfortable everyday journeys.",
    image_url: null,
    parent_id: parent?.id ?? null,
    parent_name: parent?.name ?? null,
    vehicle_type: "SEDAN",
    capacity: 4,
    fare_policy: null,
    base_fare: 80,
    per_kilometer: 18,
    per_minute: 3,
    is_active: true,
    effective_active: true,
    is_selectable: true,
    sort_order: 0,
    created_at: "2026-10-16T10:00:00.000Z",
    updated_at: "2026-10-16T10:00:00.000Z",
    _count: { children: 0, vehicles: 0 },
  };
}
async function mockWorkspace(page: Page, options: { empty?: boolean } = {}) {
  let records: VehicleCategory[] = options.empty
    ? []
    : [
        category("sedan", "Sedan"),
        { ...category("bike", "Bike"), vehicle_type: "BIKE", capacity: 1 },
      ];
  let expire = false;
  let refreshes = 0;
  await page.route("**/api/v2/**", async (route) => {
    const request = route.request();
    const endpoint = new URL(request.url()).pathname;
    const respond = (data: unknown, status = 200) =>
      route.fulfill({
        status,
        json: {
          status: status < 400 ? "success" : "error",
          data,
          message: status < 400 ? "Saved" : "Access token expired",
        },
      });
    if (endpoint.endsWith("/auth/refresh")) {
      refreshes++;
      return respond({ access_token: token, user });
    }
    if (endpoint.endsWith("/auth/logout")) return respond(null);
    if (endpoint.includes("/vehicle-categories")) {
      if (expire) {
        expire = false;
        return respond(null, 401);
      }
      if (request.method() === "GET") return respond(records);
      const body = request.postDataJSON();
      if (request.method() === "POST") {
        const parent = records.find((record) => record.id === body.parent_id);
        const created = {
          ...category(`new-${records.length}`, body.name, parent),
          ...body,
        };
        if (parent) {
          parent._count.children++;
          parent.is_selectable = false;
        }
        records.push(created);
        return respond(created, 201);
      }
      if (request.method() === "PATCH") {
        const id = endpoint.split("/").at(-1);
        records = records.map((record) =>
          record.id === id
            ? { ...record, ...body, effective_active: body.is_active }
            : record,
        );
        return respond(records.find((record) => record.id === id));
      }
    }
    return respond(null, 404);
  });
  return {
    refreshes: () => refreshes,
    expireNext: () => {
      expire = true;
    },
  };
}

test("navigation, category creation, subcategory creation, search, editing and modal keyboard behavior", async ({
  page,
}) => {
  await mockWorkspace(page);
  await page.goto(path);
  await expect(
    page.getByRole("heading", { name: "Vehicle categories", exact: true }),
  ).toBeVisible();
  await expect(
    page
      .getByRole("navigation", { name: "Primary navigation" })
      .getByRole("link", { name: "App" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Add category", exact: true }).click();
  await page.getByLabel("Category name", { exact: true }).fill("City rides");
  await page
    .getByLabel("Vehicle family", { exact: true })
    .selectOption("SEDAN");
  await page.getByLabel("Passenger seats", { exact: true }).fill("4");
  await expect(page.getByLabel("Base fare", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Create category" }).click();
  await expect(await entityAction(page, "Edit City rides")).toBeVisible();
  await (await entityAction(page, "Add subcategory under City rides")).click();
  await expect(page.getByLabel("Parent category", { exact: true })).toHaveValue(
    "new-2",
  );
  await page.getByLabel("Category name", { exact: true }).fill("Comfort ride");
  await page.getByRole("button", { name: "Create category" }).click();
  await expect(await entityAction(page, "Edit Comfort ride")).toBeVisible();
  await page.getByLabel("Search categories").fill("Comfort ride");
  await expect(
    page.getByRole("menuitem", { name: "Edit Sedan", includeHidden: true }),
  ).toHaveCount(0);
  await (await entityAction(page, "Edit Comfort ride")).click();
  await page.getByRole("switch", { name: "Enable category" }).click();
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(
    page.getByRole("table").getByText("Disabled", { exact: true }),
  ).toBeVisible();
  await page.getByLabel("Filter category status").selectOption("enabled");
  await expect(page.getByText("No matching categories")).toBeVisible();
  await page.getByRole("button", { name: "Clear filters" }).click();
  await (await entityAction(page, "Edit Sedan")).click();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  expect(
    await page.evaluate(() => localStorage.length + sessionStorage.length),
  ).toBe(0);
});

test("category creation saves its own fare and a new child does not inherit it", async ({
  page,
}) => {
  await mockWorkspace(page);
  await page.goto(path);
  await page.getByRole("button", { name: "Add category", exact: true }).click();
  await page.getByLabel("Category name", { exact: true }).fill("Priced parent");
  await page
    .getByRole("switch", { name: "Configure category fare", exact: true })
    .click();
  await page.locator("#category-fare-max_profit_km").fill("3");
  await page.locator("#category-fare-normal_fare_per_km").fill("12");
  await page.locator("#category-fare-profit_fare_per_km").fill("22");
  await page
    .getByRole("button", { name: "Create category", exact: true })
    .click();
  await (await entityAction(page, "Edit Priced parent")).click();
  await expect(page.locator("#category-fare-normal_fare_per_km")).toHaveValue(
    "12",
  );
  await page.getByRole("button", { name: "Cancel", exact: true }).click();
  await (
    await entityAction(page, "Add subcategory under Priced parent")
  ).click();
  await expect(
    page.getByRole("switch", { name: "Configure category fare", exact: true }),
  ).not.toBeChecked();
  await expect(page.locator("#category-fare-normal_fare_per_km")).toHaveCount(
    0,
  );
});

test("expired access token refreshes and retries without browser token storage", async ({
  page,
}) => {
  const workspace = await mockWorkspace(page);
  await page.goto(path);
  await expect(await entityAction(page, "Edit Sedan")).toBeVisible();
  workspace.expireNext();
  await page.getByRole("button", { name: "Refresh categories" }).click();
  await expect.poll(workspace.refreshes).toBe(2);
  expect(
    await page.evaluate(() => localStorage.length + sessionStorage.length),
  ).toBe(0);
});

test("unauthenticated direct route returns to login", async ({ page }) => {
  await page.route("**/api/v2/admin/auth/refresh", (route) =>
    route.fulfill({
      status: 401,
      json: { status: "error", message: "Session ended" },
    }),
  );
  await page.goto(path);
  await expect(page).toHaveURL(/\/login$/);
  await expect(
    page.getByRole("heading", { name: "Welcome to 1More Admin" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Add category", exact: true }),
  ).toHaveCount(0);
  await page.screenshot({ path: ".artifacts/admin-login.png", fullPage: true });
});

for (const browser of ["desktop", "mobile"]) {
  test(`Google sign-in works with popups blocked on ${browser}`, async ({
    page,
  }) => {
    if (browser === "mobile")
      await page.setViewportSize({ width: 390, height: 844 });
    const destination = `${path}?from=fixture#workspace`;
    await page.addInitScript(
      ({ mobile }) => {
        if (mobile) {
          Object.defineProperty(navigator, "userAgent", {
            value: "Fixture iPhone",
          });
        }
        window.open = () => {
          throw new Error("Browser blocked the popup");
        };
        let configuration: Parameters<
          NonNullable<typeof window.google>["accounts"]["id"]["initialize"]
        >[0];
        window.google = {
          accounts: {
            id: {
              initialize: (options) => {
                configuration = options;
              },
              renderButton: (element, options) => {
                const button = document.createElement("button");
                button.textContent = "Continue with Google";
                button.onclick = () => {
                  if (configuration.ux_mode !== "redirect") {
                    window.open("https://accounts.google.com");
                    return;
                  }
                  options.click_listener?.();
                  const google = new URL(
                    "https://accounts.google.com/fixture-signin",
                  );
                  google.searchParams.set("login_uri", configuration.login_uri);
                  window.location.assign(google.href);
                };
                element.replaceChildren(button);
              },
              disableAutoSelect: () => undefined,
            },
          },
        };
      },
      { mobile: browser === "mobile" },
    );

    await page.route(
      "https://accounts.google.com/fixture-signin?**",
      (route) => {
        const loginUri = new URL(route.request().url()).searchParams.get(
          "login_uri",
        );
        expect(new URL(loginUri!).pathname).toBe(
          "/api/v2/admin/auth/google/redirect",
        );
        return route.fulfill({
          contentType: "text/html",
          body: `<form method="post" action="${loginUri}"><input name="credential" value="test-only-identity"></form><script>document.forms[0].submit()</script>`,
        });
      },
    );
    const cookie =
      "fixture-admin-session=valid; HttpOnly; SameSite=Strict; Path=/api/v2/admin/auth";
    let attempts = 0;
    await page.route("**/api/v2/**", async (route) => {
      const request = route.request();
      const endpoint = new URL(request.url()).pathname;
      const signedIn = (await request.headerValue("cookie"))?.includes(
        "fixture-admin-session=valid",
      );
      if (endpoint.endsWith("/auth/google/redirect")) {
        expect(request.method()).toBe("POST");
        expect(request.postData()).toBe("credential=test-only-identity");
        attempts++;
        return route.fulfill({
          status: 303,
          headers:
            attempts === 1
              ? { location: "/login?google_error=denied" }
              : { location: "/login?google=success", "set-cookie": cookie },
        });
      }
      if (endpoint.endsWith("/auth/refresh")) {
        return route.fulfill(
          signedIn
            ? {
                json: {
                  status: "success",
                  data: { access_token: token, user },
                },
              }
            : { status: 401, json: { status: "error", message: "No session" } },
        );
      }
      return route.fulfill({
        headers: endpoint.endsWith("/auth/logout")
          ? { "set-cookie": `${cookie}; Max-Age=0` }
          : {},
        json: {
          status: "success",
          data: endpoint.endsWith("/vehicle-categories")
            ? [category("sedan", "Sedan")]
            : null,
        },
      });
    });
    await page.goto(destination);
    await expect(page).toHaveURL(/\/login$/);
    expect(
      await page.evaluate(() =>
        localStorage.getItem("onemore-admin-restore-blocked"),
      ),
    ).toBe("1");
    await page.getByRole("button", { name: "Continue with Google" }).click();
    await expect(page.getByRole("alert")).toContainText("does not have access");
    await page.getByRole("button", { name: "Continue with Google" }).click();
    await expect(page).toHaveURL(
      (url) => url.pathname + url.search + url.hash === destination,
    );
    expect(
      await page.evaluate(() => localStorage.length + sessionStorage.length),
    ).toBe(0);
    await page.getByRole("button", { name: "Sign out", exact: true }).click();
    await page
      .getByRole("dialog")
      .getByRole("button", { name: "Sign out", exact: true })
      .click();
    await expect(page).toHaveURL(/\/login$/);
    expect(page.context().pages()).toHaveLength(1);
  });
}

test("a Google return without a server session stays on sign-in", async ({
  page,
}) => {
  await page.addInitScript(() =>
    localStorage.setItem("onemore-admin-restore-blocked", "1"),
  );
  await page.route("**/api/v2/admin/auth/refresh", (route) =>
    route.fulfill({
      status: 401,
      json: { status: "error", message: "No session" },
    }),
  );
  await page.goto("/login?google=success");
  await expect(page.getByRole("alert")).toContainText(
    "Google sign-in could not be completed",
  );
  await expect(page).toHaveURL(/\/login$/);
});

test("desktop and mobile workspace remain bounded, including editor dialog", async ({
  page,
}) => {
  await mockWorkspace(page);
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto(path);
  await expect(await entityAction(page, "Edit Sedan")).toBeVisible();
  await page.screenshot({
    path: ".artifacts/admin-desktop.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Add category", exact: true }).click();
  await page.screenshot({
    path: ".artifacts/admin-editor.png",
    fullPage: true,
  });
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({
    path: ".artifacts/admin-mobile.png",
    fullPage: true,
  });
  await expect
    .poll(() =>
      page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    )
    .toBe(true);
  await page.getByRole("button", { name: "Add category", exact: true }).click();
  const dialog = await page.getByRole("dialog").boundingBox();
  expect(dialog?.width).toBeLessThan(390);
  await page.keyboard.press("Escape");
});

test("catalog requests retain their timeout when cancellation is enabled", async ({
  page,
}) => {
  await page.clock.install();
  await mockWorkspace(page);
  let pending = false;
  await page.route("**/api/v2/admin/vehicle-categories", () => {
    pending = true;
  });
  await page.goto(path);
  await expect.poll(() => pending).toBe(true);
  await page.clock.fastForward(25_100);
  await expect(page.getByRole("alert")).toContainText("too long to respond");
  await expect(
    page.getByRole("button", { name: "Try again", exact: true }),
  ).toBeVisible();
});

test("a second unauthorized response ends the session after one retry", async ({
  page,
}) => {
  await mockWorkspace(page);
  let calls = 0;
  await page.route("**/api/v2/admin/vehicle-categories", (route) => {
    calls++;
    return route.fulfill({
      status: 401,
      json: { status: "error", message: "Session revoked" },
    });
  });
  await page.goto(path);
  await expect(page).toHaveURL(/\/login$/);
  expect(calls).toBeGreaterThanOrEqual(2);
  expect(calls).toBeLessThanOrEqual(3);
});

test("signing out updates other open tabs without storing credentials", async ({
  page,
  context,
}) => {
  await mockWorkspace(page);
  const other = await context.newPage();
  await mockWorkspace(other);
  await page.goto(path);
  await other.goto(path);
  await expect(await entityAction(other, "Edit Sedan")).toBeVisible();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Sign out", exact: true })
    .click();
  await expect(page).toHaveURL(/\/login$/);
  await expect(other).toHaveURL(/\/login$/);
  expect(
    await other.evaluate(() => localStorage.length + sessionStorage.length),
  ).toBe(0);
});

test("successful saves keep hierarchy consistent if the follow-up refresh fails", async ({
  page,
}) => {
  await mockWorkspace(page);
  let saved = false;
  await page.route("**/api/v2/admin/vehicle-categories", (route) => {
    if (route.request().method() === "POST") saved = true;
    if (saved && route.request().method() === "GET")
      return route.fulfill({ status: 503, json: { status: "error" } });
    return route.fallback();
  });
  await page.goto(path);
  await (await entityAction(page, "Add subcategory under Sedan")).click();
  await page.getByLabel("Category name", { exact: true }).fill("Comfort");
  await page.getByRole("button", { name: "Create category" }).click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(await entityAction(page, "Edit Comfort")).toBeVisible();
  await expect(page.getByText(/1 subcategory.*Group/)).toBeVisible();
  await expect(page.getByRole("alert")).toContainText("could not complete");
});

test("rapid form submissions create a category once", async ({ page }) => {
  await mockWorkspace(page);
  let posts = 0;
  let release = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/v2/admin/vehicle-categories", async (route) => {
    if (route.request().method() === "POST") {
      posts++;
      await gate;
    }
    return route.fallback();
  });
  await page.goto(path);
  await page.getByRole("button", { name: "Add category", exact: true }).click();
  await page
    .getByLabel("Category name", { exact: true })
    .fill("Single creation");
  await page.getByRole("button", { name: "Create category" }).click();
  await expect.poll(() => posts).toBe(1);
  await page.locator("form.editor-form").evaluate((form) => {
    form.dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });
  release();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  expect(posts).toBe(1);
});

test("conflicting edits offer a deliberate reload of server state", async ({
  page,
}) => {
  await mockWorkspace(page);
  await page.route("**/api/v2/admin/vehicle-categories/sedan", (route) =>
    route.fulfill({
      status: 409,
      json: {
        status: "error",
        error_code: "CATEGORY_CONFLICT",
        message: "Another admin changed this category. Refresh and try again.",
      },
    }),
  );
  await page.goto(path);
  await (await entityAction(page, "Edit Sedan")).click();
  await page
    .getByLabel("Category name", { exact: true })
    .fill("My pending edit");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("alert")).toContainText("Another admin");
  await expect(page.getByLabel("Category name", { exact: true })).toHaveValue(
    "My pending edit",
  );
  await page.getByRole("button", { name: "Reload latest category" }).click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await (await entityAction(page, "Edit Sedan")).click();
  await expect(page.getByLabel("Category name", { exact: true })).toHaveValue(
    "Sedan",
  );
});

test("logout waits for an in-flight refresh and remains signed out", async ({
  page,
}) => {
  const workspace = await mockWorkspace(page);
  let refreshes = 0;
  let logouts = 0;
  let release = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/v2/admin/auth/refresh", async (route) => {
    refreshes++;
    if (refreshes > 1) await gate;
    return route.fallback();
  });
  await page.route("**/api/v2/admin/auth/logout", (route) => {
    logouts++;
    return route.fallback();
  });
  await page.goto(path);
  await expect(await entityAction(page, "Edit Sedan")).toBeVisible();
  workspace.expireNext();
  await page.getByRole("button", { name: "Refresh categories" }).click();
  await expect.poll(() => refreshes).toBe(2);
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Sign out", exact: true })
    .click();
  expect(logouts).toBe(0);
  release();
  await expect(page).toHaveURL(/\/login$/);
  expect(logouts).toBe(1);
  await expect(
    page.getByRole("button", { name: "Add category", exact: true }),
  ).toHaveCount(0);
});

test("malformed response envelopes produce a recoverable error", async ({
  page,
}) => {
  await mockWorkspace(page);
  await page.route("**/api/v2/admin/vehicle-categories", (route) =>
    route.fulfill({ json: null }),
  );
  await page.goto(path);
  await expect(page.getByRole("alert")).toContainText("unexpected response");
  await expect(
    page.getByRole("button", { name: "Try again", exact: true }),
  ).toBeVisible();
});

test("invalid catalog records cannot crash the workspace", async ({ page }) => {
  await mockWorkspace(page);
  await page.route("**/api/v2/admin/vehicle-categories", (route) =>
    route.fulfill({ json: { status: "success", data: [{ id: "broken" }] } }),
  );
  await page.goto(path);
  await expect(page.getByRole("alert")).toContainText("unexpected response");
  await expect(
    page.getByRole("heading", { name: "Vehicle categories", exact: true }),
  ).toBeVisible();
});

test("invalid category fare responses stay recoverable in the category editor", async ({
  page,
}) => {
  await mockWorkspace(page);
  let fault: Record<string, unknown> = {};
  await page.route("**/api/v2/admin/vehicle-categories", (route) =>
    route.fulfill({
      json: {
        status: "success",
        data: [{ ...category("sedan", "Sedan"), ...fault }],
      },
    }),
  );
  const validFare = {
    max_profit_km: 2,
    normal_fare_per_km: 10,
    profit_fare_per_km: 20,
  };
  for (const invalid of [
    { fare_policy: { ...validFare, profit_fare_per_km: 1000000.01 } },
    { fare_policy: { ...validFare, max_profit_km: 2.0001 } },
    { fare_policy: { ...validFare, unexpected_rate: 99 } },
    { updated_at: "2026-10-25" },
    { updated_at: "2026-02-30T00:00:00.000Z" },
  ]) {
    fault = invalid;
    await page.goto(path);
    await expect(page.getByRole("alert")).toContainText("unexpected response");
    await expect(
      page.getByRole("menuitem", { name: "Edit Sedan", includeHidden: true }),
    ).toHaveCount(0);
  }
  fault = { fare_policy: validFare, updated_at: "2026-10-25T00:00:00Z" };
  await page.getByRole("button", { name: "Try again", exact: true }).click();
  await expect(await entityAction(page, "Edit Sedan")).toBeVisible();
});

test("invalid session data never grants access to the workspace", async ({
  page,
}) => {
  await page.route("**/api/v2/admin/auth/refresh", (route) =>
    route.fulfill({
      json: {
        status: "success",
        data: { access_token: token, user: { ...user, role: "RIDER" } },
      },
    }),
  );
  await page.goto(path);
  await expect(page).toHaveURL(/\/login$/);
  await expect(
    page.getByRole("heading", { name: "Welcome to 1More Admin" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Add category", exact: true }),
  ).toHaveCount(0);
});

test("an inactive account ends the browser session", async ({ page }) => {
  await mockWorkspace(page);
  await page.route("**/api/v2/admin/vehicle-categories", (route) =>
    route.fulfill({
      status: 403,
      json: {
        status: "error",
        error_code: "USER_INACTIVE",
        message: "This account is suspended",
      },
    }),
  );
  await page.goto(path);
  await expect(page).toHaveURL(/\/login$/);
  await expect(
    page.getByRole("button", { name: "Add category", exact: true }),
  ).toHaveCount(0);
});

for (const failure of ["server", "connection"] as const) {
  test(`temporary ${failure} failure restoring a session allows retry without sending logout`, async ({
    page,
  }) => {
    await mockWorkspace(page);
    let fail = true;
    let logouts = 0;
    await page.route("**/api/v2/admin/auth/logout", (route) => {
      logouts++;
      return route.fallback();
    });
    await page.route("**/api/v2/admin/auth/refresh", (route) => {
      if (!fail) return route.fallback();
      return failure === "connection"
        ? route.abort("connectionreset")
        : route.fulfill({
            status: 503,
            json: {
              status: "error",
              error_code: "DATABASE_BUSY",
              message: "Database temporarily busy",
            },
          });
    });
    await page.goto(path);
    await expect(
      page.getByRole("heading", {
        name: "Connection interrupted",
        exact: true,
      }),
    ).toBeVisible();
    expect(logouts).toBe(0);
    expect(
      await page.evaluate(() =>
        localStorage.getItem("onemore-admin-restore-blocked"),
      ),
    ).toBeNull();
    fail = false;
    await page
      .getByRole("button", { name: "Retry connection", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Vehicle categories", exact: true }),
    ).toBeVisible();
    expect(logouts).toBe(0);
  });
}

test("a temporary refresh failure keeps the authenticated workspace and recovers on retry", async ({
  page,
}) => {
  const workspace = await mockWorkspace(page);
  let fail = false;
  let logouts = 0;
  await page.route("**/api/v2/admin/auth/logout", (route) => {
    logouts++;
    return route.fallback();
  });
  await page.route("**/api/v2/admin/auth/refresh", (route) =>
    fail
      ? route.fulfill({
          status: 503,
          json: { status: "error", message: "Temporary database outage" },
        })
      : route.fallback(),
  );
  await page.goto(path);
  await expect(
    page.getByRole("heading", { name: "Vehicle categories", exact: true }),
  ).toBeVisible();
  fail = true;
  workspace.expireNext();
  await page.getByRole("button", { name: "Refresh categories" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page).toHaveURL(new RegExp(`${path}$`));
  await expect(
    page.getByRole("button", { name: "Sign out", exact: true }),
  ).toBeVisible();
  expect(logouts).toBe(0);
  fail = false;
  workspace.expireNext();
  await page
    .getByRole("button", { name: "Refresh categories", exact: true })
    .click();
  await expect(page.getByRole("alert")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Actions for Sedan", exact: true }),
  ).toBeVisible();
  expect(logouts).toBe(0);
});

test("a tab with a temporary restore failure does not sign out another authenticated tab", async ({
  page,
  context,
}) => {
  await mockWorkspace(page);
  await page.goto(path);
  await expect(
    page.getByRole("heading", { name: "Vehicle categories", exact: true }),
  ).toBeVisible();
  const other = await context.newPage();
  await mockWorkspace(other);
  let logouts = 0;
  await other.route("**/api/v2/admin/auth/logout", (route) => {
    logouts++;
    return route.fallback();
  });
  await other.route("**/api/v2/admin/auth/refresh", (route) =>
    route.fulfill({
      status: 503,
      json: { status: "error", message: "Temporary failure" },
    }),
  );
  await other.goto(path);
  await expect(
    other.getByRole("heading", { name: "Connection interrupted", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Refresh categories" }).click();
  await expect(
    page.getByRole("button", { name: "Actions for Sedan", exact: true }),
  ).toBeVisible();
  await expect(page).toHaveURL(new RegExp(`${path}$`));
  expect(logouts).toBe(0);
});

test("a timed-out session refresh leaves the cookie session available for retry", async ({
  page,
}) => {
  await page.clock.install();
  await mockWorkspace(page);
  let stalled = true;
  let requested = false;
  let logouts = 0;
  await page.route("**/api/v2/admin/auth/logout", (route) => {
    logouts++;
    return route.fallback();
  });
  await page.route("**/api/v2/admin/auth/refresh", (route) => {
    requested = true;
    if (!stalled) return route.fallback();
  });
  await page.goto(path);
  await expect.poll(() => requested).toBe(true);
  await page.clock.fastForward(60_100);
  await expect(
    page.getByRole("heading", { name: "Connection interrupted", exact: true }),
  ).toBeVisible();
  expect(logouts).toBe(0);
  stalled = false;
  await page
    .getByRole("button", { name: "Retry connection", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Vehicle categories", exact: true }),
  ).toBeVisible();
  expect(logouts).toBe(0);
});

test("an old permission failure cannot clear a newer explicit sign-in", async ({
  page,
}) => {
  await mockWorkspace(page);
  let requested = false;
  let release = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/v2/admin/session-race-fixture", async (route) => {
    requested = true;
    await gate;
    await route.fulfill({
      status: 403,
      json: {
        status: "error",
        error_code: "ADMIN_ACCESS_DENIED",
        message: "Old session denied",
      },
    });
  });
  await page.goto(path);
  await expect(
    page.getByRole("heading", { name: "Vehicle categories", exact: true }),
  ).toBeVisible();
  // Exercise the real request/session modules while controlling response order.
  await page.evaluate(async () => {
    const modulePath = "/src/lib/api-client.ts";
    const { apiRequest } = await import(modulePath);
    void apiRequest("/admin/session-race-fixture").catch(() => {});
  });
  await expect.poll(() => requested).toBe(true);
  await page.evaluate(
    async ({ token, user }) => {
      const modulePath = "/src/lib/session.ts";
      const { rememberSignedInSession } = await import(modulePath);
      rememberSignedInSession(token, user);
    },
    { token, user },
  );
  const response = page.waitForResponse((result) =>
    result.url().includes("session-race-fixture"),
  );
  release();
  await response;
  await page.getByRole("button", { name: "Refresh categories" }).click();
  await expect(
    page.getByRole("button", { name: "Actions for Sedan", exact: true }),
  ).toBeVisible();
  await expect(page).toHaveURL(new RegExp(`${path}$`));
  expect(
    await page.evaluate(() =>
      localStorage.getItem("onemore-admin-restore-blocked"),
    ),
  ).toBeNull();
});
