# 1More brand, media and notifications

## Targets and release sequence

| Target | Phase 1 | Phase 2 | Release acceptance |
| --- | --- | --- | --- |
| Admin web | Replace shared brand artwork and favicon | Audit desktop/mobile chrome and browser cache behavior | Header, sign-in and browser tab use new artwork |
| Mobile artwork | Generate Android and iOS launcher assets, Android small notification mask and in-app logo | Check installed home screen, notifications, app switcher and native-to-Flutter launch | New native builds on both platforms |
| Splash and login | Replace the supplied clips, retain video dimensions and cover layout, remove audio tracks and mute playback | Verify handoff, loop behavior, foreground/background and offline playback | Splash plays once from the start and login loops as before |
| Finding a driver | Package the supplied Lottie animation and reuse the current search slot | Check reduced motion and navigate away while it runs | Preserve the 220 px width cap, 115 px height cap and silent rendering |
| Notification sound | Normalize filenames, package native Android resources and iOS assets, map events by audience | Register Android channel versions, provide foreground and background behavior and test device settings | Each mapped event requests the assigned sound when permission and system settings allow |
| Notification API | Centralize the runtime event policy and inbox writer, retrofit confirmed trip actions | Add installation registration, transactional delivery outbox, FCM/APNs and durable retry | Duplicate transitions do not notify twice, routing and data access remain account scoped |

## Asset rules

- Preserve the supplied cream-on-red artwork for full-color surfaces. Use a white-on-transparent mask for Android's small status-bar icon. In-app chrome can scale the wordmark separately from native square launcher icons.
- Keep the supplied timings and source aspect ratio. Match the existing cover/contain rules at the UI boundary. Extract the splash poster from the replacement clip.
- The provided animation is 460 × 320 at 60 fps with 240 frames. Render the bundled JSON without an audio channel.
- Android and iOS respect notification permission, mute, volume, Focus/Do Not Disturb and channel settings. An app can select its configured sound, while the OS and user control audibility. Android channel sound is fixed when a channel is first created. Use a stable ID and version it only when the sound changes. [Android channels](https://developer.android.com/develop/ui/views/notifications/channels), [Firebase foreground delivery](https://firebase.google.com/docs/cloud-messaging/flutter/receive-messages)

## Sound assignment

| Resource | Rider | Driver |
| --- | --- | --- |
| `ride_cancelled` | A relevant ride was cancelled | A relevant ride was cancelled or its assignment was removed |
| `arrival_granted` | Assigned driver arrived at pickup | Ride granted is also listed on this supplied file |
| `driver_found_request` | Driver assigned | Incoming ride offer |
| `payment_done` | Ride payment recorded | Ride payment recorded |
| `ride_start_granted` | Ride started | Assignment confirmed |

Two filenames claim driver “ride granted”. Use `ride_start_granted` for confirmed driver assignment and `arrival_granted` for rider arrival. Keep a single sound per event and recipient.

## Event inventory and delivery policy

Events here are candidate notification boundaries. A transaction, deduplicated webhook, or authenticated domain transition is the source. UI-only changes and failed validation stay inline.

| Domain | Rider / account owner | Driver / partner | Delivery intent |
| --- | --- | --- | --- |
| Account and profile | Account created, email or phone verified, profile completion or missing details, material profile change, account restriction/restoration or deletion outcome, security alert | Same plus driver eligibility unavailable/restored | Inbox and security email where configured. Reminders opt-in and deduplicated |
| Ride discovery | Request submitted, scheduled, searching timeout, no driver, driver assigned/reassigned, ETA change, ride offer expiry | Offer received, offer cancelled/expired, offer accepted/rejected, assignment confirmed/removed, alternate driver selected | Time-sensitive eligible push. Offers carry short expiry and recipient eligibility checks |
| Pickup and travel | Driver en route/arrived, waiting, pickup point changed, no-show, ride started, stop/drop-off change, trip ended, receipt ready | Pickup or trip change, rider arrived/ready, waiting or no-show eligibility, trip start/end and receipt | Inbox for durable outcomes. No push per GPS update or polling cycle |
| Cancellation and follow-up | Cancellation by rider/driver/system, fee applied/waived, reschedule, safety follow-up, rating reminder and rating submitted | Cancellation by either party/system, cancellation compensation/fee, support follow-up, rating reminder | Recipient-specific wording. Suppress routine self-action echoes except durable confirmations |
| Ride payments | Fare ready, pending/captured/failed/cancelled/expired, wallet debit, cash recorded, receipt, duplicate charge review, refund requested/processed/failed, dispute opened/resolved | Collection requested, online/cash collected, payout credit, fare/commission correction, refund/dispute/chargeback and reversal | Operational notices. No payment instruments, credentials or verification codes on lock screens |
| Rider wallet | Top-up initiated/pending/succeeded/failed/cancelled/expired, debit/credit/hold/release, refund issued/reversed, cashback, admin adjustment, low balance reminder | Earnings credit/debit, deductions/fees, balance adjustment, temporary hold and release | Push for meaningful status changes. Intermediate checkout state stays in-app |
| Driver payouts | Refund or wallet settlement where applicable | Payout destination verification/change, payout scheduled/queued/submitted/successful/failed/returned/retried/held, payout statement, payable adjustments | Inbox plus transaction push. Generic locked-screen copy |
| Partner program | Application created/submitted, document upload, reviewer assigned, changes requested, appointment reminder, approved/rejected/withdrawn, agreement ready/signed, activation | Same plus renewal/expiry, compliance hold, exit requested/approved, dues pending/paid, reinstatement | Existing email and inbox. Push selected urgent changes |
| Vehicles and documents | Relevant ride vehicle change | Added, verification pending/approved/rejected, correction requested, document expiry reminder/expired, vehicle disabled/re-enabled | Deduplicated reminders and explicit expiry transitions |
| Support and safety | New ticket, agent reply, status change, assignment, resolved/reopened, evidence requested, emergency-contact or safety case follow-up | Same when a driver owns the case | Generic lock-screen copy. Role and ticket ownership rechecked at open |
| Offers, coupons and engagement | Offer eligible/expiring, coupon issued/redeemed/denied/refunded, streak milestone or expiring, leaderboard results, referral status | Eligible campaign/incentive, reward granted/expired/adjusted, streak and referral updates | Separate opt-in marketing and engagement channel, quiet hours and daily caps |
| Places and operations | Saved-place change, shared contribution approved/rejected, correction resolved, planned service outage/recovery | Same plus permitted service area or availability changes | Inbox first. Broadcast only with explicit targeting, expiry and owner approval |

## Service architecture and tasks

1. **Policy.** Define stable event types, role/audience, inbox type/category, default channel, sound, urgency, TTL and safe navigation metadata. Keep the same public inbox list/read contract. Use server-owned copy templates. Never infer identities or sound policy from arbitrary titles.
2. **Producers.** Notify only after a successful business transition. Write the inbox event and push work from the producing PostgreSQL transaction. Scope recipient IDs from ride, wallet, ticket or application participants. Use idempotency by transition, recipient and logical delivery channel.
3. **Installations.** Authenticated add/update and revoke endpoints. One active owner per installation token, reassignment on account switch, revoke on logout, retire unregistered tokens, suppress tokens from older installations that lack required sound channels. No raw tokens in logs.
4. **Settings.** Keep account and installation preferences for categories, opt-outs, device permission and quiet hours. Promotion requires separate consent. Default locked-screen copy contains minimal location/business context.
5. **Delivery.** FCM HTTPS v1 via the existing Google authentication library, mapped to Android channels and APNs bundled sound names. Use an outbox with stable IDs, claims and jittered retry for throttling or transient failure, permanent-failure handling and expiry. Kick delivery after commit for urgent trip events and use the existing one daily Vercel cron for bounded recovery. A provider receipt means accepted for delivery. Playback and display depend on OS state.
6. **Client.** Initialize after Firebase and current account are ready, bind/refresh device tokens, create native channels before registration, use exactly one presenter per app lifecycle state, and deduplicate opens/presentations by notification ID. Verify authorization before showing a destination. Keep service-tracking and user alerts on separate channels.
7. **Ops.** Add redacted counts for queue age, retries, expired jobs, invalid tokens and per-event send rates. Verify sandbox routing for both roles, blocked permissions, disabled channels and Focus, active/background/process restart, cold opens, slow networks, account switch and duplicate callbacks. Rate-limit high-volume and promotional fan-out.

## Rollout gates

- Rebuild Android and iOS to install icon and sound resources. Distribute admin assets through the existing deployment pipeline.
- Supply an authorized Firebase sender credential on the server and configure APNs credentials and Apple signing entitlements for the correct bundle. Validate provider setup using registered test devices.
- Enroll the sound-aware app version before switching on production notification assignment. Keep in-app inbox as the durable fallback.

## Data model and ownership

| Record | Owner and keys | Lifecycle |
| --- | --- | --- |
| `notifications` | Existing account-owned inbox item. Opaque ID and optional `data.event` plus domain references. | The business transaction creates the row. Existing inbox read routes retain account guards. Successful provider submission marks `sent_at`. |
| `devices` | One owner per unique provider token. Platform and last-seen time determine eligibility. | Authenticated install registers after OS permission. Token rotation revokes the previous token. Sign-out revokes the registration and deletes the local Firebase token. FCM invalidation revokes stale tokens. Devices unseen for 30 days are excluded from new deliveries. |
| `notification_deliveries` | Composite key of inbox ID and device ID. Indexed ready queue. | Transactional fan-out, bounded claim with `SKIP LOCKED`, two-minute lease, retry with jitter, maximum five attempts and expiry. Completed/expired rows age out through bounded cleanup. |
| `ride_offers` | Driver profile, ride and expiration. | Alert is eligible only while its offer is sent and its ride is searching. FCM/APNs receive the remaining TTL. |
| `auth/session` | Existing client session and account authorization. | Permission is per installation. Sensitive transactional detail remains inside the authenticated app. Production account-switch and offline logout need physical-device drills. |

```mermaid
flowchart LR
  Domain[Confirmed PostgreSQL transition] --> Inbox[Account inbox entry]
  Inbox --> Outbox[Transactional delivery rows]
  Device[Authenticated device registration] --> Outbox
  Outbox --> Worker[Bounded dispatch and daily recovery]
  Worker --> FCM[Firebase Cloud Messaging]
  FCM --> Android[Android notification channels]
  FCM --> APNs[APNs and bundled iOS sounds]
  Inbox --> App[Existing in-app inbox]
```

## Phase checklist

### Phase A — Brand and mobile media

- [x] Replace the admin header and sign-in asset and add the browser favicon.
- [x] Replace the shared Flutter artwork and all Android and iOS launcher sizes.
- [x] Derive the monochrome Android status-bar mark from the first character of the supplied artwork and assign it to delivery and driver location tracking.
- [x] Keep the native iOS launch poster and Flutter poster in sync with the new clip.
- [x] Package the 3.00-second 1080 × 1920 splash and the 13.70-second 720 × 1280 login loop. Preserve the original video streams and strip audio.
- [x] Replace the driver-search media with the supplied Lottie JSON in the existing layout slot and respect reduced-motion settings.
- [ ] Verify icons, splash transitions, media cropping and animation on a physical device and an installed admin browser.

### Phase B — Native notification sounds

- [x] Bundle the five supplied MP3s as Android `raw` resources and convert those same sounds to mono PCM CAF for the iOS app target.
- [x] Keep one versioned Android channel for each assigned sound and a standard channel for general updates.
- [x] Bind foreground Android delivery to the same native channel as FCM background delivery. Set iOS foreground presentation options and bundle the same sounds.
- [x] Apply push permissions, iOS push capability and account-bound registration.
- [ ] Send all seven mapped event classes to rider and driver test accounts on installed Android/iOS builds. Verify muted device, Focus, permissions denied, channel muted, foreground, background, and terminated states.
- [ ] Verify duplicate alerts at the provider boundary and account changes on a device.

### Phase C — Producer wiring

| State | Producer | Wired behavior |
| --- | --- | --- |
| Implemented | Offer sent or reissued, ride assigned, driver arrives, ride starts, ride completes, ride has no driver, ride is cancelled | Ride/offer state transitions produce inbox entries and queue delivery. Matching reads can kick the queue after completing their side effects. |
| Implemented | Ride payment captured, failed or refunded | Payment row state, including the cash confirmation and wallet/online paths when they reach `CAPTURED`. Both accounts receive successful collection. |
| Implemented | Top-up captured, failed, cancelled, refunded, under review, wallet adjustment | Use committed status and ledger changes. No pending-checkout push. |
| Implemented | Payout paid, partly paid, failed, reversed or under review | Use the committed driver payout state. Payment values stay inside the authenticated wallet. |
| Implemented | Name and contact number completed, vehicle verified or rejected | Scope to the affected account. Ordinary profile edits and location heartbeats stay silent. |
| Inherited | Existing support, partner application, driver account and exit notices | Existing qualifying in-app notices feed the same delivery queue with generic lock-screen copy. |
| Implemented | Driver document and rider rating reminders, received reviews, payout-method changes, actual trip endpoint changes and emergency-contact changes | Existing workflows emit scoped alerts. Reminder issuance is replay-safe. |
| Planned | Scheduled-ride reminders, ETA threshold alerts and safety escalation | Requires persistent booking, ETA policy or escalation workflow as applicable. |
| Implemented | Eligible banner campaigns and coupon application | Banner push requires opt-in and matching audience, location and daily limits. Coupon application records a transaction notice. |
| Planned | Coupon discovery campaigns, referral and streak communications | Require dedicated eligibility and fan-out rules. |

### Phase D — Dispatch, release and operation

- [x] Add the additive PostgreSQL migration and authenticated device route to both API URI versions.
- [x] Keep transaction writers free of provider calls. Kick the dispatcher after successful API handlers and register recovery with the single existing daily cron.
- [x] Enforce account ownership and active account state, discard expired offers and revoke unregistered tokens. Log provider status without raw tokens or private contents.
- [x] Use Android tag and APNs collapse ID to keep one displayed notification per inbox ID where supported. Transport remains at-least-once across an ambiguous provider response.
- [x] Add offer opt-in, dispatch-time consent checks, routine-alert quiet hours and a daily campaign cap.
- [ ] Add finer per-category preferences and any broader suppression policies needed by new campaigns.
- [x] Expose authorized, aggregate delivery metrics for queue age, acceptance, failures, invalid tokens, expiry and retries.
- [x] Show delivery counts in admin under Support → Configure → Notifications.
- [ ] Add physical-device display measurements.
- [ ] Enable the Firebase Cloud Messaging API for the Firebase project used by this app. Give the backend sender permission to create messages in that project. Configure `FCM_PROJECT_ID` with the project ID and use an approved ADC identity or the server-only `FCM_SERVICE_ACCOUNT_JSON` secret. Keep credentials out of the Flutter bundle and admin web.
- [ ] Configure the APNs authentication key in Firebase Cloud Messaging for the registered iOS app and use provisioning with Push Notifications enabled. Match the build's APNs environment.
- [x] Deploy the SQL migration and verify zero schema drift on configured `lif_test`.
- [ ] Deploy the production migration before the API, then ship signed native builds to pick up icon files, plugins, channels and iOS resources. Verify signed builds before turning on sender credentials.
- [ ] For rollback, disable the FCM sender configuration and roll back clients/API as needed. Preserve the notification ledger and migration history.

## Verification matrix

| Scenario | Required evidence |
| --- | --- |
| Rider assigned and driver offered/granted | Correct recipients and sound on both operating systems. Expired or non-searching offers never claim delivery. |
| Arrival, start and cancellation | Distinct mapped sounds with one event per applicable transition. Same-status rewrites produce zero new notices. |
| Cash, wallet and online settlement | Successful payment queues both recipients. A failed provider callback or rollback cannot send a paid alert. |
| Profile, wallet, verification and payout | Only the scoped owner sees the inbox item. Push copy stays generic for sensitive updates. |
| Device enrollment and rotation | Logged-out, transferred, revoked and stale devices do not receive new notifications for a prior account. An invalid FCM token is retired. |
| Recovery | Two dispatchers claim unique work, transient errors retry, expired work is skipped, and the cron configuration still contains one schedule. |
| Media and icons | Rebuilt native app assets, cover framing, no video audio stream, valid iOS resources and Android channels. Browser favicon uses the new artwork. |
| Privacy and sound suppression | Operating-system permissions, user volume, per-channel settings and Focus still apply. Locked-screen copy contains no private account, location or payment details. |


## Follow-up implementation for Android 0.1.32+32

- Added opt-in offer notifications, a per-account daily cap, one notice per campaign, eligibility and consent checks before send, and optional quiet hours from 10 PM to 8 AM IST. Time-sensitive ride and safety notices can still deliver during quiet hours.
- Added notice producers for payout-method changes, actual trip endpoint changes, ride reviews, applied coupons and emergency contact changes. Added deduplicated driver document and rider rating reminders under the existing daily job.
- Added the authenticated admin delivery metrics endpoint for queue, retries, provider acceptance, failures and expiry. The dashboard is under Support → Configure → Notifications.
- Scheduled rides and referrals do not have persisted workflows that can produce alerts. Coupon marketing before apply, referral and streak campaigns, and richer safety or ETA alerts still require corresponding producer rules. Live provider and physical-device tests stay open until credentials and signed devices are available.
- APK artifact naming follows `1More_<day>_<month>.apk`.
