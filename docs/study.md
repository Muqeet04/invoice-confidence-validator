# Experiment notes

On December 22, 2026, the study used Unsiloed Playground Basic Extract with the [same eight string fields](../data/schema.txt). Values and visible JSON scores were transcribed into [results.csv](../data/results.csv). Each filename corresponds to one run. Grounding measures confidence in locating evidence and extraction measures confidence in the returned value. See the [vendor response format](https://www.unsiloed.ai/docs/document-processing/extraction/response-format).

## Inputs

| Files | Runs | Purpose |
|---|---:|---|
| case1–5 digital, scan and tilt | 15 | Base PDFs, grayscale scans and three-degree rotations |
| case3-fax | 3 | Degraded tilted scans at 280, 340 and 440 pixels wide |
| rep1 and rep2 | 4 | Byte-identical repeats of the tilted and 340-pixel versions |
| oak1–6 | 6 | New layout, varying fees and handling quantities |
| repeat1 and repeat2 | 2 | Byte-identical copies of oak5 |
| enhanced5 and enhanced6 | 4 | Two runs each after rasterizing, adjusting contrast and sharpening |
| source5 and rescan5 | 3 | Digital source and two uploads of a 150 dpi source rendering |

The original date was assigned when generating the synthetic invoice. The visible date in [the digital original](../data/invoices/source5.pdf) is 2026-11-15. The 265-pixel-wide copy [oak5.pdf](../data/invoices/oak5.pdf) lost detail. Three uploads returned 2028-11-15 with confidence 0.08, 0.12 and 0.05. Sharpening produced 2028-11-15 at 0.05 and 2028-11-13 at 0.96. All three clean-source controls matched at 0.99. Upsampling lost pixels cannot recreate the original information. Prefer a higher-quality original and ask a reviewer to resolve conflicts.

The identical case3 tilted file had handling scores of 0.32, 0.45 and 0.18 for the same correct 3.75 amount. A score change across different resolutions can therefore reflect run variability as well as content changes.

## Reading the numbers

The benchmark first flags scores strictly below the chosen cutoff. It then compares the date with the permitted receipt window. Handling is assessed separately using the stated arithmetic and evidence checks. These are field review counts, not time saved or invoices approved. Confidence bands group extraction scores into intervals of 0.20 with the last interval including 1.0. Empty intervals are omitted.

For a prospective study, freeze the policy, split by invoice identity and vendor, include incorrect fees and legitimate future dates, and evaluate on unseen documents. Report false alarms, missed errors and uncertainty by template. Do not fit a calibration model to this small set of repeated examples.
