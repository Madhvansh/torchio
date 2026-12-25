# TorchIO: all 59 open pull requests, tested

State of 23 December 2026: `main` at `9b1be95`, `v1` at `2df37b0`. Updated on 24 December: SID-6921 has made the suggested changes to 1549 and 1518, so both are ready now. They keep their places in the second table. They also opened 1580, which repairs the first of the five faults below and is ready too (step 30). Updated on 26 December: 1566 has been changed too and is ready now, 1582 is new (step 31), and 1551 should stay open a little longer, see the duplicates. Claude, an AI assistant, ran the tests, wrote the comparison scripts and drafted this page.

## In short

- **32 can be merged now:** 21 for version 2, 10 security updates of `uv.lock`, and one text change for version 1. Merged together, the 31 for version 2 pass [1,752 tests on Python 3.10 and 3.14, format, lint, types and docs](https://github.com/Madhvansh/torchio/actions/runs/51840537280/job/160270069621). On Windows, 27 of them [passed together](https://github.com/Madhvansh/torchio/actions/runs/51374514446/job/158727917383) before 1549, 1518 and 1566 were updated and 1580 was opened.
- **13 need a small change first.** Most changes are a few lines. All were tested, except the reformatting that 1519 needs.
- **6 are duplicates.** The tests show which one to keep, and aarav-agarwal331 has run them again with the same result.
- **8 should wait:** one would break `Flip`, four are fepegar's own redesign, one is an old draft, and two depend on a decision about Python 3.10.
- **`main` is healthy.** All its 1,480 tests pass or are skipped on purpose, on [Linux](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635814241) and [Windows](https://github.com/Madhvansh/torchio/actions/runs/51357564348/job/158669087438). Its red mark on GitHub comes from macOS jobs that never get a machine.
- **Five faults on `main` had no pull request and no issue.** The worst, `Resample` puts the second image of a subject in the wrong place without an error, now has one that is ready: [1580](https://github.com/TorchIO-project/torchio/pull/1580).

## How to read the links

- **tests:** the pull request is merged into `main` (or `v1`) and the full test suite runs. Then its new tests run without its fix, to see that they fail.
- **comparison:** a small script runs on `main` and on the pull request. For anything that moves voxels the reference is SimpleITK or NiBabel.
- You must be signed in to GitHub to see the output, and GitHub deletes it in late March 2027. A green tick only says that the script ran to its end. The result is in the output.
- [Scripts](https://github.com/Madhvansh/torchio/tree/triage/probes/cases), [suggested changes](https://github.com/Madhvansh/torchio/tree/triage/probes/patches), [conflicts solved by hand](https://github.com/Madhvansh/torchio/tree/triage/probes/resolved) and the workflows are on one branch of a fork, so everything can be run again.

"Ready" means: the tests pass, the new behavior was checked, and no fault is known that `main` does not have.

## Ready to merge, in this order

| Step | Pull request | What it does | What the tests show | Runs |
|---|---|---|---|---|
| 1 | [1527](https://github.com/TorchIO-project/torchio/pull/1527)<br>SID-6921 | `include` and `exclude` work in nine more transforms | `main` changes images that were left out in 8 of 34 transforms; with this in none. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635820850), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389583) |
| 2 | [1522](https://github.com/TorchIO-project/torchio/pull/1522)<br>raashish1601 | `Reorient` turns each image from its own orientation | Equals NiBabel for images stored as RAS, LPI and SRA. A batch whose subjects have different orientations still comes out wrong, as on `main`. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635819249), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390211), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389619) |
| 3 | [1541](https://github.com/TorchIO-project/torchio/pull/1541)<br>SID-6921 | `Crop` can remove a whole axis | Cropping all 10 voxels from the end leaves 0; on `main` it leaves 10. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635822894), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389607) |
| 4 | [1571](https://github.com/TorchIO-project/torchio/pull/1571)<br>arun-khatua | Fill value `minimum`, `mean` or `otsu` per subject in a batch | Right for all three. Since 24 December it has a normal test, and all 12 of its cases [fail without the fix](https://github.com/Madhvansh/torchio/actions/runs/51840790798/job/160270910797). Closes issue 1570. Also tested by KassaSana. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635828825), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389448) |
| 5 | [1520](https://github.com/TorchIO-project/torchio/pull/1520)<br>raashish1601 | `Resize` writes the affine that fits the resampled data | Equals SimpleITK; `main` is off by up to one voxel. Label maps differ from SimpleITK only where a position lies exactly between two voxels. **Results change.** Conflict with 1527 in `tests/test_resize.py`: keep both tests. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635827398), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390713) |
| 6 | [1525](https://github.com/TorchIO-project/torchio/pull/1525)<br>j45856021-dev | Points and boxes: right world coordinates for every storage orientation | Right for five orientations; `main` only for images stored as RAS. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635819490), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390019) |
| 7 | [1559](https://github.com/TorchIO-project/torchio/pull/1559)<br>SID-6921 | `SequentialLabels` numbers each subject of a batch by its own labels | Right, and can be undone after `unbatch()`. Conflict with 1527 in one loop: keep both changes. Also tested by KassaSana. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635827194), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389801) |
| 8 | [1563](https://github.com/TorchIO-project/torchio/pull/1563)<br>chenyangsu | `Mask` uses each subject's own mask in a batch | Right in all four forms tested; `main` uses the first subject's mask. Also tested by KassaSana. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635828005), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732404501) |
| 9 | [1572](https://github.com/TorchIO-project/torchio/pull/1572)<br>SID-6921 | `LabelsToImage` finds mean and std by label value | As in version 1. A label without a range now raises an error. Closes issue 1569. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635829188), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389801) |
| 10 | [1574](https://github.com/TorchIO-project/torchio/pull/1574)<br>SID-6921 | `LabelsToImage` looks for labels in every subject of a batch | Right. On `main` a label that only the second subject has stays 0. Closes issue 1573. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635829591), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389801) |
| 11 | [1577](https://github.com/TorchIO-project/torchio/pull/1577)<br>KassaSana | `Blur` with shared parameters uses each image's own voxel size | Right with `per_instance=False`; `main` uses the first subject's voxel size. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635830144), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732404501) |
| 12 | [1523](https://github.com/TorchIO-project/torchio/pull/1523)<br>anthonymerx | Hann window: patches are divided by their summed weights | On `main` 11,449 to 20,872 of 21,840 voxels come back wrong; with this none. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635818688), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390114) |
| 13 | [1524](https://github.com/TorchIO-project/torchio/pull/1524)<br>anthonymerx | Weighted and label patch samplers reach the last position with even patch sizes | On `main` the last position is never drawn, and a patch as large as the axis can't be drawn at all. With this, all positions are possible. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635818863), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390114) |
| 14 | [1507](https://github.com/TorchIO-project/torchio/pull/1507)<br>azrabano23 | `Motion` rotates and shifts as `Affine` does | Same positions as `Affine` in six cases; `main` up to 4.3 voxels off. The border is still darkened, as on `main`; 1566 does not reach it. **Results change**, also for `Motion()` without arguments. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635818546), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389662), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51377539170/job/158738493197) |
| 15 | [1557](https://github.com/TorchIO-project/torchio/pull/1557)<br>2260012471-eng | Histogram landmarks can be computed with several threads | Same landmarks. Twelve images: 1.7 s as before, 0.6 s with four threads. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635826036), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389484) |
| 16 | [1497](https://github.com/TorchIO-project/torchio/pull/1497)<br>laurapiro17 | Docs: how to pass distributions as parameters | The snippets run. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635816565) |
| 17 | [1561](https://github.com/TorchIO-project/torchio/pull/1561)<br>tgolob | Docs: README links | All new links open; two of today's links are dead. Closes issue 1560. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635826473) |

**Step 18, or at any time, security updates:** [1539](https://github.com/TorchIO-project/torchio/pull/1539) aiohttp 3.14.4, [1542](https://github.com/TorchIO-project/torchio/pull/1542) virtualenv 21.14.13, [1543](https://github.com/TorchIO-project/torchio/pull/1543) nbconvert 7.17.2, [1546](https://github.com/TorchIO-project/torchio/pull/1546) setuptools 84.1.0, [1548](https://github.com/TorchIO-project/torchio/pull/1548) pyasn1 0.6.5, [1550](https://github.com/TorchIO-project/torchio/pull/1550) oauthlib 4.0.1, [1553](https://github.com/TorchIO-project/torchio/pull/1553) pyjwt 2.15.1, [1554](https://github.com/TorchIO-project/torchio/pull/1554) uv 0.13.8, [1555](https://github.com/TorchIO-project/torchio/pull/1555) opentelemetry-api 1.45.2, [1556](https://github.com/TorchIO-project/torchio/pull/1556) certifi 2026.10.23. All ten change only `uv.lock`. They protect developers and the test servers, not people who install TorchIO. [Tested together](https://github.com/Madhvansh/torchio/actions/runs/51360336901/job/158678727224).

**Version 1:** [1558](https://github.com/TorchIO-project/torchio/pull/1558) (supermax01) explains how `ZNormalization` treats a region given as bounds. The text matches what the code does. Closes issue 528. Runs: [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635826941), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732391051).

## Ready after a small change

| Step | Pull request | What it does | What the tests show | Change | Runs |
|---|---|---|---|---|---|
| 19 | [1512](https://github.com/TorchIO-project/torchio/pull/1512)<br>eminesu | `Normalize` uses a single `in_min` or `in_max` | Right in all eight forms tested; `main` ignores the bound in all eight. **But** a patch that lies entirely below `in_min`, such as air, becomes white instead of black. Closes issue 1509. | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1512.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635818234), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389894), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389387), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51375784341/job/158732376310) |
| 20 | [1536](https://github.com/TorchIO-project/torchio/pull/1536)<br>warrensmith-omega | `Spatial` applies affine and elastic parts in the order asked for | Reads the same positions as SimpleITK in both orders; `main` is up to 12 voxels off. **But** a single slice that also moves across its plane is bent by the wrong control points. | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1536.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635820647), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389744), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390099), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51374514446/job/158727917436) |
| 21 | [1566](https://github.com/TorchIO-project/torchio/pull/1566)<br>Encore408 | Linear interpolation no longer darkens the border | **Ready since 24 December.** Images equal SimpleITK in twelve cases, a single slice and its mask stay together, and `ElasticDeformation` with free borders no longer empties a slice. **Results change.** Conflict with 1582: [merged file](https://github.com/Madhvansh/torchio/blob/triage/probes/resolved/1571%2B1582p%2B1566/1566/src/torchio/transforms/spatial/spatial.py#L1526-L1542). Closes issue 1565. | [done](https://github.com/TorchIO-project/torchio/pull/1566/commits/b4269a7fbfd57d96695386889c16b683465511bc), with tests | [tests](https://github.com/Madhvansh/torchio/actions/runs/51839974651/job/160268294571), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51839974634/job/160268299940), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51839974634/job/160268299909), [comparison 3](https://github.com/Madhvansh/torchio/actions/runs/51839974634/job/160268299984), [new tests before and after](https://github.com/Madhvansh/torchio/actions/runs/51840790798/job/160270910797) |
| 22 | [1529](https://github.com/TorchIO-project/torchio/pull/1529)<br>jdotc1 | A failed HTTPS download is no longer repeated over plain HTTP | `main` accepts whatever the HTTP server sends. All five dataset servers answer on HTTPS. **But** a download that breaks off leaves half a file, and the next call takes it for complete. Closes issue 1528. | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1529.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635820973), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389443), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389686), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51374514446/job/158727917472) |
| 23 | [1538](https://github.com/TorchIO-project/torchio/pull/1538)<br>mottopanikeiku | Undoing `OneHot` on a label map with background only | `main` gives back ones instead of zeros; this is right. **But** a one-channel prediction that was never encoded is now set to zero (the recipe in `docs/how-to/tta.md`). | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1538.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635823421), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390909), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51374514446/job/158727917445) |
| 24 | [1562](https://github.com/TorchIO-project/torchio/pull/1562)<br>DocteurWu | Docs: how to write a transform | The snippets run. **But** the random example stores the values of all subjects in each history, and does nothing to integer images. 1504 adds a page at the same place. Closes issue 276. | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1562.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635827379), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389622), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51374514446/job/158727917618) |
| 25 | [1549](https://github.com/TorchIO-project/torchio/pull/1549)<br>SID-6921 | In a batch, `CropOrPad` and `EnsureShapeMultiple` use the size of the image that `include` selects | **Ready since 24 December.** Right, also when `include` matches no image. That used to raise `StopIteration`, which ends a `DataLoader` epoch without an error: 4 of 10 subjects arrived. Now all 10 do. | [done](https://github.com/TorchIO-project/torchio/pull/1549/commits/d01bb8b70d9300fdfceed2bbc3fc4d160698d779), with tests | [tests](https://github.com/Madhvansh/torchio/actions/runs/51502913550/job/159165648980), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51499575387/job/159154695538), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51499575387/job/159154695582), [new tests before and after](https://github.com/Madhvansh/torchio/actions/runs/51499575387/job/159154695539) |
| 26 | [1564](https://github.com/TorchIO-project/torchio/pull/1564)<br>harshil-sri | Cubic interpolation uses the fill value | Works. **But** it fills one layer too many when a voxel lies exactly half a voxel outside: one line needs `>=` instead of `>`. Near the border cubic values still differ from SimpleITK by up to 79 of 900. | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1564.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635828207), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51377118438/job/158737041098), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51357564348/job/158669087337) |
| 27 | [1518](https://github.com/TorchIO-project/torchio/pull/1518)<br>SID-6921 | `Normalize` and `Standardize` compute statistics per subject in a batch | **Ready since 24 December.** Right in all eight forms; on `main` seven of eight are wrong for the second and third subject. A masking function now always gets one image, a history saved as JSON can be undone, and the type check passes. Conflict with 1512: keep both. Closes issue 1517. | [done](https://github.com/TorchIO-project/torchio/pull/1518/commits/f6058d981612be2147d98af375a4e023b4b5f8ae), with tests | [tests](https://github.com/Madhvansh/torchio/actions/runs/51502913550/job/159165648911), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51499575387/job/159154695531), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51499575387/job/159154695545), [new tests before and after](https://github.com/Madhvansh/torchio/actions/runs/51499575387/job/159154695539) |
| 28 | [1568](https://github.com/TorchIO-project/torchio/pull/1568)<br>onepunchmed | A reversed range is refused when the transform is made | Right, but fails the type check (one error). | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1568.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635827999), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390226), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51357564348/job/158669087303) |
| 29 | [1485](https://github.com/TorchIO-project/torchio/pull/1485)<br>niravpatidar37 | `Motion` picks a random axis | Works. **But** one-slice images raise an error in 6 to 12 of 30 calls, because an axis with one slice can be picked. Also fails the type check (two errors). Conflict with 1507 in `tests/test_motion.py`: keep both. Closes issue 81. | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1485.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635816690), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389662), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389689), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51374514446/job/158727917857) |
| 30 | [1580](https://github.com/TorchIO-project/torchio/pull/1580)<br>SID-6921 | `Resample` uses the position and voxel size of each image | **Ready since 24 December.** The second image equals SimpleITK; on `main` more than 99% of its values are off. Also right after `LabelsToImage` in the same `Compose`. No conflict with the other steps that change this file (4, 20, 21 and 26). Closes issue 1579. | [done](https://github.com/TorchIO-project/torchio/pull/1580/commits/99e95340ff9230a55edfa0605f77d93632409549), with tests | [tests](https://github.com/Madhvansh/torchio/actions/runs/51502913550/job/159165649088), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51502913542/job/159165693016) |
| 31 | [1582](https://github.com/TorchIO-project/torchio/pull/1582)<br>SID-6921 | Undoing `Resample` puts each image back on its own grid, also in a batch | In a batch each subject equals the same subject alone, and all images go back to their own grid; on `main` the values differ and only 1 of 6 images goes back. It contains 1580. **But** the type check fails. Conflict with 1566: [merged file](https://github.com/Madhvansh/torchio/blob/triage/probes/resolved/1571%2B1582p%2B1566/1566/src/torchio/transforms/spatial/spatial.py#L1526-L1542). Closes issues 1581 and 1583. Also tested by KassaSana. | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1582.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51839614769/job/160267151780), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51838928220/job/160264986094), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51838635101/job/160264018791), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51840096044/job/160268699305), [with 1571 and 1566](https://github.com/Madhvansh/torchio/actions/runs/51840537280/job/160270069702), [new tests before and after](https://github.com/Madhvansh/torchio/actions/runs/51840790798/job/160270910797) |

With these changes, steps 1 to 29 pass [together](https://github.com/Madhvansh/torchio/actions/runs/51375784341/job/158732376254): 1,756 tests, none fail, also [on Windows](https://github.com/Madhvansh/torchio/actions/runs/51375784341/job/158732376255). The changes have no tests of their own yet, except for 1549, 1518 and 1566. The comparison scripts show each fault, and that it is gone.

Four more, outside that order:

| Pull request | What it does | What the tests show | Change | Runs |
|---|---|---|---|---|
| [1445](https://github.com/TorchIO-project/torchio/pull/1445)<br>fepegar | Version 1: `new_like()` for custom image classes | Custom classes with this method work in `Crop` and `CropOrPad`. **But** `image['path']` and `image['stem']` are empty after a copy or a crop, and a class with a required argument of its own can no longer be copied. Closes issue 1391. | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1445.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635816915), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390476), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390561), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51374514446/job/158727917433) |
| [1505](https://github.com/TorchIO-project/torchio/pull/1505)<br>dependabot | Dependabot's quarterly update (docs workflow, `typing-extensions`) | `uv.lock` was not updated, so no test can start. After `uv lock` everything passes. |  | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635818453), [after uv lock](https://github.com/Madhvansh/torchio/actions/runs/51357564348/job/158669087268) |
| [1519](https://github.com/TorchIO-project/torchio/pull/1519)<br>pre-commit-ci | Newer versions of the pre-commit hooks | The new ruff also formats code inside Markdown and would rewrite 18 docs files. Run it once and commit the result. |  | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635819433), [hooks](https://github.com/Madhvansh/torchio/actions/runs/51357564348/job/158669087322) |
| [1545](https://github.com/TorchIO-project/torchio/pull/1545)<br>dependabot | monai 1.6.1 (security update) | Tests can't start on Windows: MONAI now asks for the user name on import and tox hides it. `pass_env = USERNAME` in `tox.ini` fixes it. | [change](https://github.com/Madhvansh/torchio/blob/triage/probes/patches/1545.patch) | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635823737), [Windows](https://github.com/Madhvansh/torchio/actions/runs/51357564348/job/158669087403), [with the change](https://github.com/Madhvansh/torchio/actions/runs/51360336901/job/158678727313) |

## Duplicates

| Close | Keep | Subject | Why | Runs |
|---|---|---|---|---|
| [1510](https://github.com/TorchIO-project/torchio/pull/1510)<br>afei615 | [1512](https://github.com/TorchIO-project/torchio/pull/1512) | `Normalize`, one bound | Same results as 1512, also for the patch of air. Its 163 tests pass on 1512 and cover more than 1512's own. aarav-agarwal331 has offered to add them there. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635818059), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389894), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389387) |
| [1537](https://github.com/TorchIO-project/torchio/pull/1537)<br>habib-analyst | [1512](https://github.com/TorchIO-project/torchio/pull/1512) | `Normalize`, one bound | Same results as 1512, no tests. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635821128), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389894), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389387) |
| [1516](https://github.com/TorchIO-project/torchio/pull/1516)<br>Dev-next-gen | [1527](https://github.com/TorchIO-project/torchio/pull/1527) | `include`/`exclude`, three transforms | Five transforms still change images that were left out. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635817904), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389583) |
| [1521](https://github.com/TorchIO-project/torchio/pull/1521)<br>raashish1601 | [1527](https://github.com/TorchIO-project/torchio/pull/1527) | `include`/`exclude`, four transforms | Four transforms still change images that were left out. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635819171), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389583) |
| [1551](https://github.com/TorchIO-project/torchio/pull/1551)<br>davrens101 | [1527](https://github.com/TorchIO-project/torchio/pull/1527) | `include`/`exclude`, eight transforms | `LabelsToImage(exclude=...)` stays wrong, and it has the `StopIteration` that 1549 had. Its tests pass on 1527, 1522 and 1549 together. **Close it only when all three are in:** it also corrects `Reorient` and `CropOrPad` for an excluded first image, which 1527 doesn't touch ([output](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389361)). aarav-agarwal331 noticed this. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635824634), [comparison 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389583), [comparison 2](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390121) |
| [1498](https://github.com/TorchIO-project/torchio/pull/1498)<br>ShreyanshGoyal | [1536](https://github.com/TorchIO-project/torchio/pull/1536) | Order of affine and elastic part | Right with `affine_first=True`, up to 5.8 voxels off with `False`. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635816028), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389744) |

The tests of each one also ran on the code of the other ([output](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390412)):

- **1512 before 1510 and 1537:** all 163 tests of 1510 pass on 1512. One test of 1512 fails on both others, because they still check a percentile that is not needed.
- **1536 before 1498:** the tests of 1498 pass on 1536. Four tests of 1536 fail on 1498.
- **1527 before 1516, 1521 and 1551:** the tests of all three pass on 1527. Two tests of 1527 fail on 1551.

## Not now

| Pull request | What it does | Why wait | Runs |
|---|---|---|---|
| [1535](https://github.com/TorchIO-project/torchio/pull/1535)<br>tritsystem | `Flip` also changes the affine | **Don't merge.** A later `Reorient` or `Resample` then gives back the original image, so the flip is lost. `Flip(p=0.5)` followed by `Affine` on a batch raises an error. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635821335), [comparison](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389694) |
| [1501](https://github.com/TorchIO-project/torchio/pull/1501)<br>fepegar | Redesign of batches, part 1 | Decide first, see below. Three small conflicts with `main`; once solved, all tests pass. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635815925), [conflicts solved](https://github.com/Madhvansh/torchio/actions/runs/51357564348/job/158669087417) |
| [1502](https://github.com/TorchIO-project/torchio/pull/1502)<br>fepegar | Redesign, part 2: one history per subject | Decide first, see below. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635818210) |
| [1503](https://github.com/TorchIO-project/torchio/pull/1503)<br>fepegar | Redesign, part 3: subject by subject work, exact replay | Decide first, see below. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635817776) |
| [1504](https://github.com/TorchIO-project/torchio/pull/1504)<br>fepegar | Redesign, part 4: documentation | Decide first, see below. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635816902) |
| [1185](https://github.com/TorchIO-project/torchio/pull/1185)<br>blakedewey | Version 1: axis names for `RandomMotion` and `RandomGhosting` | Draft from July 2024, ten files in conflict, one test fails on its own branch. fepegar's question of April 2025 is unanswered. 1485 has the same aim for version 2. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635815003) |
| [1576](https://github.com/TorchIO-project/torchio/pull/1576)<br>dependabot | soupsieve 4.0 (security update) | Moves beautifulsoup4 back to 4.6.3, from 2018, for Python below 3.11.5. Decide about Python 3.10 first. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635829696) |
| [1578](https://github.com/TorchIO-project/torchio/pull/1578)<br>dependabot | wcmatch 13.0 (security update) | Moves bump-my-version back to 0.20.3 for Python 3.10. Decide about Python 3.10 first. | [tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635829581) |

### 1501 to 1504, the redesign of batches

These four build on each other. fepegar opened them in July. They repair the fourth fault below. They also keep points, boxes and image metadata, which `main` drops after most transforms ([output](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732411988)), and give each subject its own exact history.

- **Redesign first:** 1501 conflicts with `main` in three files. With that solved, all four [pass](https://github.com/Madhvansh/torchio/actions/runs/51357564348/job/158669087205). Then 1527 conflicts in eight files, one line each, and 1518 and 1559 in one place each. The change for 1538 looks different, and three new tests need a one-line edit. 1562 adds a page that 1504 also adds, so it was left out. All of this passes [together](https://github.com/Madhvansh/torchio/actions/runs/51375784341/job/158732376486): 1,839 tests, none fail.
- **Redesign last:** it conflicts with steps 1 to 18 in eleven files, and with steps 1 to 29 in thirteen. This was checked with git only.
- **What changes for users:** `batch.applied_transforms` raises an error when the subjects have different histories (use `batch.histories`). Spatial transforms refuse subjects that contain points or boxes. In a comparison of 1,040 combinations of transform and input, no transform gave other image values ([output](https://github.com/Madhvansh/torchio/actions/runs/51368105746/job/158705659492)).

So the first question for fepegar is whether these four should still go in, and when.

## Faults on `main` that no pull request covers

The first has a pull request since 24 December. One script shows all five: [script](https://github.com/Madhvansh/torchio/blob/triage/probes/cases/minimal.py), [output](https://github.com/Madhvansh/torchio/actions/runs/51377118438/job/158737041157). It ran on `main`, on steps 1 to 29 together, and with the redesign first. Only the fourth is repaired there, by 1501. The pieces below need `import numpy as np`, `import torch` and `import torchio as tio`.

### 1. `Resample` puts the second image in the wrong place

```python
def ball(size, spacing, start):
    """A ball of 5 mm around the point (12, 12, 12) mm."""
    x = torch.arange(size) * spacing + start
    i, j, k = torch.meshgrid(x, x, x, indexing="ij")
    inside = (i - 12) ** 2 + (j - 12) ** 2 + (k - 12) ** 2 < 25
    affine = np.diag([spacing, spacing, spacing, 1.0])
    affine[:3, 3] = start
    return tio.ScalarImage(inside.float()[None], affine=affine)


def center(image):
    index = torch.nonzero(image.data[0] > 0.5).double().mean(dim=0).numpy()
    return (index * image.spacing + image.origin).round(1).tolist()


subject = tio.Subject(ct=ball(25, 1.0, 0.0), pet=ball(23, 2.0, -4.0))
print("before:", center(subject.ct), center(subject.pet))
result = tio.Resample("ct")(subject)
print("after: ", center(result.ct), center(result.pet))
```

Output on `main`:

```text
before: [12.0, 12.0, 12.0] [12.0, 12.0, 12.0]
after:  [12.0, 12.0, 12.0] [8.9, 8.9, 8.9]
```

The ball in the second scan moves by 3 mm along each axis and shrinks. There is no error. It happens when the images cover different areas, as CT and PET do. The sampling grid is scaled with the first image's size and then used for every image. SimpleITK and version 1 leave the ball where it is ([longer script](https://github.com/Madhvansh/torchio/blob/triage/probes/cases/resample-two-images.py), [output](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732407819), [version 1](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389984)). One image at a time (`include=["pet"]`) works. A batch of subjects with the same size and different voxel sizes goes wrong in the same way.

**Update, 24 December:** [1580](https://github.com/TorchIO-project/torchio/pull/1580) by SID-6921 repairs this and is ready. The second image now [equals SimpleITK](https://github.com/Madhvansh/torchio/actions/runs/51502913542/job/159165693016). Two related faults are left: undoing `Resample` puts the second image on the first one's grid (SID-6921 wants to take that next), and the batch case above.

### 2. `ElasticDeformation` does nothing to a single slice

```python
for shape in ((1, 64, 64, 64), (1, 64, 64, 1)):
    image = tio.ScalarImage(torch.rand(shape))
    result = tio.ElasticDeformation()(image)
    largest = (result.data - image.data).abs().max().item()
    print(shape, f"- largest change of a voxel: {largest:.4f}")
```

Output on `main`:

```text
(1, 64, 64, 64) - largest change of a voxel: 0.9000
(1, 64, 64, 1) - largest change of a voxel: 0.0000
```

There is no warning. Version 1 [deforms such an image](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732390045). The displacement is read from the first layer of control points, and `locked_borders=2`, the default, sets that layer to zero.

### 3. `Flip(axes="Left")` flips front and back

```python
to_pir = np.array([[0, 0, 1, 0], [-1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])
subject = tio.Subject(
    t1=tio.ScalarImage(torch.rand(1, 4, 4, 4)),
    t2=tio.ScalarImage(torch.rand(1, 4, 4, 4), affine=to_pir),
)
result = tio.Flip(axes="Left")(subject)
for name in ("t1", "t2"):
    before, after = subject.images[name], result.images[name]
    flipped = [a for a in range(3) if torch.equal(after.data, before.data.flip(a + 1))]
    print(name, "stored as", "".join(before.affine.orientation), "- flipped axis", flipped)
```

Output on `main`:

```text
t1 stored as RAS - flipped axis [0]
t2 stored as PIR - flipped axis [0]
```

In the second image the first axis runs from front to back, and left and right are on the third. So axis 2 should have been flipped. The axis is looked up in the first image and used for all. Version 1 [refuses such a subject](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389870).

### 4. `LabelsToImage` followed by a crop moves the image twice

```python
labels = tio.LabelMap(torch.ones(1, 10, 10, 10), affine=np.diag([2, 2, 2, 1.0]))
subject = tio.Subject(seg=labels)
crop = tio.Crop(cropping=(1, 0, 0, 0, 0, 0))
print("crop:                       ", crop(subject).seg.origin)
print("labels to image, then crop: ", tio.Compose([tio.LabelsToImage(), crop])(subject).seg.origin)
```

Output on `main`:

```text
crop:                        (2.0, 0.0, 0.0)
labels to image, then crop:  (4.0, 0.0, 0.0)
```

The new image and its label map share one affine object, so `Crop`, `Pad`, `Reorient`, `Resize`, `Transpose` and `CropOrPad` change it twice ([output](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389770)).

### 5. `CropOrPad` gives the wrong size

```python
subject = tio.Subject(
    small=tio.ScalarImage(torch.rand(1, 10, 10, 10)),
    big=tio.ScalarImage(torch.rand(1, 20, 20, 20)),
)
result = tio.CropOrPad(16)(subject)
print(result.small.spatial_shape, result.big.spatial_shape)
```

Output on `main`:

```text
(16, 16, 16) (26, 26, 26)
```

The padding is computed for the first image and used for all. 1549 helps only in a batch with `include` or `exclude`. Version 1 [refuses such a subject](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389870).

**The common cause of 1, 3 and 5:** version 2 takes size, position or orientation from the first image and no longer checks that the others match. The same happens in a batch when `Reorient` meets subjects stored in different orientations ([output](https://github.com/Madhvansh/torchio/actions/runs/51375784243/job/158732389619)).

## What `main` needs before a release

1. **A private channel for security reports.** [Issue 1552](https://github.com/TorchIO-project/torchio/issues/1552) has had no answer since 9 November. GitHub's "private vulnerability reporting" is switched off for the project.
2. **The five faults above.** 1580 repairs the first.
3. **A decision on 1501 to 1504.**
4. **A decision on Python 3.10.** It reached its end in October 2026. New versions of tornado, filelock and numcodecs need 3.11, so Dependabot's daily security job [fails](https://github.com/TorchIO-project/torchio/actions/runs/51146303500), and 1576 and 1578 move other packages back.
5. **Release notes that name what changes:** results of `Resize`, `Resample`, `Affine`, `Motion`, `Normalize` with one bound, `include` and `exclude`, the Hann window, and several transforms on batches.
6. **macOS tests.** GitHub cancels some of these jobs after 15 minutes without a machine, for the project and on the fork.
7. **An upper limit for torch in the MONAI tests.** With the newest version of every package, all tests pass except MONAI's: MONAI 1.6.2 can't be imported with torch 2.16 ([Python 3.10](https://github.com/Madhvansh/torchio/actions/runs/51357564348/job/158669087185), [3.14 without the MONAI tests](https://github.com/Madhvansh/torchio/actions/runs/51360336901/job/158678727311)).
8. **A second owner on PyPI.** It lists only fepegar.

Version 1 has no lock file. Its tests pass on Python 3.10. On 3.14 they don't start, for the same reason as in point 7 ([tests](https://github.com/Madhvansh/torchio/actions/runs/51345144932/job/158635911137)).

## What was not tested

- Anything on a GPU, and anything on macOS.
- The tests marked "slow", which the project itself runs only at night.
- The security report in issue 1552.
- Merging 1501 to 1504 last.
- Speed, except for 1557.
