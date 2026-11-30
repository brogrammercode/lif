# 1More Help & Support ka Architecture

## 2-minute overview — rider se agent tak

**Ek example.** Rider My Rides mein ek trip kholta hai aur **Help** dabata hai. Woh likhta hai, “Mera bag gaadi mein reh gaya.” App us ride ko request ke saath jod deti hai aur chat khul jaati hai. Assistant pehle guidance dega. **Help Me → Ask a question** mein bhi wahi conversation flow hai. **Not useful** dabane par **Talk to an agent** chip aayega. Chip dabane par wahi chat staff ke inbox mein jaayegi. Rider ko complaint dobara likhne ki zarurat nahi padegi.

| Aap kya dekhna chahte ho                | Simple flow                                                                                                                                                                                                                                                                                                                                                   |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Mobile app mein kya dikhega**         | Rider aur driver ko **Help Me** mein FAQ, direct contact options aur apni open/past chats dikhenge. **Report a Complaint** se naya case banega. Ride, vehicle ya wallet se Help kholne par relevant record saath aayega. Chat mein assistant aur agent replies alag label ke saath dikhenge. Agent reply ka notification seedha usi chat ko kholega.          |
| **Admin web app mein staff kya karega** | **Support → Inbox** mein unassigned, assigned, user ke reply ka wait kar rahe aur resolved cases dikhenge. Agent case claim karke chat aur linked record dekhega, user ko reply dega, private note likhega ya issue resolve karega. Supervisor case assign/reassign karega aur FAQ publish karega.                                                            |
| **Humein kya configure karna hai**      | Support team aur agent access, office hours, priority-wise reply targets, contact aur emergency options, approved FAQs aur chat history kitne time rakhni hai. Free AI enable karne ke liye Vercel API mein Cloudflare Account ID aur token set karna hai. Supervisor AI off kar sakta hai.                                                                   |
| **Backend parde ke peeche kya karega**  | API check karegi ki linked ride ya record user ka hai, phir case aur message save karegi. Pehle approved FAQ check hoga. Routine question mein zarurat par free AI reply banayega. AI pehle guidance deta hai. Handoff sirf user ke request ya AI usage limit reach hone par hota hai.            |
| **Schema mein kya save hoga**           | **Ticket** mein issue, status, priority aur assigned agent. **Messages** mein conversation, aur **attachments** mein private files ke references. **Events** mein kisne kya change kiya, **staff** mein access aur team, **articles** mein approved FAQ, **AI jobs** mein pending reply aur retry status, aur **read state** mein kisne kahan tak chat padhi. |

**Pehle kya launch hoga?** Pehle saved chats aur human inbox, taaki support ka poora flow kaam kare. Uske baad approved FAQs aur notifications. Free AI ko tab on karenge jab woh test cases mein sahi guidance de aur zarurat par case agent ko handoff kare.

## System kya karega

Rider ya driver ek support case open karega. Pehle message se resolution tak poori baat usi conversation mein rahegi. 1More Assistant approved help articles ke basis par routine sawaalon ka jawab dega. User agent maange, issue mein human decision chahiye, ya assistant help na kar paaye, toh agent wahi conversation sambhalega. User Help Me ya notification se apna case dobara khol sakega.

Repository mein ticket storage, authenticated ticket create/read APIs aur message submission pehle se hain. Help Me, Report a Complaint, FAQ aur direct support contacts ki mobile screens bhi hain. Purana phone-side keyword bot server-side conversation se replace kiya gaya hai. Neeche phase checklist mein ready aur pending work ka status hai.

## Support kahan dikhega

| Entry point                            | Kaise kaam karega                                                                                                                                                                             |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Rider aur driver Profile → Help Me     | Open aur past conversations, naya request button, FAQ aur configured call, WhatsApp aur email links dikhenge.                                                                                 |
| Profile → Report a Complaint           | Existing request sheet khulegi. User subject, category, description aur zarurat ho toh ride select karega. Submit karte hi saved conversation khulegi. **Talk to an agent** ka option milega. |
| Active ride aur ride details           | Wahi support flow ride reference ke saath khulega. API verify karegi ki ride user ki hai. Context ke hisaab se pickup, trip issue, fare, payment ya lost item ke options dikhenge.            |
| Driver onboarding, vehicles aur wallet | Wahi support flow relevant record ke saath khulega. Driver verification, account access ya balance ke baare mein help le sakega.                                                              |
| Trip safety aur emergency contacts     | Configured emergency options turant dikhaye jaayenge. Urgent reports safety queue mein jaayengi.                                                                                              |
| Notifications                          | Agent ke reply ya resolution par notification se wahi case khulega.                                                                                                                           |
| Admin web app → Support                | Staff ko ticket queue, conversation view, assignment tools, internal notes aur help articles publish karne ka section milega.                                                                 |

## Case aur agent ka workflow

1. **Case open karna.** API account aur linked ride ya record ka access verify karegi. Ticket aur pehla message ek hi transaction mein save honge. Save hote hi user ko conversation dikhegi. Server user input, context aur routing rules ke basis par category aur priority set karega.
2. **AI se help.** Routine issues mein assistant usi thread mein jawab dega aur zarurat par approved articles link karega. Har reply par **Useful** aur **Not useful** dikhte hain. **Not useful** ke baad usi reply ke neeche **Talk to an agent** chip dikhti hai. Sensitive issues par assistant safe guidance deta hai aur account-level action ka promise nahi karta.
3. **Agent ko handoff.** Wahi ticket transcript, linked record aur handoff reason ke saath unassigned queue mein jaayega. Agent ko priority, last activity aur waiting time dikhega. Authorized agent case claim karega ya supervisor assign karega. Agent private note add kar sakega, user ko reply bhej sakega aur jawab chahiye toh case ko **Waiting for you** par rakh sakega. Handoff par assistant pause hoga. Supervisor case reassign ya escalate kar sakega.
4. **Resolve karna.** **Useful** sirf reply ki feedback save karta hai. Chat open rehti hai. Agent case close karne se pehle user ke liye resolution summary aur outcome save karega. Problem baaki ho toh user resolved case reopen kar sakega. Closed case ki history rahegi aur follow-up ke liye naya case link hoga.
5. **Follow-up.** Agent ke public reply aur resolution par in-app notification jaayegi. Email configured ho toh existing delivery system use hoga. Staff overdue cases inbox mein dekhega. Reply time tab dikhao jab support hours aur response targets configure ho jaayen.

Ticket status aur routing separate fields rahenge. Existing statuses `OPEN`, `IN_PROGRESS`, `WAITING_FOR_USER`, `RESOLVED` aur `CLOSED` use honge. Routing `ASSISTANT`, `AGENT_QUEUE` ya `AGENT_ASSIGNED` hogi. Waiting case mein user reply kare toh status `IN_PROGRESS` hoga aur wahi agent assigned rahega. Claims, messages aur status changes atomic transactions mein save honge. Staff edits par version check lagega.

## Backend aur database

API v2 ka existing NestJS Support module extend hoga. Controllers authentication, scoped permissions aur Zod validation sambhalenge. Services case rules, handoff aur transactions sambhalengi. Repositories parameterized PostgreSQL SQL use karengi. AI provider server-side adapter ke through call hoga.

| PostgreSQL table      | Kya save hoga aur kaise use hoga                                                                                                                                                                                                                                                                                                                  |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `support_tickets`     | Existing ID, owner, ride, subject, priority, status aur timestamps ke saath category, entry point, routing, team, assigned agent, handoff reason, version, last activity, first agent reply aur resolution code. `ride_id` foreign key rahegi. Doosre linked records ke liye allowed record type aur ID save karo aur API par access verify karo. |
| `support_messages`    | Existing ticket, author, body aur timestamps ke saath sender type `USER / ASSISTANT / AGENT / SYSTEM`, visibility `PUBLIC / INTERNAL`, client message key aur optional referenced message. Ticket aur client key ka unique combination duplicate sends rokega. User-facing queries internal notes filter karengi.                                 |
| `support_attachments` | Ticket/message link, uploader, private asset ID, MIME type, size aur review status. Approved files sirf authorized case participants ya assigned staff dekh sakenge. Existing upload controls aur short-lived private download links use karo.                                                                                                    |
| `support_events`      | Assignment, priority, handoff, resolution aur reopen ke liye actor, action, timestamp aur change details. Operational logs mein message bodies ya secrets save mat karo.                                                                                                                                                                          |
| `support_staff`       | User ID, support team, role `AGENT / SUPERVISOR` aur active status. Existing auth/session infrastructure se scoped staff access do aur har support endpoint par verify karo. Supervisors assignments, queue policies aur access manage karenge.                                                                                                   |
| `support_articles`    | Category, locale, title, content, publish status, version aur editor. FAQ aur AI published versions use karenge. Staff publish karne se pehle draft edit aur preview kar sakega.                                                                                                                                                                  |
| `support_ai_jobs`     | Ticket, triggering message, status, attempt count, next run, worker lease token aur deadline, model, prompt version, article versions, outcome, latency aur token counts. Har triggering message ka ek job hoga aur job se maximum ek AI reply publish hoga.                                                                                      |
| `support_read_state`  | Ticket aur reader IDs, last seen message/order aur timestamp. Isse devices ke beech unread count aur read status sync honge.                                                                                                                                                                                                                      |

Ticket owner aur agent queues par last activity aur ID ke indexes lagao. Inbox views ke liye status aur priority ka dhyan rakho. Messages ko ticket aur cursor order se index karo, aur claimable AI jobs ko due time se. Existing tickets aur messages ko in place migrate karo. Purane messages ka sender available author data se identify karo aur visibility default public rakho. Schema migrations existing direct database connection se separately apply karo. Mobile cursor-based summaries aur history adopt kare tab tak existing routes usable rakho.

**API routes.** `/api/v2/support/tickets` mein paginated ticket list aur message feed, handoff, read state aur reopen add karo. Published FAQ ke read endpoints aur `/api/v2/admin/support` mein inbox, assignment, messages, notes, resolution aur article publishing ke scoped endpoints add karo. Rider aur driver ke ownership checks test karo, including ek hi trip ke dono participants. Payment aur account ke sensitive actions existing permissioned flows mein rahenge.

## Vercel par AI kaise chalega

**Free provider.** Cloudflare Workers AI ka **Workers Free** plan use karenge. Default model **Gemma 4** (`@cf/google/gemma-4-26b-a4b-it`) hai. Admin isi provider par **OpenAI gpt-oss-20b** bhi select kar sakta hai. Rollout se pehle English aur Hinglish support questions par uske answers check karenge. NestJS API Vercel se Cloudflare REST API call karegi. AI inference Cloudflare par hoga. Support API, background worker aur admin web Vercel par chalenge. [Cloudflare Free plan aur limits](https://developers.cloudflare.com/workers-ai/platform/pricing/) · [Gemma 4 model](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/) · [REST setup](https://developers.cloudflare.com/workers-ai/get-started/rest-api/)

**Free quota kaise manage hoga.** Workers Free mein **10,000 neurons per day** milte hain. Neurons provider ke compute units hain aur har request ka usage model aur tokens par depend karta hai. Quota 00:00 UTC par reset hota hai. Account Workers Free par rakho. Exact FAQ provider call bachata hai. App ki minute/day limit ya Cloudflare free allocation reach hone par unmatched turn agent queue mein jaata hai. Timeout ya temporary provider error mein chat assistant ke paas rehti hai. Paid plan, paid model ya paid API par automatic switch nahi hoga. [Cloudflare usage limits](https://developers.cloudflare.com/workers-ai/platform/pricing/)

**AI kab use hoga.** Exact published FAQ turant dikh sakta hai. Baaki sawaalon par model call hogi, including jab FAQ match na mile. Kuch recent public turns, redacted question aur optional published article snippets provider ko bheje jaate hain.

**Har message ka flow.** User message aur AI job ek transaction mein save hote hain. Same conversation ke queued questions order mein process hote hain. Worker valid lease aur current routing verify karke answer save karta hai. Feedback role aur ownership server par validate hone ke baad usi reply par save hoti hai.

**Worker, retry aur recovery.** Message save hone ke baad Vercel `waitUntil` short worker invocation start karega. Job PostgreSQL mein save rahega. Worker `FOR UPDATE SKIP LOCKED` se job claim karke short lease lega, phir Cloudflare call se pehle transaction release karega. Short provider timeout, limited retries aur unique reply key use honge. Open chat latest messages poll karti hai. Apne ticket ko reopen karne par API purane pending ya expired-lease AI job ko recover kar sakti hai. Agent handoff ke baad pending AI jobs cancel hoti hain. App band ho jaaye toh pending job database mein recoverable rehti hai. Existing single daily cron abandoned jobs ka bounded sweep karega. Normal AI replies message submit hote hi process honge. [Vercel Functions API](https://vercel.com/docs/functions/functions-api-reference/vercel-functions-package)

**Privacy aur controls.** Full transcript approved retention policy ke hisaab se PostgreSQL mein rahega. Model requests se OTPs, payment credentials, bank details, exact GPS, private attachments aur unrelated account data hatao. Gemma ke documented data controls aur model terms verify karo. Model requests mein full transcript ki jagah zaroori, redacted text aur approved article snippets bhejo. Prompt, article versions aur rollout settings ke changes ka audit record rakho. Supervisors user-facing AI turant off kar sakenge aur agent queue chalti rahegi. Per-user rate limits aur short input/output limits rakho. Vercel instances ke liye shared daily call budget PostgreSQL mein reserve karo, taaki parallel requests budget cross na karein. Provider ka quota final limit rahega. [Cloudflare data policy](https://developers.cloudflare.com/workers-ai/platform/data-usage/)

## Deployment aur daily operations

```mermaid
flowchart LR
    U["Flutter rider / driver"] --> API["Vercel par NestJS API v2"]
    A["Vercel par admin support inbox"] --> API
    API <--> DB["PostgreSQL · cases, messages, articles, jobs"]
    API --> W["Vercel AI worker"]
    W <--> DB
    W --> O["Cloudflare Workers AI Free / Gemma 4"]
    W --> F["Limit → agent, temporary error → retry"]
    C["Existing daily cron"] --> W
    API --> N["Existing notifications"]
```

| Environment       | Setup                                                                                                                                                                                                                                                                                                                                                                                                               |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Local aur CI      | Separate PostgreSQL fixtures, fake AI replies aur test accounts use karo. Timeout, retry, duplicate delivery aur escalation check karo.                                                                                                                                                                                                                                                                             |
| Vercel Preview    | Isolated database aur synthetic cases use karo. Mock AI default rahega. Real smoke test ke liye sirf synthetic data aur approved Free account use karo. Customer notifications disable rakho ya sirf test accounts tak limit karo.                                                                                                                                                                                  |
| Vercel Production | Existing API aur admin projects, production PostgreSQL, server-only Cloudflare credentials, staffed queues, published help articles aur AI rollout switch use karo. Function ka time budget provider timeout se zyada rakho. Chat payload mein attachments ka actual data mat bhejo aur file sizes upload path ki capacity ke andar rakho. [Vercel Functions limits](https://vercel.com/docs/functions/limitations) |

**Aapko kya provide karna hai.** Help articles, support hours, priority-wise response targets, emergency contacts aur transcript retention policy approve karo. Free Cloudflare account aur Workers AI API token arrange karo. Vercel API project mein `CLOUDFLARE_ACCOUNT_ID` aur `CLOUDFLARE_API_TOKEN` server-side set karo. Model aur call limits **Admin → Support → Configure → AI** se set honge. Token chat ya Git mein share mat karo.

**Implementation ka order.** Pehle persistent messaging aur human agent inbox ship karo. Phir published FAQ, notifications aur escalation rules add karo. Customer-facing AI enable karne se pehle fixture conversations se test karo. Case isolation, attachment access, handoff, duplicate sends, concurrent claims, free quota exhaustion, provider downtime aur agent takeover ke baad late AI reply verify karo. Production mein pehle agent reply ka time, overdue cases, reopen rate, AI handoff rate, failed jobs aur free quota usage track karo. Staging checks pass hon aur staff queues handle kar paaye, tab rollout expand karo.

## AI answer ko reusable FAQ banana

- **Capture.** Agent inbox mein routine informational conversation ke AI reply par **Save as FAQ draft** action hoga. Source reply selected rahega. Reviewer generic question, clean answer, category aur language edit karega. Ride references, names, phone numbers, private attachments, case outcomes aur customer-specific promises public answer mein nahi jaayenge.
- **Review.** Server source ko same conversation ka eligible AI reply verify karega. Duplicate check normalized question aur language par lagega. Draft save aur publish separate actions rahenge. Authorized reviewer answer ko policy se verify karke publish karega. Revision check stale edits rokega aur audit mein actor aur action record hoga.
- **Reuse.** Approved published FAQs mobile FAQ aur assistant dono ke liye shared source hongi. Clear match par saved answer directly serve hoga. Broader routine question mein model published content se grounded reply bana sakta hai. Draft aur archived items retrieval se excluded rahenge. Approval, edit aur archive ka effect next request par dikhega.
- **Example.** “Mera display name update kahan se hoga?” ke reply ko reviewer “Profile name kaise badlein?” ke naam se publish kar sakta hai. Agli baar exact question par approved answer seedha milega. Similar routine question par assistant usi article ko context ke liye use kar sakta hai.

## Phase-wise implementation checklist

### Phase 1 — Shared FAQ foundation

- [x] Additive PostgreSQL migration mein FAQ locale, normalized question, approved copy, revision, state, editor aur optional source reply reference add karo.
- [x] Signed-in user ke liye FAQ reads aur admin draft, publish aur archive APIs add karo. Normalized duplicates, stale edits, draft visibility aur private references check karo.
- [x] Admin editor aur mobile FAQ integrate karo. English, Hindi aur Hinglish list, pagination aur built-in FAQ fallback use karo.

### Phase 2 — Persisted support aur human agent

- [x] **Help Me → Ask a question** aur **Report a Complaint** ko existing solid sheet se persistent ticket/chat mein jodo. Author type, retry-safe sending, per-reply **Useful / Not useful** aur same-ticket handoff add karo.
- [x] Admin inbox, paginated queue, case claim, reply, private note, waiting aur resolution implement karo. User ke next message se resolved case reopen ho sakta hai.
- [x] Active-trip support se ride ID pass karo aur server par rider/driver ownership check karo. Agent public reply aur resolution pe in-app notification usi chat ko kholti hai.
- [ ] Wallet/vehicle-specific links, private attachments, chat read state aur purane messages ki pagination complete karo.
- [ ] Dedicated agent/supervisor roles, reassignment, safety queue aur SLA controls add karo. Initial inbox aur FAQ editor verified admins use karte hain.

### Phase 3 — Free AI aur reusable FAQs

- [x] Exact published FAQ ko model call ke bina reuse karo. Workers AI FAQ match ke bina bhi answer generate karta hai. Limit par automatic handoff hota hai. Provider error par chat retry ke liye assistant ke paas rehti hai.
- [x] Har incoming question ka PostgreSQL job, short lease aur unique reply key add karo. Ek chat ke pending questions send order mein process hote hain. Chat reload par recovery trigger ho sakti hai aur existing 05:00 IST cron bhi pending jobs check karta hai.
- [x] Eligible AI reply par **Save as FAQ draft** add karo. Answer editor mein prefill hoga. Admin reusable question, category aur language dekar draft review/publish karega.
- [x] **Support → Configure → AI** mein on/off, genuine Workers AI models, rolling calls per minute aur UTC daily limits add kiye. Config PostgreSQL mein save hoti hai aur audited hai. Environment mein sirf Cloudflare credentials lagte hain.
- [x] Today dashboard mein assistant requests, FAQ replies, AI replies, handoffs aur model-wise calls, outcomes, latency, reported tokens aur estimated neurons add kiye. Old aggregate calls daily quota mein count hote hain. Jahan provider usage missing hai, wahan token/compute totals partial ya unavailable hain.
- [ ] Source article citations, broader agent queue metrics aur privacy/retention controls complete karo.

### Phase 4 — Verification aur rollout

- [x] Isolated PostgreSQL par Prisma validate, migration deploy, db push aur client generate run karo.
- [x] API ke 258 unit aur 30 isolated PostgreSQL integration tests pass. FAQ capture, publish, reuse, archive, ownership, private notes aur quota fallback verify hue. Provider response test fixture tha.
- [x] Admin production build aur Playwright FAQ review/publish flow pass. Scoped Flutter analysis aur teen support widget tests pass.
- [ ] Android device par live smoke test run karo. Broader settings tests mein notification copy, emergency-contact number aur small-screen emergency form ke checks bhi pending hain.
- [ ] Vercel Preview mein synthetic cases se live Free provider verify karo. Approved FAQs se 1More-specific instructions behtar ground ho sakti hain.
- [ ] Production rollout aur live database migration deployment ke waqt complete karo.

## Consistency audit

- AI configuration mein daily app limit ab 50 se upar save ho sakti hai. Saved limit migration ke baad wahi rehti hai. Cloudflare ka account quota alag se apply hota hai.
- Local Nest API ke configured Neon `lif_test.public` database par per-reply feedback migration apply hui. Prisma schema diff empty tha aur `db push` ne schema sync confirm kiya.
- Purane FAQ-miss rule se galat queue mein gaye ek unassigned case ke teen unanswered questions recover kiye. Teeno ke model replies usi chat mein save hue aur case assistant ke paas hai.
- AI-first update ke API build, 259 unit tests, isolated PostgreSQL support flow, admin build aur chhah focused Flutter support tests pass hue. Flutter test ne Thinking bubble ke reply aate hi hatne aur feedback chips dikhne ko verify kiya. Gemma ne live synthetic question ka visible reply diya. Android device smoke test pending hai.
- Source version `0.1.23+23` hai. Shorebird Android base `0.1.22+22` par patch `1` staging mein publish hua. Updated support API ke saath device test pending hai.
- Admin web navigation mein **Support → Help Desk → Inbox / FAQs** aur **Support → Configure → Contact / AI** hain. Breadcrumb current secondary section dikhata hai. Purane Inbox aur FAQs URLs new tabs par redirect hote hain.
- Inbox aur FAQs shared catalog tables, filters, status badges, row action menus aur compact dialogs use karte hain. Contact aur AI shared configuration form layout use karte hain. AI usage bhi catalog table mein dikhti hai.
- Mobile support chat same repository scope retain karti hai, including demo. Edited request payload ko nayi retry key milti hai. Same payload retry duplicate ticket create nahi karta.
- AI chat mein send karte hi assistant avatar ke saath **Thinking** bubble aata hai. Server pending job dikhata hai toh bubble chat reopen par bhi dikhta hai. Reply, retry notice ya agent handoff aate hi bubble hat jaata hai. Reduced-motion setting mein dots static rehte hain.
- Private notes customer chat mein activity nahi dikhate. Ticket writes consistent order mein messages save karte hain. Inactive assignee ke case ko active admin claim kar sakta hai.
- FAQ archive saved copy preserve karta hai. Duplicate question edits clear conflict return karte hain. AI daily counter aur per-model attempt same UTC timestamp use karte hain.

## Cloudflare se credentials kaise nikaalein

1. [Cloudflare dashboard](https://dash.cloudflare.com/) mein sign in karo aur apna account select karo. Workers AI ke liye **Workers Free** plan rakho.
2. Dashboard mein **Workers AI → Use REST API** kholo. **Create a Workers AI API Token** select karo, permissions review karo aur token copy karo. Custom token bana rahe ho toh isi account tak scope rakho aur **Workers AI Read** aur **Workers AI Edit** permissions do.
3. Usi screen ke **Get Account ID** section se Account ID copy karo.
4. Vercel mein API project ke **Settings → Environment Variables** mein `CLOUDFLARE_ACCOUNT_ID` aur `CLOUDFLARE_API_TOKEN` save karo. Admin mein **Support → Configure → AI** kholkar model aur limits select karo. Default Google Gemma 4 26B A4B hai aur OpenAI gpt-oss-20b bhi available hai. Preview mein synthetic cases use honge. Token chat, Git, mobile build aur admin browser config mein mat daalo.
5. Jab credentials set ho jaayen, bas confirm karo ki Preview variables save ho gaye hain. Main synthetic prompt se connectivity, output aur Free plan fallback verify karunga. [Cloudflare REST API setup](https://developers.cloudflare.com/workers-ai/get-started/rest-api/) · [Workers Free limits](https://developers.cloudflare.com/workers-ai/platform/pricing/)
