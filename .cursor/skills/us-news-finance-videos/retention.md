# Short retention rules (news + money)

Use this whenever you write or rebuild a daily Short. Spoken words stay English. Facts stay sourced. Hooks must never invent numbers, seats, polls, or prices.

Adapted for this channel from public short-form craft:

- Spotlight-Revenue / short-form-video-script-writer (hooks, re-hooks, one idea, open loops)
- xsrazy / fyp-skills video-hook (pattern families: result first, mistake, curiosity gap, contrast, numbered promise)
- ReelsBot / ViralMint research: first word ASAP; median hit Shorts ~21s; no logo/greeting before the point
- HookSignals psychology: curiosity gap, pattern interrupt, relevance signal, payoff promise
- News clip templates: 0–3s why-care hook → facts → why it matters → CTA

## What the viewer decides

| Second | Viewer question | Our answer |
|---|---|---|
| 0–1 | Is this for me? | Lead photo + big on-screen hook text (works muted) |
| 1–3 | Why stay? | Spoken hook names the top story or the money number |
| 5–7 | Still worth it? | Re-hook: why it matters / what the number means |
| Rest | Payoff | Sourced facts only; close the loop; CTA; disclaimer |

## News Short structure

1. **Rank stories first.** Score by: two outlets, proven channel winners (Trump, China, chips, Iran, war, Congress), digits in title, clarity. Make two separate Shorts from the top two different stories when the second is still hot. Never pick the first RSS item by luck. Penalize evergreen "What is / Why is" explainers and generic labor stories when a power story is available.
2. **Hook (spoken + on screen).** Speak "According to {outlet}: {headline}." On screen, show the headline in ≤12 words.
3. **Re-hook.** Speak the first sentence of the outlet RSS summary, attributed. Then speak the later summary sentences, each as its own beat. Do not add a channel "why it matters" line.
4. **One story only.** Headline + summary sentences + outlet. No second or third story in the same Short. Each spoken beat changes the picture: a pen sketch of the place on paper when the line names the country or place, a running chip factory when the line is about chips, the reported action when the line describes it.
5. **Cite.** Keep "That is {outlet}, {author}." Description lists the original link, and the second outlet if present. Do not use newsroom photos.
6. **Close.** "That's today's top U.S. story. Follow for tomorrow." + not-advice line.
7. **Source lock.** Spoken facts and the YouTube title stay on the outlet headline, that outlet's RSS summary, sentences from the cited article, and another allowed outlet's RSS summary of the same story. Attribute the other outlet. Do not rewrite the headline. Do not invent targets, numbers, or places the sources did not name.

Trim order when over 58s: drop the last summary sentence, then shorten the remaining brief → never drop hook/re-hook.

## Money Short structure

1. **Proof-first hook.** "If you keep one money number this week, make it {number}."
2. **Re-hook.** First fact sentence: what the number is.
3. **One contrast or context beat.** What it includes / excludes, or the arithmetic.
4. **Where the example fails.** Honest limit builds trust.
5. **This week.** One concrete action.
6. **Disclaimer.** "This is not personal financial advice."

One idea only. Title must keep a digit. Source stays on screen.

## On-screen text

- First frame must carry the hook without sound.
- Captions: ≤2 lines, ≥56 px, word highlight on the spoken token.
- Never put text in the YouTube chrome zones (top ~230px, bottom from ~1500px, right button column below mid).
- Every drawn box is logged in `short-*.layout.json` and re-measured by `kiem_dinh.py`.

## Forbidden

- "Hey guys", logo card, empty breath before the first word
- Catchy lines that change the outlet's fact
- Clickbait the video cannot pay off
- Listing three ideas in one Short
- Cutting a Short out of a 1280×720 long video

## Competitor compare (before claiming better)

For each high-view rival Short, note:

1. Opening frame (face / photo / graphic / text)
2. First spoken 3 seconds
3. Whether a re-hook appears by ~7s
4. Duration and estimated completion pressure (shorter usually wins)
5. Caption size and safe-zone placement
6. What loop opened and when it closed
7. CTA type

Our Short must beat the rival on at least two of: clearer lead story, faster first word, bigger muted hook text, tighter duration, or a closed loop with a sourced payoff. Record the notes in the day folder or in `doi_thu_phan_tich.json`.
