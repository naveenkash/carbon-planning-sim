---
name: plan-the-week
description: Plan a week or a whole run of the Due Date scheduling game by hand, or make its planner better. Use when asked to plan or schedule a week, to say which moves to make, to play the gym, or to tune the planner against randomized workshops, bills of material and orders.
---

# Plan the week

The game is a bike workshop on Carbon's MRP and scheduler: eight weeks, four stations (saw, welder, paint,
bench), four people, two bikes built from frames, cargo boxes and bought parts. Each Monday you make moves, then
the week runs. The score is cash plus 60 for each point of goodwill.

Two ways to use this skill: plan by hand in the gym, or improve the planner in `src/game/advisor.ts`.

## The gym

```bash
pnpm gym play new --seed 7              # start a run in the workshop drawn from seed 7; prints the Monday
pnpm gym play look                      # the Monday on the table
pnpm gym play suggest                   # the planner's moves for it (add --rules for the rules without the search)
pnpm gym play step --moves '[{"type":"release","plannedOrderId":"..."}]'   # play moves and the week
pnpm gym play step --suggested          # play the planner's own moves
pnpm gym:eval routine --runs 200        # mean score of a planner on seeds 1 to 200
pnpm gym:eval search:3:1 --runs 30      # the planner with its search: 3 weeks ahead, 1 future a change
```

- `--spread 0` is the workshop the game ships; `--spread 1` (the default) changes each bill of material, routing
  hour, shelf, lead time and supplier pack a little. The same seed deals the same orders in both.
- `step` prints the reward (how much the score grew), each move the game refused and why, the week's charges,
  and the next Monday. A refused move costs nothing; read the reason and fix the move.
- The moves are the `Move` type in `src/game/types.ts`. The Monday is `observe` in `src/game/env.ts`: orders,
  stock, bills and routings, trucks, tickets (`dueThisWeek` is MRP's own date), jobs with the day each
  finishes, the crew and where each stands on each day.
- Planners for `gym:eval`: `book` (every ticket on MRP's date, nothing else), `routine` (the rules below),
  `search:<weeks>:<futures>[:<threshold>]` (the rules, then the search).

## What wins

Measured on 200 workshops the rules were not tuned on: by the book scores 24,100 and loses 3 orders a run;
the rules score 35,600 with 0.1 lost; the rules with the search score about 2,000 more (36,900 against 34,900 on the same 60).
In order of what each is worth when it is taken away from the rules:

1. **Evenings at the welder when more than about 75 hours of welding wait** (6,500). The welder is the
   bottleneck from week 3 on: every frame and box goes through it, and one person welds about 12 frames a week.
   $260 buys 30 hours. Waiting until jobs are already late is too late.
2. **A second person at the bench when more than about 80 hours of assembly wait** (2,300), and evenings there
   above about 100 hours (1,750). Asha cuts first, for as many days as the saw has work, then assembles.
3. **Start a bike one week after MRP says to** (1,600). A finished bike is the dearest thing to keep: 4% of $420
   or $760 a week. MRP starts it two weeks before the promise; one week is enough while the bench keeps up.
4. **Stop starting what cannot ship before the run ends** (1,600 or more): no frame or box due in the last
   week, no part to buy due in the last two. Stock left at the end is worth nothing, and a bike job finished
   without its bought parts has them flown in at three times the price.
5. **Start frames and boxes one week early** (300). It evens out the welder's weeks.
6. **Chen welds after the paint booth's own work is done** (200). Welding is hand work, so two people halve it;
   the saw and the paint booth are paced by the machine, so a second person there adds nothing, and nobody there
   stops them.

What the search adds on top, most often: holding one more bike or frame ticket when the week is light or the
shelf already covers it; starting a bike early when the bench has room and next week has none; asking a truck
to come sooner ($140) when a job would otherwise wait or fly parts in; a Saturday at the welder; moving a
person for part of a week; declining an order in weeks 5 to 7 that could only ship very late.

## How to judge a move

Do not reason about a move's effect; play it. The week is exact: `step` with and without the move and compare.
For what comes after, do as `advise` does: play the following weeks with the rules on a future drawn again
(`unseen` in `env.ts`), and compare where the run stands three weeks on, counting the shelf at 90% of cost.
Looking further ahead scored worse, not better: the rules that play those weeks are not good enough to trust
for eight of them.

Never judge a move on the run's own next Monday. Those are the cards; a planner that reads them looks brilliant
in the gym and is no better in the game.

## Making the planner better

One turn of the crank:

1. **Trace.** `GYM_TRACE=1 pnpm gym:eval search:3:1 --runs 20 --from 1000 2> trace.txt` prints every change the
   search kept on top of the rules, and what it was worth. Count them by kind and week.
2. **Distil.** Write the commonest one as a rule in `routine`, with its threshold as a new number in `Knobs`.
   A rule must be cheap: the search plays the routine hundreds of times a Monday.
3. **Tune.** `pnpm gym:tune --method grid --runs 150` moves one number at a time on seeds 1000 to 1149 and
   prints the score at each value. Put the best set in `KNOBS`.
4. **Check.** `pnpm gym:eval routine --runs 200` and `pnpm gym:eval search:3:1 --runs 30`, on seeds below 1000.
   Keep the rule only if both went up. Say the numbers before and after.

Things that were tried and are worth knowing:

- Dates in the plan fall on Sundays, so a number of days only matters by the week: try 0, 7, 14.
- The move `call` (guess the day a job finishes) is left out on purpose. The game has no button for it, and
  the planner would always guess right.
- A second machine and training almost never pay inside the three weeks the search looks at. A rule for them
  would have to come first, so that the weeks played ahead use them.
- A bigger change to the routine changes what the search is worth, both ways. Always measure the two together.
