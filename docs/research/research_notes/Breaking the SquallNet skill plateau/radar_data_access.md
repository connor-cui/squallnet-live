# Radar (and lightning/satellite) data access for ASOS point features, Great Lakes/Northeast, winters 2020-21 to 2026-27

Research date: 2026-12-10 (UTC ~21:00). Method: official doc pages, plus directory listings, S3 ListObjectsV2 index XML and HTTP HEAD requests only. No data files were downloaded. Items marked UNVERIFIED were not confirmed against a primary source in this session.

## 1. IEM NEXRAD composites (n0q / n0r): archive URLs, coverage, etiquette, cropped services

### Takeaway
The IEM archive has a CONUS n0q PNG every 5 minutes (288 per day), at `https://mesonet.agron.iastate.edu/archive/data/YYYY/MM/DD/GIS/uscomp/n0q_YYYYMMDDHHMI.png` plus a `.wld` world file. Full frames are larger than assumed: 2.5 MB in Jan 2021 but 7 to 8 MB in Dec 2022 and Jan 2024. The source changed in April 2022, so the n0q series is not one continuous product across the training winters. A time-aware WMS (WMS-T) for n0q exists and supports EPSG:4326, so a cropped fetch looks possible, but a cropped GetMap request was not verified.

### Cited Findings
- **Archive path (both products, UTC dates):** `https://mesonet.agron.iastate.edu/archive/data/YYYY/mm/dd/GIS/uscomp/`. The current-data folder is `/data/gis/images/4326/USCOMP/` and holds the 10 most recent rasters. — [IEM NEXRAD composite docs](https://mesonet.agron.iastate.edu/docs/nexrad_composites/)
- **File names, checked by directory listing.** `n0q_YYYYMMDDHHMI.png` and `n0q_YYYYMMDDHHMI.wld`, plus daily maxima `max_n0q_0z0z_YYYYMMDD.png`. 2021-01-15 has 288 n0q PNGs and 288 n0r PNGs. 2022-12-23 has 288 n0q PNGs and no 5-minute n0r files (only `max_n0r_*`). 2024-01-12 has 1,152 non-max file links, i.e. 288 timestamps × (n0q, n0r) × (png, wld). — [listing 2021-01-15](https://mesonet.agron.iastate.edu/archive/data/2021/01/15/GIS/uscomp/), [listing 2022-12-23](https://mesonet.agron.iastate.edu/archive/data/2022/12/23/GIS/uscomp/), [listing 2024-01-12](https://mesonet.agron.iastate.edu/archive/data/2024/01/12/GIS/uscomp/)
- **World file, checked.** `n0q_202101151220.wld` holds `0.005 / 0.0 / 0.0 / -0.005 / -126.0 / 50.0`. That is 0.005° pixels with the upper-left at 126W, 50N, which matches the project's assumption. — [wld file](https://mesonet.agron.iastate.edu/archive/data/2021/01/15/GIS/uscomp/n0q_202101151220.wld)
- **Coverage and product history (documented):**
  - N0R: every 5 minutes since 1 Jan 1995.
  - N0Q: every 5 minutes since 13 Nov 2010 16:25 UTC.
  - N0R was discontinued 5 May 2021 and replaced by a pseudo composite derived from N0Q.
  - N0Q was discontinued 18 April 2022, and "the N0B product became its source".
  - N0Q grid: 12000×5200, changed to 12200×5400 after 8 Aug 2014.
  - Projection EPSG:4326, PNG with a colormap. The N0Q ramp runs from −32 to 90 dBZ in 0.5 dBZ steps.
  - There is no NODATA value: blocked or out-of-coverage areas appear as black.

  — [IEM NEXRAD composite docs](https://mesonet.agron.iastate.edu/docs/nexrad_composites/)
- **Frame sizes (HTTP Content-Length / listing):**

  | File | Size |
  |---|---|
  | `n0q_202101151220.png` | 2,516,593 B |
  | `n0q_202212231220.png` | "7M" in the listing |
  | `n0q_202401121220.png` | 7,985,722 B |
  | Current `n0q_0.png` (2026-12-10 21:10Z) | 1,775,933 B |
  | Early 2021-01-15 00Z frames | "1M" in the listing |

  — [2021 file](https://mesonet.agron.iastate.edu/archive/data/2021/01/15/GIS/uscomp/n0q_202101151220.png), [2024 file](https://mesonet.agron.iastate.edu/archive/data/2024/01/12/GIS/uscomp/n0q_202401121220.png), [current](https://mesonet.agron.iastate.edu/data/gis/images/4326/USCOMP/)
- **GeoTIFF conversion service:** `https://mesonet.agron.iastate.edu/request/gis/n0r2gtiff.php?dstr=YYYYMMDDHHMI` (UTC). It is documented only for n0r. — [IEM NEXRAD composite docs](https://mesonet.agron.iastate.edu/docs/nexrad_composites/)
- **WMS-T for n0q, checked via GetCapabilities.**
  - Endpoint: `https://mesonet.agron.iastate.edu/cgi-bin/wms/nexrad/n0q-t.cgi?`
  - Layer: `nexrad-n0q-wmst`
  - Time dimension: `2011-02-16/2027-12-31/PT5M`
  - CRS: EPSG:4326, EPSG:3857, EPSG:900913 and EPSG:102100

  The docs page itself lists only the n0r WMS-T (`n0r-t.cgi`, layer `nexrad-n0r-wmst`) and says no tile service is listed. — [n0q-t GetCapabilities](https://mesonet.agron.iastate.edu/cgi-bin/wms/nexrad/n0q-t.cgi?SERVICE=WMS&REQUEST=GetCapabilities), [docs](https://mesonet.agron.iastate.edu/docs/nexrad_composites/)
- **Cropped GetMap test.** A HEAD request for `...n0q-t.cgi?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=nexrad-n0q-wmst&SRS=EPSG:4326&BBOX=-94,38,-66,48&WIDTH=5600&HEIGHT=2000&FORMAT=image/png&TIME=2021-01-15T12:20:00Z` returned `200` with `Content-Type: text/html`, not an image. Either HEAD is not supported or the request produced an error or exception page. Unresolved. — [n0q-t.cgi](https://mesonet.agron.iastate.edu/cgi-bin/wms/nexrad/n0q-t.cgi?SERVICE=WMS&REQUEST=GetCapabilities)
- **Rate limits.** The composite docs page "states no rate limits" and advises careful use because the products are automated. Its nowcast-style processing uses only products received within 15 minutes of runtime. — [docs](https://mesonet.agron.iastate.edu/docs/nexrad_composites/)
- **Throttling observed on the sister server.** `mtarchive.geol.iastate.edu` returned HTTP 429 "Too Many Requests" (nginx/1.20.1) after about 5 quick requests to IEM hosts, and again on a single retry several minutes later. This is an observation from this session, not a documented policy. — [mtarchive](https://mtarchive.geol.iastate.edu/)

### Inferences
- **Two source changes inside the train split.** n0q comes from the original N0Q product through 2022-04-18 and from N0B afterwards. n0r is a pseudo product from 2021-05-05. So the training winters (2020–21, 2021–22, 2022–23) straddle a source change. The 3× jump in PNG size between Jan 2021 (2.5 MB) and Dec 2022/Jan 2024 (7–8 MB) is consistent with that change (higher-resolution or finer-valued input compresses worse), but this is my inference. The change should be checked for a dBZ distribution shift, for example by comparing winter histograms before and after April 2022. A judge may ask.
- **Download budget.** Full-frame sizes of about 1.5–8 MB mean the budget should assume about 5 MB per frame on average, not 4 MB. See section 5.
- **WMS cropping is promising but unproven.** The n0q-t.cgi GetCapabilities advertises EPSG:4326 and 5-minute time steps back to 2011, so a BBOX of −94,38,−66,48 at native 0.005° (WIDTH=5600, HEIGHT=2000) may return only the window. Its output is a rendered colour image (MapServer). The colours would need to be mapped back to dBZ via the n0q palette. Whether the PNG keeps the exact palette indices, or gets resampled or anti-aliased, must be checked on one small GET (after G0, saved to `D:\claude\scratch`).
- **IEM throttles.** Fetches to IEM hosts should be serial with a pause of at least 1–2 s and should back off on 429.

### Gaps
- **Cropped n0q output.** I could not verify that a WMS-T GetMap returns a valid cropped n0q image, or whether its colours are exact palette indices.
- **IEM "RIDGE" archive / tile cache.** I found no documented IEM radar tile cache or "ridge" archive for n0q composites. The docs page says it lists none. I did not search the IEM tile-cache URL space (`/cache/tile.py/...`), which remains UNVERIFIED.
- **Etiquette numbers.** No IEM-wide documented request rate or etiquette figure was found.
- **n0q GeoTIFF service.** Whether an n0q equivalent of `n0r2gtiff.php`, or a `raster2netcdf` endpoint, exists is UNVERIFIED.

## 2. MRMS on AWS (noaa-mrms-pds): key layout, products, cadence, retention, size, reading

### Takeaway
`s3://noaa-mrms-pds` (us-east-1, anonymous HTTPS works) holds about 2-minute CONUS MRMS GRIB2.gz files from **2020-10-14** to today, with no missing day folders found in the ranges listed. That covers every winter from 2020–21 on. The products needed are all present: MergedReflectivityQCComposite, ReflectivityAtLowestAltitude, MergedReflectivityAtLowestAltitude, PrecipFlag and SeamlessHSR. QC composite files are about 0.8–2.7 MB each (about 720 per day), and new files appear about 40–85 s after their timestamp.

### Cited Findings
- **Registry details.**
  - Bucket ARN `arn:aws:s3:::noaa-mrms-pds`, region `us-east-1`.
  - "Data is delivered in real-time with a 2-minute update cycle."
  - New-object SNS topic: `arn:aws:sns:us-east-1:123901341784:NewMRMSObject` (Lambda/SQS only).
  - Managed by NOAA (NODD). License: open use, with attribution requested.
  - No retention statement is given.

  — [AWS Registry: NOAA MRMS](https://registry.opendata.aws/noaa-mrms-pds/)
- **Top-level prefixes, checked by listing:** `ALASKA/ ANC/ CARIB/ CONUS/ CONUS_5KM/ ConvectProb/ GUAM/ HAWAII/ ProbSevere/ unsupported/`. — [bucket listing](https://noaa-mrms-pds.s3.amazonaws.com/?list-type=2&delimiter=/)
- **Relevant CONUS products, checked.**
  - `MergedReflectivityQCComposite_00.50/`, `MergedReflectivityComposite_00.50/`, `ReflectivityAtLowestAltitude_00.50/`, `MergedReflectivityAtLowestAltitude_00.50/`
  - `LowLevelCompositeReflectivity_00.50/`, `LayerCompositeReflectivity_Low_00.50/`
  - `PrecipFlag_00.00/`, `SeamlessHSR_00.00/`, `SeamlessHSRHeight_00.00/`
  - `Reflectivity_-10C_00.50/` (and the 0C, −5C, −15C, −20C versions)
  - `LightningProbabilityNext30minGrid_scale_1/`, `LightningProbabilityNext60minGrid_scale_1/`
  - `MergedReflectivityQC_XX.XX/` 3-D levels from 00.50 to 19.00 km

  — [CONUS listing](https://noaa-mrms-pds.s3.amazonaws.com/?list-type=2&prefix=CONUS/&delimiter=/&max-keys=1000)
- **Key pattern, checked.** `CONUS/<Product>_<level>/<YYYYMMDD>/MRMS_<Product>_<level>_<YYYYMMDD>-<HHMMSS>.grib2.gz`. Example: `CONUS/MergedReflectivityQCComposite_00.50/20210115/MRMS_MergedReflectivityQCComposite_00.50_20210115-122035.grib2.gz`. The seconds are irregular (…120033, 120235, 120437, 122035…), so code must list the day prefix and pick the nearest file at or before the target time. Do not construct names. — [day listing](https://noaa-mrms-pds.s3.amazonaws.com/?list-type=2&prefix=CONUS/MergedReflectivityQCComposite_00.50/20210115/MRMS_MergedReflectivityQCComposite_00.50_20210115-12&max-keys=40)
- **Date range, checked.** The first date folder is `20201014` for all five products listed above, and the last is `20261210` (today). The first 1,000 date folders of MergedReflectivityQCComposite run from 20201014 to 20230710, which matches the 999-day span with no gap. The 2021-01-15 objects carry LastModified `2023-03-08T09:43:58Z`, so they were backfilled in March 2023. — [listing](https://noaa-mrms-pds.s3.amazonaws.com/?list-type=2&prefix=CONUS/MergedReflectivityQCComposite_00.50/&delimiter=/&max-keys=1000)
- **Files per day and mean size, MergedReflectivityQCComposite (checked via S3 `<Size>`):**

  | Date | Files | Mean size |
  |---|---|---|
  | 2020-12-01 | 723 | 1.45 MB |
  | 2021-01-15 | 720 | 1.58 MB |
  | 2022-02-15 | 720 | 0.82 MB |
  | 2022-12-23 | 720 | 2.65 MB |
  | 2024-01-12 | 720 | 2.16 MB |
  | 2025-01-20 | 720 | 1.23 MB |

  — [S3 listing endpoint](https://noaa-mrms-pds.s3.amazonaws.com/)
- **Other products on 2024-01-12 (720 files each):**

  | Product | Mean size |
  |---|---|
  | ReflectivityAtLowestAltitude | 1.68 MB |
  | PrecipFlag | 0.23 MB |
  | SeamlessHSR | 1.98 MB |

  — [S3 listing endpoint](https://noaa-mrms-pds.s3.amazonaws.com/)
- **Real-time latency, checked at 21:12 UTC on 2026-12-10.**
  - QC composite: `..._20261210-211038.grib2.gz` had LastModified 21:11:20Z (+42 s); `-210837` had 21:09:19Z (+42 s); `-210237` had 21:03:23Z (+46 s).
  - ReflectivityAtLowestAltitude `-211038` had 21:12:03Z (+85 s).

  — [listing](https://noaa-mrms-pds.s3.amazonaws.com/?list-type=2&prefix=CONUS/MergedReflectivityQCComposite_00.50/20261210/MRMS_MergedReflectivityQCComposite_00.50_20261210-21&max-keys=60)
- **GRIB2 identifiers (MRMS v12.2 tables).** MergedReflectivityQCComposite is discipline 209 / cat 10 / param 0 (dBZ, missing −99, no coverage −999, 2-min). The others:

  | Product | Discipline / cat / param |
  |---|---|
  | ReflectivityAtLowestAltitude | 209/3/57 |
  | MergedReflectivityAtLowestAltitude | 209/3/58 |
  | PrecipFlag | 209/6/0 (missing −1, no coverage −3) |
  | SeamlessHSR | 209/8/8 |

  PrecipFlag codes: 0 none, 1 warm stratiform rain, **3 snow**, 6 convection, 7 hail, 10 cool stratiform rain, 91 tropical stratiform, 96 tropical convective. The user tables have moved to GitHub `NOAA-National-Severe-Storms-Laboratory/mrms-support`. — [NSSL Operational MRMS GRIB2 Tables](https://nssl.noaa.gov/projects/mrms/operational/tables.php)
- **Secondary references.** METplus lists the composite as 0.01°, about 2-min, GRIB2. Its web source is `https://mrms.ncep.noaa.gov/data/`, which keeps only a "1 day archive". NOAA HPSS holds data "from 2019 onward". — [METplus MRMS dataset page](https://metplus.readthedocs.io/en/latest/_sources/Verification_Datasets/datasets/mrms_composite_reflectivity.rst.txt). A METplus MRMS GRIB2 table maps `209 10 0` to MergedReflectivityQCComposite. — [METplus grib2_mrms.txt](https://dtcenter.ucar.edu/dfiles/code/METplus/METplus_Data/v6.1/met_test/data/table_files/grib2_mrms.txt)

### Inferences
- **AWS MRMS covers the full design.** It spans train (2020–21 to 2022–23), calibration (2023–24), G2 (2024–25), the held-out 2025–26 winter and live 2026–27, all from one consistent product. That avoids IEM n0q's April-2022 source switch, but MRMS has its own version upgrades. Retention is not stated, but objects from 2020 are still present six years on.
- **MRMS wins on size and speed.** At about 1.6 MB per gzipped CONUS frame, MRMS needs about 3× fewer bytes than the full IEM n0q PNG. S3 has no documented per-client throttle, unlike IEM. The listing call costs one extra request per product-day (720 keys fit in one ListObjectsV2 page of 1,000).
- **Reading MRMS in Python.**
  - Decompress `.gz` in memory with `gzip`, write to a temp file in `D:\claude\scratch`, then use `xarray.open_dataset(path, engine="cfgrib")` or `eccodes` directly. The project venv already has cfgrib 0.9.15.1, eccodes 2.50.1 and xarray.
  - Discipline 209 is a local table, so cfgrib/eccodes will likely label the variable `unknown` (paramId 0). The values are still decoded correctly; select by file, not by name. Mask −99 and −999 to NaN.
  - The full CONUS float32 grid is about 98 MB in memory, assuming 7000×3500 (UNVERIFIED, see Gaps). That is fine one frame at a time, but crop immediately and `del` the full array given under 1 GB free RAM.
  - The gunzip and temp-file steps add CPU and disk I/O per frame. These behaviours are UNVERIFIED in this session, because no MRMS sample was downloaded.
- **PrecipFlag = 3 (snow)** at the station pixel is a direct snow/no-snow observation feature at about 0.2 MB per frame. It is cheap to add.

### Gaps
- **Grid definition.** The exact MRMS CONUS grid was not found on the NSSL tables page. From general knowledge it is 7000×3500, 0.01°, cell centres 54.995N→20.005N and 129.995W→60.005W, but this is UNVERIFIED. Confirm from the GRIB header of one file (section 3) after G0, or from the NSSL `mrms-support` GitHub repo.
- **cfgrib/eccodes behaviour.** How cfgrib/eccodes names discipline-209 variables, and whether a custom `ECCODES_DEFINITION_PATH` is needed, is UNVERIFIED. No primary documentation was found.
- **Iowa State mtarchive MRMS.** Every request to `mtarchive.geol.iastate.edu` returned HTTP 429, so its layout and its MRMS reflectivity coverage are UNVERIFIED. The path pattern `https://mtarchive.geol.iastate.edu/YYYY/MM/DD/mrms/ncep/<Product>/` comes from memory, not this session. One search result cited mtarchive only for MRMS 6-h QPE. It is not needed anyway, since AWS covers 2020-10-14 onward.
- **Sample coverage.** File counts were checked only on sample days. A full per-day completeness check over the 284 sampled days should be part of the download script, logging any missing hour.

## 3. Real-time access for an hourly GitHub Actions job

### Takeaway
Both sources are fast enough for an hourly job issuing at HH:20. The IEM n0q frame for HH:20 is on disk about 1.5–2 minutes **before** its nominal time, and the MRMS composite appears on AWS about 40–50 s after its timestamp. MRMS on S3 is the more robust choice for automation, with no throttling and no auth. IEM is a fine fallback but throttles.

### Cited Findings
- **IEM current n0q, checked at 21:10:28 UTC.** `n0q_0.json` held `{"product":"N0Q","valid":"2026-12-10T21:10:00Z","processing_time_secs":113,"radar_quorum":"142/147"}`. `n0q_0.png` had Last-Modified 21:08:44 GMT (1,775,933 B). The current folder also offers `n0q_N.png/.tif/.tif.Z/.wld/.json` for N = 0…9. — [IEM current USCOMP](https://mesonet.agron.iastate.edu/data/gis/images/4326/USCOMP/)
- **Archive files carry the same pattern.** `n0q_202101151220.png` had Last-Modified 12:18:47 GMT, and `n0q_202401121220.png` had 12:18:26 GMT. — [IEM archive](https://mesonet.agron.iastate.edu/archive/data/2024/01/12/GIS/uscomp/)
- **IEM docs:** only products received within 15 minutes of runtime are used. — [docs](https://mesonet.agron.iastate.edu/docs/nexrad_composites/)
- **MRMS AWS latency:** about 42–46 s for MergedReflectivityQCComposite and about 85 s for ReflectivityAtLowestAltitude (see section 2). The SNS topic `NewMRMSObject` exists for push notification, Lambda/SQS only. — [AWS Registry](https://registry.opendata.aws/noaa-mrms-pds/)

### Inferences
- **What the IEM "valid" time means.** The IEM composite labelled HH:20 is built from radar volumes received before about HH:18, with processing taking about 113 s. Its "valid" time is therefore a nominal stamp slightly later than the data, which is harmless for causal features. For the history (2020–2025) it means the HH:20 n0q frame is legitimately "available at issue time HH:20".
- **MRMS at issue time.** The latest file at or before HH:20:00 is typically stamped HH:18:xx–HH:20:xx and is published by about HH:21. A job that runs at HH:22 or later can always fetch it. GitHub Actions cron often starts several minutes late, which works in our favour here.
- **Choose one source for training and live.** If the model is trained on MRMS, the live job must also use MRMS (and likewise for IEM). This keeps a feature from changing source between training and the live season.

### Gaps
- **Latency spread.** Latency was measured only once, for a few files. The distribution, including outages and delayed radars, is unknown.
- **GitHub Actions behaviour.** Behaviour on GitHub Actions runners, such as egress speed and IEM throttling of shared cloud IPs, was not tested.

## 4. Lightning (GLM) and GOES ABI band 13: availability and size

### Takeaway
Both are on AWS and free, but not cheap in bytes. GLM L2 LCFA is 180 files per hour at 0.26–0.36 MB each (47–66 MB/h, full field of view). ABI CONUS band 13 (CMIPC C13) is about 4.5 MB per 5-minute scene. GOES-East switched from GOES-16 to GOES-19 in April 2025, so code must switch buckets.

### Cited Findings
- **Products in both buckets, checked by listing.** Both `noaa-goes16` and `noaa-goes19` contain `GLM-L2-LCFA/`, `ABI-L2-CMIPC/`, `ABI-L2-MCMIPC/`, `ABI-L2-ACMC/` (clear-sky mask) and `ABI-L2-ACHAC/` (cloud-top height). — [goes16 listing](https://noaa-goes16.s3.amazonaws.com/?list-type=2&delimiter=/), [goes19 listing](https://noaa-goes19.s3.amazonaws.com/?list-type=2&delimiter=/)
- **GLM key pattern.** `GLM-L2-LCFA/YYYY/DDD/HH/OR_GLM-L2-LCFA_G16_sYYYYDDDHHMMSSS_e..._c....nc`, with 20-s files (180 per hour). Sizes:

  | Satellite and hour | Mean file size | Per hour |
  |---|---|---|
  | G16, 2021-01-15 12Z | 261 KB | 47.0 MB/h |
  | G19, 2026-12-10 20Z | 364 KB | 65.5 MB/h |

  — [goes16 GLM listing](https://noaa-goes16.s3.amazonaws.com/?list-type=2&prefix=GLM-L2-LCFA/2021/015/12/&max-keys=200), [goes19 GLM listing](https://noaa-goes19.s3.amazonaws.com/?list-type=2&prefix=GLM-L2-LCFA/2026/344/20/&max-keys=200)
- **Bucket switch.** The last GOES-16 GLM day folder in 2025 is `2025/097` (7 April 2025). GOES-19 GLM has year folders 2025 and 2026. — [goes16 GLM 2025](https://noaa-goes16.s3.amazonaws.com/?list-type=2&prefix=GLM-L2-LCFA/2025/&delimiter=/&max-keys=400), [goes19 GLM](https://noaa-goes19.s3.amazonaws.com/?list-type=2&prefix=GLM-L2-LCFA/&delimiter=/)
- **ABI band 13.** `ABI-L2-CMIPC/2021/015/12/OR_ABI-L2-CMIPC-M6C13_G16_s20210151201158_...nc` is 4,492,845 B. Scenes come every 5 minutes (s…1201, 1206, 1211). — [goes16 CMIPC listing](https://noaa-goes16.s3.amazonaws.com/?list-type=2&prefix=ABI-L2-CMIPC/2021/015/12/OR_ABI-L2-CMIPC-M6C13&max-keys=50)
- **NLDN is not public.** This is the task premise, and I did not re-verify it.

### Inferences
- **GLM cost.** One 10-minute lightning count before each issue time needs 30 files × about 0.3 MB ≈ 9 MB per hour-sample, or about 61 GB for 284 days × 24 h. A full hour of GLM would be about 375 GB. Snow squalls rarely produce lightning, so GLM is likely low value per byte. Treat it as optional and last.
- **ABI band 13 cost.** One CMIPC C13 scene per issue hour ≈ 284 × 24 × 4.5 MB ≈ 31 GB. Three scenes per hour ≈ 92 GB. Cold cloud tops and band 13 brightness-temperature trends are plausible squall-trigger features, but this is the more expensive option. Consider ACMC or ACHAC instead (sizes not checked).
- **GOES-16 to GOES-19 boundary.** The switch on about 2025-04-07 falls between the G2 winter (2024–25) and the holdout (2025–26). Holdout and live features would come from a different satellite than training, a source-shift risk to note.

### Gaps
- **Not checked:**
  - GOES-19 GLM first available date (exact day in 2025);
  - ACMC and ACHAC sizes;
  - whether a gridded GLM product (e.g. GLM-L3 / "FED") is on AWS.
- **ABI grid crop.** The ABI fixed-grid geostationary projection needs reprojection or a lookup from lat/lon to pixel. I did not check how the crop works.

## 5. Download size and time for ~284 days × 24 h × 3 frames, cropped to −94…−66 lon, 38…48 lat

### Takeaway
That is 20,448 frames. With full CONUS frames from IEM n0q (no reliable crop) the total is about 80–100 GB and, with polite pacing, about 10–20 h of serial downloading. MRMS QC composite from AWS is about 33 GB and a few hours. Either way, keep only the crop or the station features, not the raw frames. A uint8 crop is 11.2 MB uncompressed per frame (about 229 GB for all frames), so store compressed crops or per-station features.

### Cited Findings
- Frame sizes used are from section 1 (IEM n0q: 1.8–8.0 MB measured) and section 2 (MRMS QC composite: 0.82–2.65 MB daily means measured). — [IEM archive](https://mesonet.agron.iastate.edu/archive/data/2024/01/12/GIS/uscomp/), [AWS MRMS](https://noaa-mrms-pds.s3.amazonaws.com/)
- IEM n0q grid is 0.005°, and the MRMS composite is 0.01°. — [IEM docs](https://mesonet.agron.iastate.edu/docs/nexrad_composites/), [METplus MRMS page](https://metplus.readthedocs.io/en/latest/_sources/Verification_Datasets/datasets/mrms_composite_reflectivity.rst.txt)

### Inferences
These are my arithmetic, using the measured sizes above.
- **Frame count.** 284 × 24 × 3 = **20,448 frames** per product.
- **IEM n0q, full frames.** At about 4–5 MB average (range 1.8–8 MB) the total is **≈ 80–100 GB** transferred. With IEM's throttling, assume about 1 file per 2–3 s including a pause. That gives **≈ 11–17 h**, done in resumable chunks (for example one winter per session). At 1 MB/s effective it would be about 23–28 h.
  - The crop is 5600 × 2000 px = 11.2 M uint8 = 11.2 MB per frame raw, or about 229 GB uncompressed for all frames. Winter echo is sparse, so compressed `.npz` or `.png` crops would plausibly be about 0.3–1 MB (6–20 GB). Better still, save only per-station features (e.g. max/mean dBZ in 5/10/25 km radii plus motion), which is a few MB in total.
  - If WMS-T crop works, transfer would fall to perhaps 1–3 MB per frame, but this is UNVERIFIED.
- **MRMS MergedReflectivityQCComposite (AWS).** At about 1.6 MB average the total is **≈ 33 GB** (range 17–54 GB). S3 often gives 10–50 MB/s on a home link, so about 1–2 h of transfer. CPU for gunzip and GRIB decode is perhaps 0.5–1 s per frame on a Ryzen 5, about 3–6 h in total (UNVERIFIED estimate).
  - Each product-day also needs one ListObjectsV2 call (284 per product).
  - The cropped grid is 2800 × 1000 = 2.8 M cells.
  - Adding PrecipFlag is about 0.23 MB × 20,448 ≈ 4.7 GB. Adding ReflectivityAtLowestAltitude is about 34 GB.
- **Use 2- or 10-minute frame spacing for motion.** MRMS's 2-min cadence allows frames at HH:00/HH:10/HH:20 (nearest file at or before each), or tighter (HH:16/HH:18/HH:20) for motion estimates. IEM is limited to 5-minute multiples.
- **Disk.** Both plans fit within about 550 GB free even if the raw files are kept temporarily. Deleting raw files after feature extraction keeps the footprint under about 20 GB.
- **Live season.** For 2026–27, 3 MRMS frames per hour is about 5 MB/h (about 120 MB/day). That is trivial for GitHub Actions.

### Gaps
- **Speeds and decode time.** Actual download throughput from IEM and S3 on Connor's connection, and per-frame decode time on his CPU, were not measured. A one-day pilot (after G0, run by Connor) would pin these down.
- **Holdout winter.** The per-frame size distribution for the holdout winter was deliberately not sampled (sealed-data rule). Estimates assume it is similar to other winters.
