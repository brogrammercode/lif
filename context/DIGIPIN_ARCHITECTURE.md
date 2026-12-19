# DIGIPIN in 1More

## Decision

Use India Post DIGIPIN as another way to enter, confirm and share a map point. Resolve a code to the centre of its grid cell. Keep the confirmed coordinates, readable address and verified catalogue gate in their existing fields. A DIGIPIN describes one cell, which can contain several business entrances or no building at all. It cannot establish ownership, a street name, routability, service coverage or a six-digit postal PIN. [India Post DIGIPIN](https://www.indiapost.gov.in/digipin), [technical specification, May 2026](https://github.com/INDIAPOST-gov/digipin/blob/a15339e8fdea93b13ae0d7336e567c9ae6ceac8e/docs/DIGIPIN_Technical_Document.md)

**Simple flow.** Rider ya admin existing search field mein code paste karega. Map us cell ke centre par jayega aur available address dikhayega. Pin ko drag karke entrance ya stopping point choose kar sakte hain. Confirm karne ke baad wahi point use hoga, aur us point ka code copy kar sakte hain.

## How it fits

```mermaid
flowchart LR
  A["Admin map picker"] --> G["Existing Nest geocode API"]
  B["Rider pickup and drop-off"] --> G
  C["Saved places"] --> G
  G --> D["In-process DIGIPIN codec"]
  G --> E["Published catalogue and address fallback"]
  D --> P["Confirm the exact selected point"]
  E --> P
  P --> F["Existing place, trip and campaign writers"]
  F --> R["Existing routing, validation and access controls"]
```

The codec uses the official WGS84 rectangle, ten 4-by-4 subdivisions and the published character grid. Each cell spans about 3.8 m north–south. East–west width varies with latitude. The rectangle covers territory beyond India's land boundary. Successful decoding alone therefore says nothing about city coverage or whether a driver can reach the spot. Encode/decode work without an upstream call, map tiles, a database lookup, an API key, a job or a provider account. Browser and mobile clients still need their existing 1More session and connection for this first integration. [Technical specification](https://github.com/INDIAPOST-gov/digipin/blob/a15339e8fdea93b13ae0d7336e567c9ae6ceac8e/docs/DIGIPIN_Technical_Document.md), [reference implementation](https://github.com/INDIAPOST-gov/digipin/blob/a15339e8fdea93b13ae0d7336e567c9ae6ceac8e/src/digipin.js), [UPU overview](https://www.upu.int/en/news/2026/august/indias-digipin-and-the-future-of-postal-addressing)

### Integration options

| Option | Operational trade-off | Decision |
| --- | --- | --- |
| Derive in the existing Nest API | One codec and version. Existing clients use the same contract. New users still need connectivity to reach 1More. | Use for the first release. |
| Add an on-device codec later | Can convert in poor connectivity. Requires test vectors across Dart and TypeScript, and local map tiles if users must visually confirm offline. | Evaluate after the pilot. |
| Call a hosted service for each code | Adds latency, another failure point, dependency on an external policy and a transfer of precise coordinates. | The grid can be evaluated in process. |
| Persist a code column on every location | Can serve exports or indexed lookup, but duplicates information and needs immutability or synchronization rules. Two nearby entities can share a code. | Derive until an approved consumer needs indexed or persisted reads. |

India Post's wider DHRUVA framework also describes a separate digital-address layer with aliases, consent and validation workflows. The first 1More integration uses only the deterministic grid. A future alias or verification integration would need separate approved contracts and data-access decisions. [India Post DHRUVA framework](https://www.indiapost.gov.in/documents/offerings/intiatives/IP_30052025_Digipin_English.pdf#page=15)

### Input and response

| Flow | Contract |
| --- | --- |
| Paste or search a complete code | The shared `/geocode/search` returns one coordinate result with `digipin`, `lat`, `lon` and `address_level: "digipin"`. Exact code matches bypass catalogue text search and external providers. |
| Move or confirm a pin | Existing `/geocode/reverse?pin=true` returns `digipin` when the requested point is inside the grid. The lookup still prefers the published place, then the ordinary address provider, then approximate locality or coordinates. |
| Preserve a pasted point | Display the address when available. Keep the decoded coordinates and allow the operator or rider to move the pin before confirmation. Avoid attaching a nearby place or gate reference that would replace the decoded coordinates during booking. |
| View a published place | Derive the code from the published place pin for details. A verified gate can be in another cell. Gate selection remains a separate explicit action. |
| Invalid or partial input | Exact code recognition uses the approved alphabet and length. Other text follows the existing place search. Accept lower-case and spaced paste, plus historical 3-3-4 hyphenated input. Return a continuous uppercase code in the API and on copy. |

### Use cases and priority

| Workflow | Value | Delivery |
| --- | --- | --- |
| Rider pickup and drop-off | Resolve a point even when a lane, campus or informal address is hard to find by name. Confirm a safe stopping point before booking. | First slice |
| Saved places | Paste a code to locate Home, Work or another private destination. Display the code derived from the selected point. | First slice |
| Admin Places, meeting points and map-based configuration | Use the existing picker to find a location. Keep city-boundary, publication, review and campaign radius controls. | First slice |
| Driver trip and dispatch | Show a copyable pickup or drop-off code to the assigned driver, especially when address wording is ambiguous. Use routing and verified gates for the vehicle approach. | Follow-up |
| Catalogue CSV and data QA | Support an optional `digipin` input column. When a row has coordinates and a code, verify that the coordinates encode to that cell. Report conflicts in the ten-row preview and validate again at apply. Existing `L1`-style place codes stay separate. | Follow-up |
| Support and operational handoff | Copy the ride's confirmed pickup or drop-off coordinate reference in the existing authorized view. Keep that data out of AI training, FAQ drafts and broad exports. | Follow-up |
| Sharing and navigation | Copy the code or a deliberate location link from a confirmed public or user-owned point. An internal deep link can route to the map selection flow. | Follow-up |
| Analytics and coverage | Use a coarser spatial aggregation if a real use case emerges. Evaluate gaps around pickup gates and place coverage without retaining per-person code histories. | Evaluate with a city pilot |

## Data and trust

- **Derived data.** The first release needs no column, backfill, new route, SQL trigger, cron, or new environment variable. Compute the code from the specific coordinate being shown. Existing rows immediately support derived reads through the same API. For future offline or export needs, materialize it only where a consumer requires it and enforce alignment with the source coordinates.
- **Authority.** Codes are public reference values and can be generated by anyone. The city geometry, service radius, ride ownership, gate IDs and publication state continue to come from the existing API and PostgreSQL rules.
- **Accuracy.** Device GPS uncertainty can exceed the cell size. A decoded point starts at cell centre and can land on a roof or across a boundary. Keep the map and confirmation visible. Never substitute a nearby verified gate unless the user chooses it. Keep postal PIN, human address and DIGIPIN as separate concepts.
- **Privacy.** Treat a person's DIGIPIN as precise coordinates. Make copy and share explicit. Preserve private saved places and ride participant access. Keep raw codes and exact coordinates out of new analytics and telemetry. Carry the existing request logging policy and review query-string redaction before public share or heavy use.
- **Performance.** Codec work is bounded to ten iterations. The exact-code branch reaches no database or vendor. Reverse address lookup uses the current cache and fallback rules. Derive codes only for returned results and selected pins. Rollback removes the new parsing and display paths without data repair.
- **Brand and interoperability.** The May 2026 specification defines the official mark and canonical spelling. New copy values use ten uppercase characters with no separators. The first interfaces bundle the India Post mark from its Apache 2.0 repository, and the codec follows the published specification. [Official mark](https://github.com/INDIAPOST-gov/digipin/blob/a15339e8fdea93b13ae0d7336e567c9ae6ceac8e/docs/images/DIGIPIN_Logo.png), [bundled license](licenses/INDIA_POST_DIGIPIN_LICENSE.txt)

## Rollout and acceptance

1. Verify the codec against the pinned official implementation at the rectangle corners, internal subdivision boundaries and ordinary points. Verify that encoding a decoded centre returns the same identifier.
2. In the admin picker, paste a known code and select the result. Verify that the map opens at its centre. Drag the pin into the adjacent cell and verify that the displayed code reflects the new point. Saving a place or campaign still uses existing confirmation and validation.
3. In the rider flow, paste a public code for pickup and drop-off, including one near a published landmark. Verify that the stored confirmed point follows the selection and the landmark label does not introduce a gate reference. Confirm a named gate from catalogue search as a separate case.
4. In a saved-place picker, repeat with reverse geocoding unavailable. The code and cell centre must remain usable. Confirm that another signed-in account cannot read the saved place.
5. Pilot with approved public pins and both rider and driver accounts. Compare exact-code resolution and ordinary search latency, the share of users adjusting the initial pin, and recurring pickup mismatches. Use aggregate counters by workflow and broad city context.
6. Release the API before the clients that show the new code. Use the existing Vercel and mobile release procedures when authorized. Confirm the pilot in each environment, since tests do not establish deployment.

## Delivery plan

- [x] Inspect existing admin, rider and saved-place location entry and the current India Post specification.
- [x] Add the deterministic codec to Nest geocoding and verify 4,099 coordinate and centre results against the pinned official reference.
- [x] Wire code entry and readout to existing admin and mobile map controls.
- [x] Verify exact coordinates, legacy paste, ordinary search, provider fallback, gate selection and city-boundary behavior in local suites.
- [ ] Verify hosted admin and authenticated rider/driver device flows after an authorized release.
- [ ] Add driver trip codes, operator sharing and CSV support when those workflows are approved for rollout.

Reference tools for manual verification are the [India Post finder](https://dac.indiapost.gov.in/mydigipin/home) and the [official project repository](https://github.com/INDIAPOST-gov/digipin). A city pilot can compare already approved public pins and gates against the finder and measure pickup corrections and rider confirmation rates before broader rollout.
