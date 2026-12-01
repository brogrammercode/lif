import { expect, test } from "./fixtures";

test("opens weekly standings and switches between saved months and years", async ({
  page,
}) => {
  const admin = {
    id: "admin-fixture",
    role: "ADMIN",
    first_name: "Test",
    last_name: "Admin",
    email: "admin@example.test",
    avatar_url: null,
  };
  const token = `e30.${Buffer.from(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + 3600 })).toString("base64url")}.fixture`;
  await page.route("**/api/v2/**", async (route) => {
    const { pathname, searchParams } = new URL(route.request().url());
    const reply = (data: unknown) =>
      route.fulfill({ json: { status: "success", data } });
    if (pathname.endsWith("/auth/refresh"))
      return reply({ user: admin, access_token: token });
    if (pathname.endsWith("/auth/me")) return reply(admin);
    if (!pathname.endsWith("/admin/leaderboard")) return reply({});
    expect(pathname).toBe("/api/v2/admin/leaderboard");
    const period = searchParams.get("period");
    const periods =
      period === "monthly"
        ? ["2026-02-01", "2026-01-01"]
        : period === "yearly"
          ? ["2026-01-01", "2025-01-01"]
          : [];
    const selected = searchParams.get("period_start") ?? periods[0];
    const name =
      searchParams.get("role") === "DRIVER"
        ? "Priya D."
        : selected === "2025-01-01"
          ? "Archived Rider"
          : selected === "2026-01-01"
            ? "January Rider"
            : "Kiran R.";
    return reply({
      period_start: selected ?? null,
      refreshed_at: "2026-02-01T00:00:00Z",
      periods,
      has_more: false,
      rows: [
        { user_id: "account", name, avatar_url: null, rank: 1, streak: 4 },
      ],
    });
  });

  await page.goto("/app/leaderboard");
  await expect(page).toHaveURL(/\/app\/leaderboard\/weekly$/);
  const rankings = page.getByRole("list", { name: "Rankings" });
  await expect(rankings).toContainText("Kiran R.");
  await expect(page.getByLabel("Month")).toHaveCount(0);
  await expect(page.getByLabel("Year")).toHaveCount(0);
  await page.getByLabel("Accounts").selectOption("DRIVER");
  await expect(rankings).toContainText("Priya D.");

  const tabs = page.getByRole("navigation", { name: "Leaderboard periods" });
  await tabs.getByRole("link", { name: "Monthly" }).click();
  await expect(page.getByRole("option", { name: "Jan, 2026" })).toHaveCount(1);
  await page.getByLabel("Month", { exact: true }).selectOption("2026-01-01");
  await expect(rankings).toContainText("January Rider");
  await tabs.getByRole("link", { name: "Yearly" }).click();
  await page
    .getByLabel("Year", { exact: true })
    .selectOption({ label: "2025" });
  await expect(rankings).toContainText("Archived Rider");
});
