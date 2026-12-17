import { entityAction, expect, test } from "./fixtures";
import type { Offer } from "../src/modules/engagement/promotional-offers.api";
import type { ImageUpload } from "../src/lib/image-upload";

test("creates a targeted offer with multiple images and updates its destination", async ({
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
  let offer: Offer | null = null;
  let publishedName = "Published Barari gate";
  const writes: (Offer & { image_uploads: ImageUpload[] })[] = [];
  const preciseExpiry = "2099-12-31T18:00:42.000Z";
  const accounts = [
    {
      id: "rider-a",
      first_name: "Asha",
      last_name: "Rider",
      email: "asha@example.test",
      avatar_url: null,
      role: "RIDER",
      status: "ACTIVE",
    },
    {
      id: "rider-b",
      first_name: "Dev",
      last_name: "Driver",
      email: "dev@example.test",
      avatar_url: null,
      role: "DRIVER",
      status: "ACTIVE",
    },
  ];
  const png = Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0d8AAAAASUVORK5CYII=",
    "base64",
  );
  await page.route("https://tile.openstreetmap.org/**", (route) =>
    route.fulfill({ contentType: "image/png", body: png }),
  );
  await page.route("**/api/v2/**", async (route) => {
    const request = route.request();
    const { pathname } = new URL(request.url());
    const respond = (data: unknown) =>
      route.fulfill({ json: { status: "success", data } });
    if (pathname.endsWith("/auth/refresh"))
      return respond({ user: admin, access_token: token });
    if (pathname.endsWith("/auth/me")) return respond(admin);
    if (pathname.endsWith("/geocode/search")) {
      expect(new URL(request.url()).searchParams.get("q")).toBe("Bhagalpur");
      expect(new URL(request.url()).searchParams.get("suggest")).toBe("true");
      return respond([
        {
          lat: "25.25",
          lon: "87.01",
          display_name: "Bhagalpur, Bihar",
          attribution: "GeoNames",
        },
      ]);
    }
    if (pathname.endsWith("/city-catalogue/viewport")) {
      return respond({
        attributions: ["1More field survey"],
        features: [
          {
            id: "curated-1",
            geometry: { coordinates: [87.01, 25.25] },
            properties: { name: publishedName },
          },
        ],
      });
    }
    if (pathname.endsWith("/admin/users")) {
      const query = new URL(request.url()).searchParams.get("query") ?? "";
      return respond({
        users: accounts.filter((account) =>
          account.email.includes(query.toLowerCase()),
        ),
        total: accounts.length,
        page: 1,
        page_size: 20,
      });
    }
    if (pathname.endsWith("/accounts")) return respond(accounts);
    if (pathname.endsWith("/admin/promotional-offers")) {
      if (request.method() === "GET")
        return respond({
          rows:
            offer?.kind === new URL(request.url()).searchParams.get("kind")
              ? [offer]
              : [],
          total:
            offer?.kind === new URL(request.url()).searchParams.get("kind")
              ? 1
              : 0,
          page: 1,
          page_size: 25,
        });
      const update = request.postDataJSON();
      writes.push(update);
      offer = {
        ...update,
        coupon: update.coupon
          ? { ...update.coupon, expiresAt: preciseExpiry }
          : null,
        id: "offer-fixture",
        revision: 1,
        images: [
          "https://example.invalid/one.webp",
          "https://example.invalid/two.webp",
        ],
      };
      return respond(offer);
    }
    if (pathname.endsWith("/admin/promotional-offers/offer-fixture")) {
      const update = request.postDataJSON();
      writes.push(update);
      offer = { ...update, id: "offer-fixture", revision: 2 };
      return respond(offer);
    }
    return respond({});
  });
  await page.goto("/app/user/banner");
  await page
    .getByRole("button", { name: "Create banner", exact: true })
    .click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Title", { exact: true }).fill("Bhagalpur weekend");
  await dialog.getByLabel("Who can see this banner?").selectOption("SELECTED");
  await dialog.getByRole("button", { name: "Select accounts" }).click();
  await dialog.getByLabel("Search selected accounts").fill("asha");
  await dialog
    .getByRole("button", { name: "Add Asha Rider to selected accounts" })
    .click();
  await dialog.getByLabel("Search selected accounts").fill("dev");
  await dialog
    .getByRole("button", { name: "Add Dev Driver to selected accounts" })
    .click();
  await dialog.getByRole("button", { name: "Done", exact: true }).click();
  await dialog.getByRole("button", { name: "Exclude accounts" }).click();
  await dialog.getByLabel("Search excluded accounts").fill("dev");
  await dialog
    .getByRole("button", { name: "Add Dev Driver to excluded accounts" })
    .click();
  await dialog.getByRole("button", { name: "Done", exact: true }).click();
  await dialog.getByRole("switch", { name: "Limit to coverage areas" }).click();
  await dialog.getByRole("button", { name: "Add area" }).click();
  await dialog.getByRole("button", { name: /Pick from map/ }).click();
  const picker = page.getByRole("dialog", { name: "Coverage area 1 centre" });
  await picker.getByRole("searchbox").fill("Bhagalpur");
  await expect(picker.getByText("GeoNames", { exact: true })).toBeVisible();
  await picker
    .getByRole("button", { name: "Bhagalpur, Bihar GeoNames" })
    .click();
  await expect(
    picker.getByText("Published Barari gate", { exact: true }),
  ).toBeVisible();
  publishedName = "Updated Barari gate";
  await page.evaluate(() =>
    document.dispatchEvent(new Event("visibilitychange")),
  );
  await expect(
    picker.getByText("Updated Barari gate", { exact: true }),
  ).toBeVisible();
  await picker.getByRole("button", { name: "Confirm location" }).click();
  await dialog.getByLabel("Radius (km)").fill("3");
  await dialog.locator("#banner-files").setInputFiles([
    { name: "first.png", mimeType: "image/png", buffer: png },
    { name: "second.png", mimeType: "image/png", buffer: png },
  ]);
  await expect(
    dialog.getByRole("button", { name: "Remove first.png" }),
  ).toBeVisible();
  expect(writes).toHaveLength(0);
  await expect(dialog.getByLabel("Image URLs")).toHaveCount(0);
  await dialog.getByRole("switch", { name: "Show on home" }).click();
  await dialog
    .getByRole("button", { name: "Create banner", exact: true })
    .click();
  const row = page.getByRole("article", { name: "Bhagalpur weekend" });
  await expect(row).toContainText("Live");
  expect(writes[0]).toMatchObject({
    audienceType: "SELECTED",
    selectedUserIds: ["rider-a", "rider-b"],
    blacklistedUserIds: ["rider-b"],
    isLocationBased: true,
    enabled: true,
    locations: [{ latitude: 25.25, longitude: 87.01, radiusKm: 3 }],
    images: [],
  });
  expect(writes[0]?.image_uploads.map((image) => image.file_name)).toEqual([
    "first.png",
    "second.png",
  ]);
  await page.setViewportSize({ width: 390, height: 650 });
  await (await entityAction(row, "Edit banner")).click();
  const bounds = await dialog.boundingBox();
  expect(bounds!.width).toBeLessThan(390);
  expect(bounds!.height).toBeLessThan(650);
  await dialog.getByRole("button", { name: "Remove saved image 1" }).click();
  await dialog.getByLabel("Destination").selectOption("saved-places");
  await dialog.getByRole("button", { name: "Save changes" }).click();
  await expect(row).toContainText("Saved Places");
  expect(writes[1]).toMatchObject({
    revision: 1,
    locations: [{ latitude: 25.25, longitude: 87.01, radiusKm: 3 }],
    route: "saved-places",
    images: ["https://example.invalid/two.webp"],
    image_uploads: [],
  });
  await page.goto("/app/user/coupon");
  await page
    .getByRole("button", { name: "Create coupon", exact: true })
    .click();
  await dialog.getByLabel("Title", { exact: true }).fill("Driver coupon");
  await dialog.getByLabel("Available to").selectOption("DRIVER");
  await dialog.getByLabel("Discount type").selectOption("FIXED");
  await dialog.getByLabel("Coupon code").fill("DRIVER25");
  await dialog.getByLabel("Discount (₹)").fill("25");
  await dialog.getByLabel("Expiry (local time)").fill("2099-12-31T18:00");
  await dialog.getByLabel("Total redemptions").fill("10");
  await dialog.getByLabel("Redemptions per account").fill("2");
  await dialog
    .locator("#banner-files")
    .setInputFiles({ name: "coupon.png", mimeType: "image/png", buffer: png });
  await dialog.getByRole("switch", { name: "Show at checkout" }).click();
  await dialog
    .getByRole("button", { name: "Create coupon", exact: true })
    .click();
  await expect(
    page.getByRole("article", { name: "Driver coupon" }),
  ).toContainText("₹25 off");
  expect(writes[2]).toMatchObject({
    kind: "COUPON",
    coupon: {
      code: "DRIVER25",
      role: "DRIVER",
      mode: "FIXED",
      value: 25,
      limit: 10,
      accountLimit: 2,
    },
  });
  const couponCard = page.getByRole("article", { name: "Driver coupon" });
  await (await entityAction(couponCard, "Edit coupon")).click();
  await dialog
    .getByLabel("Title", { exact: true })
    .fill("Updated driver coupon");
  await dialog.getByRole("button", { name: "Save changes" }).click();
  await expect(
    page.getByRole("article", { name: "Updated driver coupon" }),
  ).toBeVisible();
  expect(writes[3]?.coupon?.expiresAt).toBe(preciseExpiry);
});
