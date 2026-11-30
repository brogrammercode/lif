import { entityAction, expect, test } from "./fixtures";

const user = {
  id: "support-admin",
  role: "ADMIN",
  first_name: "Test",
  last_name: "Admin",
  email: "admin@example.test",
  avatar_url: null,
};
const expires = Math.floor(Date.now() / 1000) + 3600;
const token = `e30.${Buffer.from(JSON.stringify({ exp: expires })).toString("base64url")}.fixture`;

test("reviews and publishes an FAQ drafted from an assistant reply", async ({
  page,
}) => {
  const answer = "Open Profile and select Edit Profile to update your name.";
  const ticket = {
    id: "support-case",
    subject: "Profile help",
    category: "INFORMATION",
    status: "OPEN",
    priority: "NORMAL",
    routing: "ASSISTANT",
    assigned_agent_id: null,
    version: 1,
    messages: [
      {
        id: "ai-reply",
        sender_kind: "ASSISTANT",
        visibility: "PUBLIC",
        body: answer,
      },
    ],
  };
  let articles: Record<string, unknown>[] = [];
  await page.route("**/api/v2/**", (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const respond = (data: unknown) =>
      route.fulfill({ json: { status: "success", data, message: "Ready" } });
    if (path.endsWith("/auth/refresh"))
      return respond({ user, access_token: token });
    if (path.endsWith("/auth/me")) return respond(user);
    if (path.endsWith("/support/tickets")) return respond([ticket]);
    if (path.endsWith("/support/tickets/support-case")) return respond(ticket);
    if (path.endsWith("/configuration/contact"))
      return respond({
        version: 1,
        updated_at: null,
        updated_by: null,
        support_phone: null,
        emergency_phone: null,
        whatsapp_phone: null,
        support_email: "support@example.test",
        support_hours: null,
        instructions: null,
      });
    if (path.endsWith("/support/faqs")) {
      if (request.method() === "GET") return respond(articles);
      const draft = request.postDataJSON();
      expect(draft.source_message_id).toBe("ai-reply");
      articles = [{ ...draft, id: "profile-faq", state: "DRAFT", revision: 1 }];
      return respond(articles[0]);
    }
    if (path.endsWith("/support/faqs/profile-faq")) {
      expect(request.postDataJSON()).toMatchObject({
        action: "PUBLISH",
        revision: 1,
      });
      articles = [{ ...articles[0], state: "PUBLISHED", revision: 2 }];
      return respond(articles[0]);
    }
    return respond({});
  });

  await page.goto("/support/inbox");
  await expect(page).toHaveURL(new RegExp("/support/help-desk/inbox$"));
  const rail = page.getByRole("navigation", { name: "Support navigation" });
  const breadcrumb = page.getByRole("navigation", { name: "Breadcrumb" });
  const tabs = page.getByRole("navigation", { name: "Help desk tabs" });
  await expect(rail.getByRole("link", { name: "Help Desk" })).toHaveClass(
    /active/,
  );
  await expect(breadcrumb).toHaveText(/Support.*Help Desk/);
  await expect(tabs.getByRole("link", { name: "Inbox" })).toHaveAttribute(
    "aria-current",
    "page",
  );
  await expect(tabs.getByRole("link", { name: "Contact" })).toHaveCount(0);
  await (await entityAction(page, "Open conversation")).click();
  await expect(
    page.getByRole("dialog", { name: "Profile help" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Save as FAQ draft" }).click();
  await expect(tabs.getByRole("link", { name: "FAQs" })).toHaveAttribute(
    "aria-current",
    "page",
  );
  await expect(page.getByLabel("Answer")).toHaveValue(answer);
  await page.getByLabel("Category", { exact: true }).fill("Profile");
  await page
    .getByLabel("Question", { exact: true })
    .fill("How do I update my display name?");
  await page.getByRole("button", { name: "Save draft" }).click();
  const faqRow = page.getByRole("row", {
    name: /How do I update my display name/,
  });
  await expect(faqRow.getByText("Draft", { exact: true })).toBeVisible();
  await (await entityAction(faqRow, "Review FAQ")).click();
  await page.getByRole("button", { name: "Publish", exact: true }).click();
  await expect(faqRow.getByText("Published", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  const supportLink = page
    .getByRole("navigation", { name: "Primary navigation" })
    .getByRole("link", { name: "Support" });
  await expect
    .poll(() =>
      supportLink.evaluate((link) => {
        const edge = link.parentElement!.getBoundingClientRect().right;
        return link.getBoundingClientRect().right <= edge + 1;
      }),
    )
    .toBe(true);
  await rail.getByRole("link", { name: "Configure" }).click();
  await expect(page).toHaveURL(new RegExp("/support/configure/contact$"));
  await expect(breadcrumb).toHaveText(/Support.*Configure/);
  const configure = page.getByRole("navigation", {
    name: "Support configuration",
  });
  await expect(
    configure.getByRole("link", { name: "Contact" }),
  ).toHaveAttribute("aria-current", "page");
  await expect(configure.getByRole("link", { name: "AI" })).toBeVisible();
  await expect(configure.getByRole("link", { name: "FAQs" })).toHaveCount(0);
  await expect(page.getByLabel("Support email")).toHaveValue(
    "support@example.test",
  );
});

test("joins an assistant case and receives new customer messages without clearing the draft", async ({
  page,
}) => {
  const ticket = {
    id: "ongoing-case",
    subject: "Trip help",
    category: "GENERAL",
    priority: "NORMAL",
    status: "OPEN",
    routing: "ASSISTANT",
    version: 2,
    assigned_agent_id: null as string | null,
    customer_name: "Riya Kumar",
    messages: [
      {
        id: "first",
        author_id: "customer",
        sender_kind: "USER",
        visibility: "PUBLIC",
        body: "I need help with my ride.",
      },
    ],
  };
  await page.route("**/api/v2/**", (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const respond = (data: unknown) =>
      route.fulfill({ json: { status: "success", data } });
    if (path.endsWith("/auth/refresh"))
      return respond({ user, access_token: token });
    if (path.endsWith("/auth/me")) return respond(user);
    if (path.endsWith("/support/tickets")) return respond([ticket]);
    if (path.endsWith("/support/tickets/ongoing-case")) {
      if (request.method() === "PATCH") {
        const input = request.postDataJSON();
        expect(input).toMatchObject({
          action: "JOIN_REPLY",
          body: "I can take over here.",
          client_message_key: expect.any(String),
        });
        ticket.assigned_agent_id = user.id;
        ticket.routing = "AGENT_ASSIGNED";
        ticket.version++;
        ticket.messages.push({
          id: "joined",
          author_id: user.id,
          sender_kind: "AGENT",
          visibility: "PUBLIC",
          body: input.body,
        });
      }
      return respond(ticket);
    }
    return respond({});
  });
  await page.goto("/support/help-desk/inbox");
  await (await entityAction(page, "Open conversation")).click();
  const log = page.getByRole("log", { name: "Conversation messages" });
  await expect(log.getByText("I need help with my ride.")).toBeVisible();
  const input = page.getByRole("textbox", { name: "Message" });
  await input.fill("I can take over here.");
  await input.press("Enter");
  await expect(log.getByText("I can take over here.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Send reply" })).toBeVisible();
  await input.fill("My next reply");
  ticket.version++;
  ticket.messages.push({
    id: "next",
    author_id: "customer",
    sender_kind: "USER",
    visibility: "PUBLIC",
    body: "Here is another detail.",
  });
  await expect(log.getByText("Here is another detail.")).toBeVisible({
    timeout: 10_000,
  });
  await expect(input).toHaveValue("My next reply");
});

test("shows both sides of a support conversation and sends a final closure message", async ({
  page,
}) => {
  const ticket = {
    id: "close-case",
    subject: "Ride issue",
    customer_name: "Riya",
    category: "GENERAL",
    priority: "NORMAL",
    status: "IN_PROGRESS",
    routing: "AGENT_ASSIGNED",
    assigned_agent_id: user.id,
    version: 1,
    unread_count: 0,
    close_requested_by: null as string | null,
    customer_read_at: "2026-11-30T10:00:00Z",
    agent_read_at: "2026-11-30T10:00:00Z",
    messages: [
      {
        id: "incoming",
        sender_kind: "USER",
        visibility: "PUBLIC",
        body: "My ride is sorted.",
        created_at: "2026-11-30T09:59:00Z",
      },
      {
        id: "outgoing",
        sender_kind: "AGENT",
        visibility: "PUBLIC",
        body: "I can close it for you.",
        created_at: "2026-11-30T10:00:00Z",
      },
    ],
  };
  await page.route("**/api/v2/**", (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    const respond = (data: unknown) =>
      route.fulfill({ json: { status: "success", data } });
    if (path.endsWith("/auth/refresh"))
      return respond({ user, access_token: token });
    if (path.endsWith("/auth/me")) return respond(user);
    if (path.endsWith("/support/tickets")) return respond([ticket]);
    if (path.endsWith("/support/tickets/close-case")) {
      if (req.method() === "PATCH") {
        expect(req.postDataJSON()).toEqual({
          action: "REQUEST_CLOSE",
          body: "Glad we could fix it.",
        });
        ticket.version++;
        ticket.close_requested_by = "AGENT";
        ticket.messages.push({
          id: "final",
          sender_kind: "AGENT",
          visibility: "PUBLIC",
          body: "Glad we could fix it.",
          created_at: "2026-11-30T10:01:00Z",
        });
      }
      return respond(ticket);
    }
    return respond({});
  });
  await page.goto("/support/help-desk/inbox");
  await (await entityAction(page, "Open conversation")).click();
  const log = page.getByRole("log", { name: "Conversation messages" });
  const left = await log.getByText("My ride is sorted.").boundingBox();
  const right = await log.getByText("I can close it for you.").boundingBox();
  expect(right!.x).toBeGreaterThan(left!.x);
  await expect(log.getByText("Read", { exact: true })).toHaveCount(2);
  await page
    .getByLabel("Message", { exact: true })
    .fill("Glad we could fix it.");
  await page
    .getByRole("button", { name: "Request closure", exact: true })
    .click();
  await page.getByRole("button", { name: "Send closure request" }).click();
  await expect(log.getByText("Glad we could fix it.")).toBeVisible();
  await expect(
    page.getByRole("dialog").getByText("Closure requested", { exact: true }),
  ).toBeVisible();
  await expect(page.getByLabel("Message", { exact: true })).toHaveCount(0);
});

test("configures the support model and shows persisted provider measurements", async ({
  page,
}) => {
  const gemma = "@cf/google/gemma-4-26b-a4b-it";
  const gpt = "@cf/openai/gpt-oss-20b";
  let settings = {
    enabled: true,
    account_context_enabled: true,
    model_id: gemma,
    daily_limit: 20,
    minute_limit: 5,
    version: 1,
  };
  const usage = {
    day: "2026-11-30",
    requests: 4,
    faq_replies: 1,
    model_replies: 2,
    account_replies: 3,
    handoffs: 1,
    provider_calls: 2,
    last_minute_calls: 1,
    estimated_neurons: 7.5,
    models: [
      {
        model_id: gemma,
        calls: 2,
        answers: 2,
        no_answer: 0,
        errors: 0,
        in_flight: 0,
        incomplete: 0,
        metered: 2,
        input_tokens: 500,
        output_tokens: 110,
        estimated_neurons: 7.5,
        average_ms: 1200,
      },
    ],
  };
  await page.route("**/api/v2/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const respond = (data: unknown) =>
      route.fulfill({ json: { status: "success", data } });
    if (path.endsWith("/auth/refresh"))
      return respond({ user, access_token: token });
    if (path.endsWith("/auth/me")) return respond(user);
    if (path.endsWith("/configuration/ai")) {
      if (request.method() === "PATCH") {
        const data = request.postDataJSON();
        expect(data).toEqual({
          enabled: false,
          account_context_enabled: false,
          model_id: gpt,
          daily_limit: 250,
          minute_limit: 2,
          version: 1,
        });
        settings = { ...data, version: 2 };
      }
      return respond({
        settings,
        usage,
        provider_configured: true,
        models: [
          {
            id: gemma,
            name: "Google Gemma 4 26B A4B",
            input_neurons_per_million: 9091,
            output_neurons_per_million: 27273,
          },
          {
            id: gpt,
            name: "OpenAI gpt-oss-20b",
            input_neurons_per_million: 18182,
            output_neurons_per_million: 27273,
          },
        ],
      });
    }
    return respond({});
  });
  await page.goto("/support/configure/ai");
  await expect(page.getByRole("navigation", { name: "Breadcrumb" })).toHaveText(
    /Support.*Configure/,
  );
  await expect(
    page.getByRole("link", { name: "Contact", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "AI", exact: true }),
  ).toHaveAttribute("aria-current", "page");
  await expect(page.getByText("500 / 110")).toBeVisible();
  await page.getByLabel("Model", { exact: true }).selectOption(gpt);
  await page.getByLabel("Calls per minute").fill("2");
  await page.getByLabel("Calls per day").fill("250");
  await page.getByRole("switch", { name: "Enable AI replies" }).click();
  await page.getByRole("switch", { name: "Account lookups" }).click();
  await page.getByRole("button", { name: "Save settings" }).click();
  await expect(page.getByRole("status")).toHaveText("Settings saved");
  await page.reload();
  await expect(page.getByLabel("Model", { exact: true })).toHaveValue(gpt, {
    timeout: 15_000,
  });
  await expect(
    page.getByRole("switch", { name: "Enable AI replies" }),
  ).toHaveAttribute("aria-checked", "false");
  await expect(page.getByText("2 / 250")).toBeVisible();
  await expect(
    page.getByRole("switch", { name: "Account lookups" }),
  ).toHaveAttribute("aria-checked", "false");
});
