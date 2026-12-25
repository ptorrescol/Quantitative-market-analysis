# Plan of the third batch

> **Tested on 25 December 2026: [see the results](../results/THIRD_BATCH.md).** This page is the plan as it was written
> before the run. Every idea has its own file with the exact rules.

Last updated: 25 December 2026.

One job does everything: it checks the factors, tests the new ideas on 1990–2016, opens 2017 onwards only for
those that [earned it](TESTING_PROTOCOL.md#58-the-final-exam-in-the-same-job-and-ideas-taken-from-our-own-results), and tries to break net operating assets.

## 1. New ideas
We built the data behind most of these ourselves, from public sources.

| Idea | What we expect |
|---|---|
| [Factory heat from space](../hypotheses/H040-factory-heat.md) | companies whose furnaces run hotter than usual do better |
| [Factory construction from space](../hypotheses/H042-factory-construction.md) | companies that build more around their factories do worse |
| [Factory heat and sales](../hypotheses/H041-factory-heat-and-sales.md) | a check without returns: does that heat follow reported sales? |
| [Technology peers](../hypotheses/H045-technology-peers.md) | companies follow the companies they share technologies with |
| [Technology peers on a fine map](../hypotheses/H046-technology-peers-fine-map.md) | the same, on a finer map where rare technologies count more |
| [Technology peers in other industries](../hypotheses/H047-technology-peers-other-industries.md) | the same, only with companies of other industries |
| [Technology peers over a year](../hypotheses/H048-technology-peers-slow.md) | the same, with the peers' return of the last year |
| [Follow the scientists](../hypotheses/H050-follow-the-scientists.md) | companies that scientists join beat companies they leave |
| [Rewritten reports](../hypotheses/H055-rewritten-reports.md) | companies that rewrite their annual report do worse |
| [Rewritten in their own words](../hypotheses/H056-own-words.md) | the same, leaving out sentences that many companies copy |
| [Bad words slipped in](../hypotheses/H057-bad-words-slipped-in.md) | companies whose report gains negative words do worse |
| [Quiet rewriting](../hypotheses/H058-quiet-rewriting.md) | the same as rewriting, only the part the numbers do not explain |
| [Chart reader](../hypotheses/H060-chart-reader.md) | a model that learned from past charts picks better stocks |
| [Weather in the accounts](../hypotheses/H061-weather-in-the-accounts.md) | companies that the season's weather helped do better |
| [Ratio machine](../hypotheses/H064-ratio-machine.md) | 1,900 accounting ratios made by rule, weighed only by their past, pick better stocks |

## 2. Try to break net operating assets
It [passed every check](../results/SECOND_BATCH.md#the-one-that-passed), so now we look for reasons to
doubt it: technology companies, missing debt figures, real costs, short selling and size.
[The five questions, the assumed costs and the pass rules](STRESS_TESTS.md) are fixed. Its 2017–2025 exam has been used,
so these tests cannot make the result stronger.

## 3. Judge the two ideas that are waiting
[Post-earnings drift](../hypotheses/H018-earnings-drift-equal-weight.md) and the
[mix of all 16 edges](../hypotheses/H019-combined-edge.md) kept their 2017+ years locked: the earnings
signal had 62 complete months and our rule asks for 72. The likely reason is the wave of young companies of 2020 and 2021,
which cannot have a signal that needs three years of accounts. The rule now counts only companies listed long enough, and this
change is [recorded with its reason](TESTING_PROTOCOL.md#changelog). If the share still falls too low, both stay locked. Their bar has not moved (t of about 2.4).
