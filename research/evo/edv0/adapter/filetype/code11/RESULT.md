# FILETYPE-11 result (29 Dec 2026): the unchanged engine gets better with answers on recorded sound too, but it is not reliable there

DEV ONLY, not counted. RULE rev 1 (c94fce70) at 6499df6e, after CF's and the red team's OK. One draw (rows.json 8662fde1), one run (result.json 2165080d, beside.json c7b47923), no crash, nothing changed since. 12,299 recordings of 18 spoken words by 2,316 people; 4,772 recordings are the test.

**Verdict, as `code11/verdict.py` (7dd39548) prints it:**

> FILETYPE-8's verdict: DOES NOT KEEP GETTING BETTER AND CORRECTING ITSELF, BETTER THAN ORDINARY METHODS (dev, not counted). Misses: kinds found well [6, 3, 4], not 10; right on 3389 of 4101 names; right on 3334 of 4123 names; right on 3328 of 4125 names. This rule's own bars were written after two rehearsals on 17 other words by the same speakers. LEARNS FROM SOUND AND GETS BETTER WITH ANSWERS, CORRECTING ITSELF MORE THAN AN ORDINARY LEARNER, BUT NOT RELIABLY: 17% to 19% OF ITS NAMES ARE WRONG (dev, not counted). Early mistakes gone, right names spoilt, of so many early mistakes: engine 613, 59 of 1111, 485, 62 of 1013, 560, 74 of 1081; ordinary learner 412, 124 of 749, 406, 77 of 877, 530, 95 of 945. It names 57% to 61% of the recordings of words it never met, wrongly.

FILETYPE-8's verdict fails because it asks for 90% of the names right and 10 kinds found well; its growth and correction bars hold. This rule's four bars hold in each build. Two of them, 60% right names and 97% of the best rival, lay below the rehearsals, so passing them was expected.

| three builds, 4,772 test recordings | engine | ordinary learner that asks where in doubt | random asking | 
|---|---|---|---|
| mean right names after cycle 8, at the engine's precision | 3,350 | 3,316 | 3,116 |
| wrong among its names after cycle 2 | 30%, 27%, 29% | 23%, 25%, 26% | 20%, 22%, 24% |
| wrong among its names after cycle 8 | 17%, 19%, 19% | 17%, 19%, 17% | 17%, 17%, 18% |
| early mistakes gone, as a share | 55%, 48%, 52% | 55%, 46%, 56% | 37%, 42%, 45% |

- **Growth:** mean right names after cycles 1 to 8 are 2,349, 2,632, 2,912, 3,056, 3,172, 3,264, 3,314 and 3,350. After the last cycle 71%, 70%, 70% of the test recordings get their right name.
- **Against ordinary methods:** 0.2 to 1.3 points more right names than the best rival (90% interval), about 34 of 4,772. That is a narrow lead, although the rivals' levels are tuned on the test in their favour. Without our rules the same engine has 3,235, with a random forest in their place 3,213.
- **"Correcting itself more" needs care.** The bar counts mistakes gone minus names spoilt: 554, 423, 486 against 288, 329, 435. But the engine starts with more early mistakes, so it has more to mend. As a share of the early mistakes both mend about half, and at the end both have about the same share of wrong names. The engine does spoil fewer right names in each build. The share is a look after the run, not a bar.
- **Words found well:** "right", "visual" and "yes" in each build; six words in one build. Two rare words are lost to common ones that sound alike: in build 1 "tree" has 15 of 138 right names and is mostly called "three" (100), "four" has 3 of 117 and is mostly called "forward" (83).
- **Words never met:** 704, 683 and 721 of 1,190 recordings get a name, most often "bed" as "cat", "no" as "go", "eight" as "three", "stop" as "dog", "five" as "on". Some of these sound alike, others do not; the reason is not tested.
- **Our translation** (*direct*, the sound's own numbers instead of signs, random answers, a crude baseline): 2,462, 2,489 and 2,615 right names at the engine's precision. Random asking on our signs has 3,116 on average.
- Go and Python agree on every recording. None of mimetype's own tests fails in any build.

**What limits this.** Recorded speech is sound, but words are still language; pictures, movement and other sensors are not tried. The translation is ours and made for sound. The labels are the word that the speaker was asked to say. Group ids are the real speakers; the same people spoke the rehearsal words. The answers are right and come from us.
Networks trained on thousands of answers name these words far better; none was tried. Three builds share one sample. How many answers the engine would need to become reliable here was not measured.

**Prediction against result.** GETS BETTER WITH ANSWERS (85%): yes. RELIABLY (2%): no. CORRECTING ITSELF MORE (10%): yes, by the bar, with the care above. BETTER THAN ORDINARY METHODS (35%): yes, narrowly. Wrong among its names 14% to 23% predicted, 17% to 19% found. Never-met recordings named 55% to 85% predicted, 57% to 61% found.
