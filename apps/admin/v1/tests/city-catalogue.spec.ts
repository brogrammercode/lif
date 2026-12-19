import { expect, test } from "./fixtures";
import { readFile } from "node:fs/promises";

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
  const batchId = "1797000000005";
  const markerIconUrl = "https://assets.example.test/place-icon.png";
  const markerImage = Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0d8AAAAASUVORK5CYII=",
    "base64",
  );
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
      body: markerImage,
    }),
  );
  await page.route(markerIconUrl, (route) =>
    route.fulfill({ contentType: "image/png", body: markerImage }),
  );
  let approved = false;
  let published = false;
  let appliedImport = false;
  let stagedImport: {
    id: string;
    summary: {
      total: number;
      create: number;
      update: number;
      skipped: number;
      duplicates: number;
    };
    checks: Record<string, unknown>[];
  } | null = null;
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
    const url = new URL(request.url());
    const path = url.pathname;
    const reply = (data: unknown) =>
      route.fulfill({ json: { status: "success", data } });
    if (path.endsWith("/auth/refresh"))
      return reply({ user: admin, access_token: token });
    if (path.endsWith("/auth/me")) return reply(admin);
    if (path.endsWith("/city-catalogue/viewport"))
      return reply({
        features:
          Number(url.searchParams.get("zoom")) < 12
            ? [
                {
                  id: placeId,
                  geometry: { coordinates: [87.01, 25.25] },
                  properties: {
                    name: "Station",
                    category: "station",
                    display_address: "Station Road, Pilot City",
                    marker_icon_url: markerIconUrl,
                  },
                },
                {
                  id: "1797000000004",
                  geometry: { coordinates: [87.12, 25.26] },
                  properties: { name: "Pilot Clinic", category: "hospital" },
                },
              ]
            : [],
        attributions: [],
      });
    if (
      path.endsWith("/geocode/search") &&
      url.searchParams.get("q") === "22M 5788 7MM"
    )
      return reply([
        {
          lat: "25.245012283325195",
          lon: "86.9840145111084",
          display_name: "22M57887MM",
          digipin: "22M57887MM",
          address_level: "digipin",
        },
      ]);
    if (path.endsWith("/geocode/search"))
      return reply([
        {
          lat: "25.25",
          lon: "87.01",
          display_name: "Station, Pilot City",
          name: "Station",
          category: "station",
          address: "Station Road, Pilot City",
          catalogue_place_id: placeId,
          marker_icon_url: markerIconUrl,
        },
        {
          lat: "25.28",
          lon: "87.03",
          display_name: "Station Road, Pilot City",
        },
        {
          lat: "25.26",
          lon: "87.12",
          display_name: "Pilot Clinic, Pilot City",
          catalogue_place_id: "1797000000004",
          category: "hospital",
        },
      ]);
    if (path === `/api/v2/city-catalogue/places/${placeId}`)
      return reply({
        id: placeId,
        name: "Station",
        category: "station",
        latitude: 25.25,
        longitude: 87.01,
        display_address: "Station Road, Pilot City",
        marker_icon_url: markerIconUrl,
        meeting_points: [
          {
            id: "east",
            name: "East entrance",
            note: "Passenger bay",
            use: "PICKUP",
          },
        ],
      });
    const base = "/api/v2/admin/city-catalogue/cities";
    const imports = `${base}/${cityId}/imports`;
    if (path === imports && request.method() === "POST") {
      const { rows } = request.postDataJSON();
      expect(rows).toHaveLength(12);
      expect(rows[0]).toMatchObject({
        name: "Example Market",
        line: 2,
        address: "12 Market Road, Barari, Bhagalpur, Bihar 812003",
      });
      stagedImport = {
        id: batchId,
        summary: {
          total: 12,
          create: 11,
          update: 0,
          skipped: 1,
          duplicates: 1,
        },
        checks: rows
          .slice(0, 10)
          .map(
            (
              { line, ...row }: { line: number; name: string },
              index: number,
            ) => ({
              ...row,
              row: line,
              status: index === 2 ? "DUPLICATE" : "READY",
            }),
          ),
      };
      return reply({ ...stagedImport, applied_at: null });
    }
    if (path === imports) return reply({ rows: [], has_more: false });
    if (path === `${imports}/${batchId}/apply`) {
      appliedImport = true;
      return reply({ id: batchId, created: 11, updated: 0, skipped: 1 });
    }
    if (path === `${imports}/${batchId}`)
      return reply({
        ...stagedImport,
        applied_at: appliedImport ? "2026-12-18T08:00:00Z" : null,
      });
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
    if (path === `${base}/${cityId}`)
      return reply({ ...city, bounds: [86.95, 25.24, 87.04, 25.28] });
    if (path.endsWith("/geocode/reverse")) {
      expect(url.searchParams.get("pin")).toBe("true");
      const approximate = Number(url.searchParams.get("latitude")) > 25.255;
      return reply({
        display_name: approximate
          ? "Barari, Bhagalpur, Bihar"
          : "Address at current pin, Pilot City",
        ...(approximate
          ? { address_level: "locality", attribution: "GeoNames" }
          : {}),
        lat: url.searchParams.get("latitude"),
        lon: url.searchParams.get("longitude"),
      });
    }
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
            publication_status: published
              ? "LIVE"
              : approved
                ? "READY_TO_PUBLISH"
                : "DRAFT",
            marker_icon_pending: Boolean(placePayload) && !published,
            display_address:
              "Pilot Railway Station Station Road, Pilot City, Bihar 812003",
            data: {
              name: "Pilot Railway Station",
              address: "Station Road, Pilot City, Bihar 812003",
              locality: "City centre",
              meeting_points: [],
              marker_icon_url: placePayload ? markerIconUrl : null,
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
    .getByLabel("Custom marker icon (optional)", { exact: true })
    .setInputFiles({
      name: "station.png",
      mimeType: "image/png",
      buffer: markerImage,
    });
  await expect(
    editor.getByAltText("Custom marker icon (optional) preview"),
  ).toBeVisible();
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
  expect(searchField.width).toBeGreaterThan(250);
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
  const mapIcon = placePicker.locator(`img[src="${markerIconUrl}"]`);
  await expect(mapIcon).toBeVisible();
  await expect(
    placePicker
      .getByTitle("Pilot Clinic")
      .getByRole("img", { name: "Hospital" }),
  ).toBeVisible();
  expect(
    await mapIcon.evaluate((icon) => {
      const pin = icon.parentElement!.nextElementSibling!;
      return (
        icon.getBoundingClientRect().bottom <= pin.getBoundingClientRect().top
      );
    }),
  ).toBe(true);
  await placePicker.getByRole("button", { name: "Zoom out" }).click();
  await expect(
    placePicker.locator(`img[src="${markerIconUrl}"]`),
  ).toBeVisible();
  await placePicker
    .getByRole("button", { name: "Station", exact: true })
    .click();
  const mappedDetails = placePicker.getByRole("region", {
    name: "Place details",
  });
  await expect(
    mappedDetails.getByText("Station Road, Pilot City"),
  ).toBeVisible();
  await expect(mappedDetails.getByText("East entrance")).toBeVisible();
  await expect(
    mappedDetails.getByRole("img", { name: "Station" }),
  ).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(placePicker).toHaveCount(0);
  await expect(editor).toBeVisible();
  await editor
    .getByRole("button", { name: "Pick from map · Place location" })
    .click();
  await placePicker.getByRole("searchbox").press("Enter");
  await expect(
    placePicker.getByRole("button", { name: "Station Road, Pilot City" }),
  ).toBeVisible();
  const catalogueResult = placePicker.getByRole("button", {
    name: "Station, Pilot City",
  });
  await expect(catalogueResult.locator("img")).toHaveAttribute(
    "src",
    markerIconUrl,
  );
  await expect(
    catalogueResult.getByRole("img", { name: "Station" }).locator("svg"),
  ).toBeVisible();
  await expect(
    placePicker
      .getByRole("button", { name: "Pilot Clinic, Pilot City" })
      .getByRole("img", { name: "Hospital" }),
  ).toBeVisible();
  await catalogueResult.click();
  await expect(
    placePicker.getByText("Station Road, Pilot City", { exact: true }),
  ).toBeVisible();
  await expect(placePicker.getByText("25.250000, 87.010000")).toBeVisible();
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
  await expect(
    gatePicker.getByText("Address at current pin", { exact: true }),
  ).toBeVisible();
  await gatePicker.getByRole("button", { name: "Confirm location" }).click();
  await editor
    .getByLabel("Source", { exact: true })
    .selectOption("1More field survey");
  await editor.getByText("Source details (optional)", { exact: true }).click();
  await expect(editor.getByLabel("License or permission")).toBeVisible();
  await expect(editor.getByLabel("License or permission")).toHaveValue("");
  await footer.click();
  await expect(editor).toHaveCount(0);
  expect(placePayload).toMatchObject({
    latitude: 25.25,
    longitude: 87.01,
    marker_icon_upload: {
      file_name: "station.png",
      data_url: `data:image/png;base64,${markerImage.toString("base64")}`,
    },
    source: {
      name: "1More field survey",
      reference: "",
      license: "",
      attribution: "",
      reuse_approved: false,
    },
  });
  expect(placePayload?.meeting_points[0]?.longitude).toBeGreaterThan(87.0107);
  await page.setViewportSize({ width: 1120, height: 760 });
  const placeRow = page.getByRole("listitem").filter({
    hasText: "Pilot Railway Station Station Road, Pilot City, Bihar 812003",
  });
  await expect(placeRow).toBeVisible();
  await expect(placeRow.locator("img")).toHaveClass(/rounded-full/);
  await expect(placeRow.locator("img")).toHaveCSS("border-top-width", "2px");
  await expect(placeRow.locator("img")).toHaveCSS(
    "border-top-color",
    "rgb(255, 255, 255)",
  );
  const mapButton = page.getByRole("button", { name: "Map", exact: true });
  const addPlaceButton = page.getByRole("button", { name: "Add place" });
  await expect(mapButton.locator("..")).toContainText("Add place");
  const mapBox = await mapButton.boundingBox();
  const addPlaceBox = await addPlaceButton.boundingBox();
  expect(addPlaceBox!.x - mapBox!.x - mapBox!.width).toBe(8);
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
  await expect(
    page.getByText("Ready to publish", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Logo change waiting for publication"),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Actions for Pilot Railway Station" })
    .click();
  await page.getByText("Publish approved places", { exact: true }).click();
  await page
    .getByRole("dialog")
    .getByLabel("Reason")
    .fill("Publish surveyed places");
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Confirm" })
    .click();
  await expect(page.getByText("Live", { exact: true })).toBeVisible();
  await expect(
    page.getByText("Logo change waiting for publication"),
  ).toHaveCount(0);
  await page.getByRole("button", { name: "Map", exact: true }).click();
  const explorer = page.getByRole("dialog", { name: "Pilot City map" });
  await expect(explorer.getByRole("searchbox")).toBeVisible();
  await expect(
    explorer.getByText("Approximate area · Bhagalpur, Bihar · GeoNames"),
  ).toBeVisible();
  await explorer.getByRole("button", { name: "Station", exact: true }).click();
  const explorerDetails = explorer.getByRole("region", {
    name: "Place details",
  });
  await expect(explorerDetails.getByText("East entrance")).toBeVisible();
  await expect(explorerDetails.getByText("25.250000, 87.010000")).toBeVisible();
  await explorer.getByRole("searchbox").fill("22M 5788 7MM");
  const codeReverse = page.waitForRequest((request) => {
    const url = new URL(request.url());
    return (
      url.pathname.endsWith("/geocode/reverse") &&
      url.searchParams.get("latitude") === "25.245012283325195" &&
      url.searchParams.get("longitude") === "86.9840145111084"
    );
  });
  await explorer.getByRole("button", { name: "22M57887MM" }).click();
  await codeReverse;
  await expect(explorer.getByText("25.245012, 86.984015")).toBeVisible();
  await expect(
    explorer.getByRole("button", { name: "Copy DIGIPIN" }),
  ).toBeVisible();
  await expect(
    explorer.getByRole("button", { name: "Confirm location" }),
  ).toHaveCount(0);
  await explorer
    .getByRole("button", { name: "Close", exact: true })
    .last()
    .click();
  await page.getByRole("link", { name: "Releases", exact: true }).click();
  await expect(page.getByText("Live", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Imports", exact: true }).click();
  await page.getByRole("button", { name: "Stage CSV" }).click();
  const importer = page.getByRole("dialog", { name: "Stage place import" });
  await expect(
    importer.getByRole("button", { name: "Choose places csv" }),
  ).toBeVisible();
  await importer
    .getByLabel("Source", { exact: true })
    .selectOption("1More field survey");
  const downloadEvent = page.waitForEvent("download");
  await importer.getByRole("link", { name: "Export sample CSV" }).click();
  const download = await downloadEvent;
  expect(download.suggestedFilename()).toBe("places-sample.csv");
  const csv = await readFile((await download.path())!, "utf8");
  expect(csv).toContain("Example Clinic");
  const csvInput = importer.locator('input[type="file"]');
  await csvInput.setInputFiles({
    name: "broken.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("name,category\nBad,food"),
  });
  await importer.getByRole("button", { name: "Preview import" }).click();
  await expect(
    importer.getByText("Use unique headers", { exact: false }),
  ).toBeVisible();
  await csvInput.setInputFiles({
    name: "places.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      csv +
        Array.from({ length: 10 }, () => csv.trim().split(/\r?\n/)[1]).join(
          "\r\n",
        ),
    ),
  });
  await importer.getByRole("button", { name: "Preview import" }).click();
  await expect(
    page.getByRole("heading", { name: "Import preview" }),
  ).toBeVisible();
  const rows = page
    .getByRole("list", { name: "CSV row preview" })
    .getByRole("listitem");
  await expect(rows).toHaveCount(10);
  await expect(page.getByText("Showing first 10 rows · 2 more")).toBeVisible();
  await expect(
    page.getByText("Duplicate · skipped", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(rows).toHaveCount(10);
  await page.getByRole("button", { name: "Apply import" }).click();
  await expect(
    page.getByText("Import applied. Changes are ready for review."),
  ).toBeVisible();
});
