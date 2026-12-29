# Source onboarding evidence

## P07/P08 supplemental scope

The supplemental registry records Overture and Geofabrik as licensed extracts and documents the municipal, regulatory, merchant and institutional sources still awaiting suitable inputs. Government Open Data Licence applicability depends on the individual dataset. No eligible Ward 01 document release was found for government, civic or merchant bulk retention. [Government Open Data Licence](https://data.gov.in/Godl) · [Portal terms](https://data.gov.in/terms-of-use)

The Ward 01 supplemental bundle reverified 35 observations from the independently licensed Overture release. The adaptive pilot reconciled those observations and one separate ODbL graph feature, plus a live Bihar reference-envelope check. Authoritative ward metrics stay unknown pending an eligible polygon revision. [Overture attribution](https://docs.overturemaps.org/attribution/) · [OSM licence](https://www.openstreetmap.org/copyright) · [Bihar Ward layer](https://gisserver.bihar.gov.in/arcgis/rest/services/AdministrativrBoundaries/Ward/MapServer/0)

## P05/P06 discovery and browser evidence

| Source | Observed result | Available use |
|---|---|---|
| Bihar GIS service catalogue | Twelve verified layer schemas in `config/government_layers.csv`. Separate education, health, social welfare, water, transport, offices, bridges and roads. | Public metadata reference. Feature reuse remains under review. The state assembly booth layer has a different jurisdiction. |
| Bihar SEC Form A | Public selector verified seven municipal Ward 01 booths with station and catchment descriptions. | Signed-out reference. Commercial catalogue reuse requires separate authorization. |
| Bhagalpur municipal downloads | Public index lists municipal roads and scheme references. Ward-specific reuse and effective revision remain unverified. | Source lead for local works and utility records. |
| Geofabrik Eastern Zone | The isolated browser verified the archive page and bounded checksum download. Independent scanning of the pinned 2026-12-26 extract yielded the Champa Nala line. | Licensed ODbL locality and infrastructure observations with attribution. |
| Overture Places | Existing licensed bundle verified at 35 reference-envelope candidates. | Independent review lineage. Ward and Places eligibility await downstream acceptance. |
| Google Maps | Provider documents key-free map links for individual viewing. Collection and dataset reuse are blocked in this project. | Manual targeted viewing where allowed. No Google request was dispatched by discovery. |

[Bihar GIS](https://gisserver.bihar.gov.in/arcgis/rest/services) · [SEC polling list](https://sec.bihar.gov.in/forpublic/ListOfPollingBooth.aspx) · [Municipal downloads](https://bhagalpurnagarnigam.in/downloads/) · [Geofabrik archive](https://download.geofabrik.de/asia/india/eastern-zone/index.html) · [Google Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) · [Google Maps terms](https://www.google.com/help/terms_maps/)

## P03/P04 verified scope

| Source | Current use and live evidence | Condition for broader use |
|---|---|---|
| Bihar Ward layer | First choice for identity and public geometry references. Live count and ID reconciliation returned 51 distinct Bhagalpur wards. Ward 01 matches object 1561. Schema and WGS84 extent probes passed. | Obtain documented effective revision and reuse permission for exact polygons before acquiring or retaining geometry. |
| Bihar SEC Form 6 | First choice for descriptive boundary references. Live scoped parser verified four directions for Ward 01. Effective date is unavailable from the response. The linked PDF is an illustrative municipal ward map. | Establish current revision, intended-use rights and coordinate reference from an eligible authority before using it for geometry. |
| Overture Places | Verified local extract yields 35 licensed review candidates. Upstream attribution is preserved. | Canonical ward assignment and Places handoff require the official polygon and later acceptance checks. |
| Geofabrik Eastern Zone | Licensed, dated OSM extract verified. The scoped scan returned zero matching candidates. | Preserve attribution and license obligations for future extracts. |
| Bihar BEGIS and SEC GIS | Public municipal catalogue references. SEC GIS identified ULB 249630. | Keep browser catalogue and authenticated download flows separate from governed public reads. |
| Private.coffee Overpass | Unavailable after 504 and timeout. The registry prevents live dispatch. | Reassess endpoint availability before changing its capability status. |

The SEC terms permit acknowledged personal or non-commercial use and require prior written permission for commercial reproduction. The public Form 6 reference check reads the scoped row in memory. The SEC terms do not establish a reuse decision for the Bihar GIS feature service. [SEC terms](https://sec.bihar.gov.in/SECOfficial/TermsConditions.aspx) · [Form 6](https://sec.bihar.gov.in/ForPublic/NagarNikayPopulationReport.aspx?DID=22&SID=3&SN=311) · [Ward map](https://sec.bihar.gov.in/NagarPalika/Doc/Ward/20220511133817526311.pdf)

## Bihar ward boundary candidates

The Bihar Election Geo-Intelligence System lists separate Ward and ULB Boundary layers. The State Election Commission GIS page distinguishes ULB types from block and Panchayat filters. The SEC publishes the 2022 GIS mapping instructions. These references support further onboarding. They do not identify the exact current Ward 01 polygon or establish retention and export rights. [BEGIS](https://gis.bihar.gov.in/DEPTS/ElectionNew.aspx), [SEC GIS](https://gis.bihar.gov.in/DEPTS/secb.aspx), [SEC instruction index](https://sec.bihar.gov.in/InstructionLetterReportNP.aspx)

On 27 December 2026, PowerShell HTTPS and Windows curl could not validate the BEGIS connection. Curl returned code 60 and reported an untrusted trust anchor. The research index returned the public interface. No geometry or voter-roll content was downloaded or persisted. The initial Ward 01 and ULB code entered the local registry as candidate inputs. Verify source publisher, exact layer, effective revision, intended operations and reuse rights before activation.

The public browser reached the SEC GIS without signing in. In Administrative Boundaries, BHAGALPUR → Urban → Nagar Nigam → Bhagalpur Nagar Nigam displayed option value `249630`. The local registry treats that municipality code as observed at the official interface. Ward 01 remains a candidate until its exact official geometry, revision and reuse rights are verified. [SEC GIS](https://gis.bihar.gov.in/DEPTS/secb.aspx)

## Live attribute-only verification

The pinned CA bundle verified HTTPS without disabling certificate checks. The public SEC map script identified the official Ward layer. Live metadata reported polygon geometry, WGS84, the identifier fields and Query support. A bounded attribute-only query returned exactly one Ward 01 record for ULB 249630: object 1561, ward code 24963001, Ward - 01. The command excluded geometry and voter fields. [Official Ward layer](https://gisserver.bihar.gov.in/arcgis/rest/services/AdministrativrBoundaries/Ward/MapServer/0)

The BEGIS interface displays an all-rights-reserved notice. The reviewed layer metadata did not supply a reuse license or effective polygon revision. Its query capability and general guidance did not establish the runbook’s layer-specific retention decision. Geometry acquisition and catalogue import remain gated on that evidence. [BEGIS](https://gis.bihar.gov.in/DEPTS/ElectionNew.aspx), [DST geospatial guidelines](https://surveyofindia.gov.in/documents/uploads/document-776-Final%20Approved%20Guidelines%20on%20Geospatial%20Data.pdf)

## Exact Ward 01 source and licensed candidate scan

The public ArcGIS extent query for the already matched object returned WGS84 west 86.925413676, south 25.244949542, east 86.935324232 and north 25.256202814. This is a bounding rectangle. It cannot establish inside/outside Ward 01. The layer metadata returned no revision, editing information or licence text. Bihar’s layer-download page requires sign-in. NATMO publishes unrestricted district-scale material but no exact Ward 01 polygon was identified there. The public NMCG report maps are reference material for this workflow. NMCG’s reproduction policy excludes third-party rights. [Ward layer](https://gisserver.bihar.gov.in/arcgis/rest/services/AdministrativrBoundaries/Ward/MapServer/0) · [Bihar layer download](https://gis.bihar.gov.in/DEPTS/GisLogin.aspx) · [NATMO district record](https://www.geoportal.natmo.gov.in/dataset/bhagalpur) · [NMCG policy](https://nmcg.nic.in/websitePolicies.aspx)

Candidate acquisition uses separately licensed OSM data within the reference rectangle. The bounded Private.coffee query failed with HTTP 504 and a reduced diagnostic request timed out. The fallback uses the dated Geofabrik Eastern Zone extract and the publisher checksum. POI rows remain separate from eligible Places input until ward membership and actual coordinates are confirmed. [Overpass terms](https://overpass.private.coffee/) · [Geofabrik extract](https://download.geofabrik.de/asia/india/eastern-zone/index.html) · [OSM licence](https://www.openstreetmap.org/copyright)

Overture Places Explorer loaded the reference area and exposed its export control. The browser export timed out. The official, hash-locked Overture CLI succeeded with the same rectangle using release 2026-12-16.0. The approved candidate CSV contains 31 Meta, two Microsoft and two Foursquare rows, with the published upstream licence recorded per row and contact fields excluded. The official Bihar query confirmed 14 intersections and 21 disjoint points for this snapshot. Intersects can include the edge. The result establishes a public point reference and does not supply a locally reusable polygon or independent field verification. [Overture Places licence](https://docs.overturemaps.org/attribution/) · [Release notes](https://docs.overturemaps.org/blog/2026/12/16/release-notes/) · [ArcGIS query contract](https://developers.arcgis.com/rest/services-reference/enterprise/query-map-service-layer/)
