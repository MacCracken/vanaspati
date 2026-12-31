# An oak that is grown in ten years

**Status:** repaired in 2.2.1, 2026-12-31.
**Placement:** unpinned: `vanaspati_growth_model_oak` in `src/growth.cyr`.
**Discovered:** 2026-12-30, letting plants grow in kiran (its phase 10.3).
**Severity:** Low. The comment there says that the preset is a round value of the library's own.
**Affects:** vanaspati 2.2.0 (tag `2.2.0`).
**Needed by:** nobody urgently: a level of kiran's can say `grown_after = 90`.

## Summary

`growth_rate` is 0.005 a day of full growth. By `vanaspati_growth_model_height_at_day` an oak of 0.1 m is half of its 25 m tall after 1,103 days, 3.0 years. With what `vanaspati_growth_modifier_at` leaves of each day at 45 degrees, half in the year's mean, and with a relative water content of 0.5, that is 6.5 years, and 95 % after 10.3.

A real oak is slower by far, but kiran has found no table that could be read to say by how much. The place to look is the Forestry Commission's *Yield Models for Forest Management* (Booklet 48, 1981) with the top heights of oak by age and yield class, https://cdn.forestresearch.gov.uk/1981/03/fcbk048_1981.pdf. It is a scan without text.

## What would do

A rate from such a table, or a second preset, so that whoever takes the first keeps their trees. Verhulst's law may not be the right curve for a tree either: forestry uses Chapman and Richards' for heights.

## Repaired

`vanaspati_height_curve_oak` gives an oak's height by its age, by Chapman's and Richards' law, within 0.07 m of the
table's 27 heights from 20 to 150 years. With it came `vanaspati_height_curve_height_at_day`,
`vanaspati_height_curve_height_after` for growing in steps, and `vanaspati_height_curve_bamboo` from Yen (2016).

- **The source** is Booklet 34 of 1971, *Forest Management Tables (Metric)*, Table 70, pp. 178 to 180:
  https://cdn.forestresearch.gov.uk/1971/03/fcbk034.pdf. The Booklet 48 named above has a text layer, but no heights of
  oak: its models were loose leaves beside it.
- **`vanaspati_growth_model_oak` is as it was**, since its rate is that of a day of full growth, and the oak in ten years
  comes of multiplying it by the season alone. With the day's warmth and light too,
  `vanaspati_growing_conditions_to_growth_multiplier`, it is half grown in 29 years of a made-up English climate.
- **What a game does that has the season alone**: `vanaspati_growth_modifier_at` over its mean in the year, 0.5, summed
  over the days, is the `days` of `vanaspati_height_curve_height_after`.
- **The other presets**: bamboo's errs the other way, a culm needing 40 days, and has its curve now. Grass has no source,
  and stays. The trees of the plant types have rates for days of full growth, as the oak's.
