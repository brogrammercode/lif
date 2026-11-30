# 1More Support Assistant V2 plan

Rider aur driver ek hi Support chat mein 1More kaise use karein aur apne account mein kya hua, dono pooch sakenge. “Meri previous ride kaunsi thi?” par actual ride card aayega. “Mere wallet mein kitna hai?” par live balance aayega. Reply ka language user ki language follow karega. Yeh implementation plan hai.

## Implementation se pehle kya verify hua

- Shorebird Android base `0.1.22+22` ke liye Patch 1 (`858953`) **staging** track par hai. Stable install ko yeh patch deliver nahi hota. Report karne wale device ka actual base, track aur running patch abhi confirm karna hai.
- Current Flutter source mein Thinking bubble aur send ke waqt ek scroll jump hai. Chat har 5 seconds mein refresh hoti hai. First load, message layout, keyboard resize aur async reply ke liye ek consistent scroll policy chahiye.
- Source abhi sabhi eligible replies par **Useful / Not useful** dikhata hai. **Talk to an agent** negative rating ke baad aata hai. Naya design sirf latest assistant answer par do direct chips dikhayega.
- Current model ko redacted question, recent chat aur FAQ snippets milte hain. Signed-in ride, wallet aur other module data lookup abhi connected nahi hai. Isliye personal queries ke factual answers ke liye main kaam backend mein hai.

## Phase 0 · Device aur rollout diagnosis

- [ ] Affected Android device ka installed version/build, Shorebird app ID, channel, downloaded patch aur currently running patch verify karo. Patched app ka full relaunch bhi check karo.
- [ ] Mobile API origin par ticket response ka `routing` aur `assistant_pending` verify karo. Same test ticket se confirm karo ki server par reply record create ho raha hai aur device wahi conversation dekh raha hai.
- [ ] Old top actions, missing indicator aur scroll issue ke liye current app ka before recording rakho. Latest base aur production install ke results independently record karo.

## Phase 1 · Chat UI aur response states

- [x] Header mein conversation title aur relevant status rakha. **This helped** aur **Talk to an agent** sirf newest eligible assistant answer ke neeche hain. Human replies, status notices aur older answers par actions hide hain.
- [x] **This helped** selected answer par feedback save karta hai. **Talk to an agent** same thread hand off karta hai. Server stale selection aur repeat handoff handle karta hai. Quota par existing automatic handoff same chat mein waiting state dikhata hai.
- [x] Agent ke public reply par server-verified support name aur avatar use hote hain. Har reply apne original sender ka snapshot rakhta hai. Photo missing ho toh name initials dikhte hain. Legacy replies current sender profile se resolve hote hain. Public reply ke liye agent ke profile mein display name zaroori hai.
- [x] Send ke waqt optimistic message aur animated **Thinking…** dikhte hain. Pending state server snapshot se reconcile hoti hai. Send failure par draft retained rehta hai. Reply, retry notice ya handoff par pending indicator settle hota hai.
- [x] First open, send aur newest reply par chat newest edge follow karti hai. Scrollback par **New reply** chip latest tak laati hai. Keyboard focus aur reduced motion handle hote hain.
- [x] Shared solid page, surface, chips aur error snackbar reuse hue. Account answers compact tappable cards use karte hain.
- [x] Admin inbox mein customer aur agent ke aligned bubbles, sender avatars, fixed composer aur polling add hui. Scrollback par **New messages** recent reply tak le jaata hai. Background refresh aur in-flight sends naye drafts ko preserve karte hain.
- [x] Authorized agent **Join and send** se open assistant conversation mein seedha reply kar sakta hai. Assignment, first public reply, pending AI job cancellation aur audit ek transaction mein hote hain. Message-key retry duplicate reply ya notification create nahi karta. Rider/driver usi thread mein follow-ups bhej sakte hain.
- [ ] Target Android device par keyboard resize, rotation aur screen-reader announcements verify karo.

## Phase 2 · 1More platform knowledge

- [x] Existing published FAQ workflow ke saath app navigation guides add kiye. FAQ model context locale, topic, publication state aur `Rider:`/`Driver:` category prefix se select hota hai.
- [x] Personal questions FAQ reuse aur provider inference se pehle account lookup par route hote hain. General replies admin review se FAQ draft ban sakte hain. Personal replies ke liye UI aur API dono mein source capture restricted hai.
- [ ] Product policy catalogue ki owner review aur 30-prompt hosted provider answer-quality score record karo.

## Phase 3 · Signed-in account lookups

- [x] NestJS support module mein allowlisted intent parser aur read-only lookups add hue. Worker ticket owner aur active role verify karta hai. PostgreSQL queries bounded aur parameterized hain. Model ko account query execute karne ka access nahi diya gaya.
- [x] Wallet ledger, earnings, payout balance aur schedule ki canonical calculation reuse hui. Server exact figures aur statuses versioned payload mein render karta hai. Private cards aur unke corresponding customer turns provider context se omit hote hain.

| Area                                 | Chat mein kya milega                                                                                                                             | Existing screen link                                       |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------- |
| Trips and ride payments              | Latest ride, most recent completed ride, current ride status, owned ride ka time, pickup/drop-off, fare, payment status aur receipt availability | My Rides, ride detail, active ride ya receipt              |
| Rider wallet                         | Available ₹ balance, pending/failed/successful top-up, recent ledger entries aur their actual status                                             | My Wallet ya transaction detail                            |
| Driver earnings and payouts          | Earnings, available balance, recorded cash, payout setup status, last/next payout jab available ho, applicable deductions                        | Driver wallet, ledger ya payout cycle                      |
| Account, vehicle and partner program | Current role, profile completion, onboarding/exit/verification status, public-facing rejection reason aur next required step                     | Edit Profile, My Vehicles, My Documents ya Partner Program |
| Places, notifications and support    | Own saved places, recent relevant notices, existing case ka status ya platform help                                                              | Saved Places, notifications ya same support thread         |
| Ride booking, emergency and pricing  | Available options aur approved guidance. Bookable fare requested route/category par existing quote flow se aayega                                | Booking, Emergency Contacts ya relevant settings           |

- [x] Previous, completed aur current rides alag select hote hain. Follow-up mein prior owned record dobara verify hota hai. Ambiguous ride context recent choices deta hai. Multiple recognized account topics ke liye bounded reads execute hote hain.
- [x] Cards exact data, timestamp aur allowlisted internal app destinations dikhate hain. Naya balance question current wallet read karta hai. Payments, account changes aur emergency contacts ke actions existing app screens mein available hain.
- [x] Lookup projection credentials, private documents, bank details aur staff-only notes exclude karti hai. Driver-only payload rider role mein retrieve nahi hota.

## Phase 4 · Contract, persistence aur operations

- [x] Additive migration `202611300005_support_assistant_context` existing support tables par versioned answer payload, agent display identity aur account-lookup switch add karti hai. Detail reads account-scoped hain.
- [x] Detail `latest_answer_id` aur `response_state` return karta hai. Existing message IDs, body aur API routes preserve hain. Active reply par two-second polling hai aur normal state mein five seconds. Hidden/background chat polling pause hoti hai.
- [x] Public messages ke sender name/avatar record ke saath project hote hain. Private notes customer chat se excluded hain.
- [x] Exact FAQs aur account replies local hain. General inference existing Workers AI Free settings use karti hai. **Support → Configure → AI** mein account lookup toggle aur outcome counts add hain. Single cron dispatcher preserved hai.

## Phase 5 · Scorecard aur release gate

- [x] Agent-needed queue, assigned agent ke unread messages aur customer closure request existing admin pending counts mein count hote hain. Inbox badge se filtered queue khulti hai. Account notifications assigned agent ko existing in-app path se milti hain.
- [x] Agent assignment ke baad dono sides ke read receipts displayed hain. Read marker visible conversation tak advance hota hai. New assignee ka marker reset hota hai.
- [x] Final draft aur closure request ek transaction mein chat history mein save hote hain. Pending request ke baad composer hide hota hai. Ticket owner aur assigned agent dono chat se pending closure confirm kar sakte hain. Agent ki closure request actual sender ke naam aur avatar ke saath dikhti hai.
- [x] Closure aur read receipts migration `202611300006_support_read_and_close` configured `lif_test.public` par applied hai. Prisma `db push` aur generate pass hue. API unit, PostgreSQL integration, 10 Flutter support tests aur 4 admin browser tests pass hue.
- [x] Android source `0.1.25+25` hai. Installed base `0.1.24+24` par Shorebird Patch 1 staging mein publish hua. Stable device verification pending hai.

Yeh proposed acceptance targets hain. Actual score Preview aur device checks ke baad record hoga.

| Area             | Release gate                                                                                                                                                                                                                                                                                                  |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Account accuracy | Fixed ride, balance, top-up aur payout fixtures mein **100%** amounts/status match. Cross-account, wrong-role aur stale-session tests mein **zero** leaks.                                                                                                                                                    |
| Chat UX          | Send, reopen, reply, keyboard aur deliberate scroll-back scenarios pass. **Single** action pair sirf newest eligible reply ke neeche. Thinking ka first frame send ke turant baad aur terminal state par clear. Agent ke first reply, missing avatar aur reassignment mein correct sender identity verify ho. |
| Answer quality   | At least 30 real-style synthetic Hinglish/English prompts. **90%+** responses correct and actionable in review. Invented balance, fare, transaction, policy ya account action **zero**.                                                                                                                       |
| Runtime          | Synthetic test environment mein personal lookup API p95 **under 2 seconds** ka initial target. Provider slow, offline, quota aur job retry states terminate ya recover predictably.                                                                                                                           |
| Delivery         | API tests, Flutter widget checks, Android real-device checks aur same API environment se linked staged patch pass. Production mein compatible API deploy verify karo, phir correct base par stable promotion aur relaunch ke baad running patch confirm karo.                                                 |

- [x] Isolated PostgreSQL fixtures ne own ride, exact balance, cross-account denial, ride follow-up, stale handoff rejection, private FAQ exclusion aur module lookups verify kiye. Additive migration `lif_test.public` par deployed hai. `db push` aur Prisma generate pass hue.
- [x] 259 API unit tests, isolated PostgreSQL integration, nine focused Flutter chat tests aur three Admin Playwright tests pass hue. Tests mid-chat agent join, duplicate prevention, dono taraf follow-ups, draft preservation, scrollback, account cards aur agent identity cover karte hain.
- [ ] API ka hosted Preview/production rollout, affected Android device verification, correct Shorebird base par patch aur stable device relaunch verify karo. Local ADB par device connected nahi tha.

## Mobile active inbox aur contextual help

- [x] Help Me mein open, in-progress aur waiting tickets list hote hain. Pending closure confirm hone tak ticket visible hai. Closed aur resolved chats apne direct link se accessible hain. Mobile `view=OPEN` bhejta hai, API pagination se pehle filter lagati hai, aur next batches `Load more` se milte hain.
- [x] Booking/pickup-drop-off, account/profile, My Rides, rider trip, driver trip, rider wallet, driver wallet, payment methods, vehicle registration/My Vehicles, Partner Program aur Saved Places mein shared request sheet use hoti hai. Har context ke eight suggested subjects hain. Topic select karne par editable Subject autofill hota hai. Trip actions ticket ke saath ride reference bhejte hain.
- [x] Flutter analyzer, 13 support tests, 259 API unit tests aur isolated PostgreSQL integration pass hue. Pagination test mein 52 resolved tickets ke peeche se saare 51 open tickets mile.
- [ ] Updated mobile entry points ka real-device check pending hai.
