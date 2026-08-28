# Pad holdover tables — winter ops desk

Issued for the two-bay glycol pad. Times are minutes. Fluid Type I is a propylene deice wash; Type IV is an anti-ice coat. Numbers are pad-local, not a photocopy of a published SAE booklet.

## OAT bands

Holdover rows are selected from outside air temperature at the moment the final application ends:

- warm: OAT warmer than -3 C
- mid: OAT at or below -3 C, but warmer than -10 C
- cold: OAT at or below -10 C

An exact band edge uses the colder row. Mix percent is the lot actually drawn for that application.

## Type I holdover (mix 50 percent or thicker)

precip          warm  mid  cold
none            11    8    6
frost           11    8    6
snow_light      6     4    2
snow_mod        3     2    0
freezing_drizzle 4    2    0

Lots under 50 percent mix (the 30 percent Type I tote) use the same grid with each cell floored to half. Zero still means no legal push.

## Type IV holdover (neat 100 percent)

precip          warm  mid  cold
none            80    45   20
frost           80    45   20
snow_light      35    20   8
snow_mod        15    8    0
freezing_drizzle 20   10   0

A weather regime covers minutes from its from_min inclusive up to its to_min exclusive.

`hot_min` on the board is the Type I or Type IV value at coat-end for the lot that was used. The taxi still has to stay inside holdover for every weather regime that covers [coat_end, coat_end + taxi). When weather steps, remaining holdover is the new row minus minutes already elapsed since coat-end. If that remaining time is short of the rest of the taxi, or the row is 0, the flight is held on the pad. Do not wait the queue for a later forecast; start as soon as the assignment rule allows.

## Service

Type I wash minutes: RJ 8, NB 12, WB 18.
Type IV coat minutes: RJ 6, NB 9, WB 14.
Type I liters: RJ 35, NB 60, WB 110.
Type IV liters: RJ 25, NB 45, WB 80.

Type IV always gets a Type I wash then a Type IV coat in the same bay occupancy. After the wash the hose is Type I, so a flush is required before the coat. If the bay's previous occupancy ended on Type I, an extra flush runs before that wash. Type I after Type IV does not take a dedicated flush. Flush duration and flush liters are in the pad file; flush liters come from a Type IV lot.

## Lots

For any single draw, use the alphabetically first lot of the required fluid that still has enough liters for that draw. Never drive a lot negative.

A flush draw is planned against the flush liters plus the liters of the coat that follows it: take the alphabetically first Type IV lot that covers both. When no lot covers the pair, the flush falls back to the alphabetically first Type IV lot that covers the flush alone. The coat afterwards draws on its own from the alphabetically first Type IV lot that covers the coat. The extra pre-wash flush after a Type I bay is planned the same way.

## Deliveries

Glycol deliveries are scheduled in the pad file with a lot, an arrival minute, and liters. A delivery is not stock on hand at shift open. It is added to its lot the first time an occupancy starts at or at any point after its arrival minute, before any draw of that occupancy; matured deliveries apply in arrival-minute order. A delivery applies exactly once per shift, and a recovered shift must not apply it again if the checkpoint already had it.

## Bay closures

The pad file schedules bay closure windows (bay, from, to; from inclusive, to exclusive). No occupancy may start inside a closure window on that bay: the earliest start on that bay is pushed to the closure end. An occupancy that started before the window runs to completion normally.

## Assignment

Each next occupancy is the (flight, bay) pair with the earliest start, where start is max(off-block, bay free-at) pushed past any closure window on that bay. Ties break by earlier off-block, then flight id, then lower bay number.
