import { expect, test } from "./fixtures";

test("creates a city from a GeoJSON export, then reviews and publishes a draft", async ({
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
  const cityId = "1797000000001";
  const placeId = "1797000000002";
  const releaseId = "1797000000003";
  let placePayload:
    | {
        latitude: number;
        longitude: number;
        meeting_points: { latitude: number; longitude: number }[];
      }
    | undefined;
  await page.route("https://tile.openstreetmap.org/**", (route) =>
    route.fulfill({
      contentType: "image/png",
      body: Buffer.from(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0d8AAAAASUVORK5CYII=",
        "base64",
      ),
    }),
  );
  let approved = false;
  let published = false;
  const geometry = {
    type: "Polygon",
    coordinates: [
      [
        [86.95, 25.24],
        [87, 25.24],
        [87, 25.28],
        [86.95, 25.24],
      ],
    ],
  };
  const feature = {
    type: "Feature",
    geometry,
    properties: { ulbcode: "801354" },
  };
  await page.route("**/api/v2/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const reply = (data: unknown) =>
      route.fulfill({ json: { status: "success", data } });
    if (path.endsWith("/auth/refresh"))
      return reply({ user: admin, access_token: token });
    if (path.endsWith("/auth/me")) return reply(admin);
    if (path.endsWith("/geocode/search"))
      return reply([
        { lat: "25.25", lon: "87.01", display_name: "Station, Pilot City" },
      ]);
    const base = "/api/v2/admin/city-catalogue/cities";
    const city = {
      id: cityId,
      slug: "pilot-city",
      name: "Pilot City",
      version: approved ? 3 : 2,
      publication_version: published ? 1 : 0,
      active_release_id: published ? releaseId : null,
    };
    if (path === base && request.method() === "POST") {
      expect(request.postDataJSON()).toEqual({
        name: city.name,
        slug: city.slug,
        timezone: "Asia/Kolkata",
        boundary: geometry,
      });
      return reply({ id: city.id });
    }
    if (path === base) return reply({ rows: [city], has_more: false });
    if (path === `${base}/${cityId}/places` && request.method() === "POST") {
      placePayload = request.postDataJSON();
      return reply({ id: placeId });
    }
    if (path === `${base}/${cityId}/places`)
      return reply({
        rows: [
          {
            id: placeId,
            version: approved ? 2 : 1,
            approved,
            suppressed: false,
            data: {
              name: "Pilot Railway Station",
              locality: "City centre",
              meeting_points: [],
            },
          },
        ],
        has_more: false,
      });
    if (path === `${base}/${cityId}/places/${placeId}/review`) {
      expect(request.postDataJSON()).toEqual({
        approved: true,
        reason: "Verified during survey",
        version: 1,
      });
      approved = true;
      return reply({ id: placeId });
    }
    if (path === `${base}/${cityId}/release-preview`)
      return reply({
        ...city,
        draft_count: 1,
        approved_count: Number(approved),
        published_count: Number(published),
      });
    if (path === `${base}/${cityId}/releases`) {
      if (request.method() === "POST") {
        expect(request.postDataJSON()).toEqual({
          publication_version: 0,
          reason: "Publish surveyed places",
          version: 3,
        });
        published = true;
        return reply({ id: releaseId });
      }
      return reply({
        rows: published
          ? [
              {
                id: releaseId,
                place_count: 1,
                reason: "Publish surveyed places",
                created_at: "2026-12-12T05:00:00Z",
              },
            ]
          : [],
        has_more: false,
      });
    }
    return reply({});
  });

  await page.goto("/app/places");
  await expect(page).toHaveURL(/\/app\/places\/catalogue$/);
  await page.getByRole("button", { name: "Add city" }).click();
  const cityEditor = page.getByRole("dialog", { name: "Add city" });
  await cityEditor.getByLabel("City name").fill("Pilot City");
  await cityEditor.getByLabel("City slug").fill("pilot-city");
  const boundary = cityEditor.getByLabel("City boundary (GeoJSON)");
  await boundary.fill(
    JSON.stringify({
      type: "FeatureCollection",
      features: [feature, feature],
    }),
  );
  const saveCity = cityEditor.getByRole("button", {
    name: "Save",
    exact: true,
  });
  await saveCity.click();
  await expect(
    cityEditor.getByText(
      "Use a GeoJSON collection with exactly one city boundary feature.",
    ),
  ).toBeVisible();
  await boundary.fill(
    JSON.stringify({
      type: "FeatureCollection",
      features: [feature],
    }),
  );
  await saveCity.click();
  await expect(cityEditor).toHaveCount(0);
  await page.setViewportSize({ width: 390, height: 650 });
  await page.getByRole("button", { name: "Add place" }).click();
  const editor = page.getByRole("dialog", { name: "Add place" });
  const editorBody = editor.locator(".trip-dialog-body");
  const footer = editor.getByRole("button", { name: "Save", exact: true });
  await expect(footer).toBeInViewport();
  await expect
    .poll(() =>
      editorBody.evaluate((body) => body.scrollHeight > body.clientHeight),
    )
    .toBe(true);
  await editor.getByText("Map display", { exact: true }).click();
  await expect(editor.getByLabel("Map priority")).toBeVisible();
  await editor
    .getByRole("button", { name: "Add meeting point" })
    .scrollIntoViewIfNeeded();
  await expect(footer).toBeInViewport();
  await editor.getByLabel("Name", { exact: true }).fill("Test Station");
  await editor.getByLabel("Address", { exact: true }).fill("Station Road");
  const pointPreview = (await editor
    .getByRole("region", { name: "Map preview" })
    .boundingBox())!;
  expect(pointPreview.height).toBeLessThanOrEqual(104);
  await editor
    .getByRole("button", { name: "Pick from map · Place location" })
    .click();
  const placePicker = page.getByRole("dialog", { name: "Place location" });
  const searchField = (await placePicker.getByRole("searchbox").boundingBox())!;
  const searchButton = (await placePicker
    .getByRole("button", { name: "Search", exact: true })
    .boundingBox())!;
  expect(
    Math.abs(
      searchField.y + searchField.height - searchButton.y - searchButton.height,
    ),
  ).toBeLessThan(2);
  const zoom = (await placePicker
    .getByRole("button", { name: "Zoom in" })
    .boundingBox())!;
  expect(zoom.width).toBe(zoom.height);
  await expect(
    placePicker.getByRole("button", { name: "Confirm location" }),
  ).toBeInViewport();
  await expect(
    placePicker.getByRole("button", { name: "Confirm location" }),
  ).toBeDisabled();
  await page.keyboard.press("Escape");
  await expect(placePicker).toHaveCount(0);
  await expect(editor).toBeVisible();
  await editor
    .getByRole("button", { name: "Pick from map · Place location" })
    .click();
  await placePicker.getByRole("searchbox").press("Enter");
  await placePicker
    .getByRole("button", { name: "Station, Pilot City" })
    .click();
  await placePicker.getByRole("button", { name: "Confirm location" }).click();
  await editor.getByRole("button", { name: "Add meeting point" }).click();
  await editor.getByLabel("Gate 1 name").fill("Gate A");
  await editor
    .getByRole("button", { name: "Pick from map · Gate 1 location" })
    .click();
  const gatePicker = page.getByRole("dialog", { name: "Gate 1 location" });
  const map = gatePicker.getByRole("region", { name: "Interactive map" });
  await map.focus();
  await map.press("ArrowRight");
  const box = (await map.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 - 40, box.y + box.height / 2, {
    steps: 4,
  });
  await page.mouse.up();
  await gatePicker.getByRole("button", { name: "Confirm location" }).click();
  await editor.getByLabel("Source name").fill("Field survey");
  await editor.getByLabel("Source URL or survey reference").fill("Survey 1");
  await editor.getByLabel("License or permission").fill("Operator survey");
  await editor.getByLabel("Public attribution").fill("Operator");
  await editor.getByRole("checkbox", { name: /permission to store/ }).check();
  await footer.click();
  await expect(editor).toHaveCount(0);
  expect(placePayload).toMatchObject({ latitude: 25.25, longitude: 87.01 });
  expect(placePayload?.meeting_points[0]?.longitude).toBeGreaterThan(87.0107);
  await page.setViewportSize({ width: 1120, height: 760 });
  await page
    .getByRole("button", { name: "Actions for Pilot Railway Station" })
    .click();
  await page.getByText("Approve draft", { exact: true }).click();
  await page
    .getByRole("dialog")
    .getByLabel("Reason")
    .fill("Verified during survey");
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Confirm" })
    .click();
  await expect(page.getByText("Approved", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Releases", exact: true }).click();
  await page.getByRole("button", { name: "Publish draft" }).click();
  await page
    .getByRole("dialog")
    .getByLabel("Reason")
    .fill("Publish surveyed places");
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Confirm" })
    .click();
  await expect(page.getByText("Live", { exact: true })).toBeVisible();
});
