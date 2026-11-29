# Methods

This file describes how each result in the paper was measured. It gives the rules, the parameter values and the order of the steps. With it, a reader can re-implement the analysis on similar data or extend it in a follow-up study. The student reports cannot be shared, so the exact numbers can be produced only from the same reports. Where the paper prints a parameter, its entry in `paper_data.json` is given in brackets, for example [method.cell_sample].

## 1. Data and units

### 1.1 Course, terms and projects

The data come from CS7646, Machine Learning for Trading, an online course in the computer science master's degree at the Georgia Institute of Technology. The study covers fourteen consecutive terms: spring, summer and fall of 2022 to 2025, and spring and summer of 2026. The course sets eight projects. Four of them, Projects 1, 3, 6 and 8, require a written report, and only these supply text.

The paper uses these comparison windows:

| Name in the paper | Terms |
|---|---|
| 2022 cohorts (pre-release cohorts) | Spring 2022, Summer 2022, Fall 2022 |
| 2026 cohorts | Spring 2026, Summer 2026 |
| Spring endpoints | Spring 2022 and Spring 2026 |
| Summer check | Summer 2022 and Summer 2026 |
| First and last term | Spring 2022 and Summer 2026 |

### 1.2 Documents and eligibility

A document is the latest report that one student submitted for one project in one term. The archive holds 56,202 such records [corpus.manifest_rows]. Text is recovered in this order: the text layer with pdfminer, then with PyMuPDF, then optical character recognition (OCR), meaning image-to-text conversion. If fewer than 80% of the extracted tokens pass the extractor's word-validity check, the document goes to OCR. A document with fewer than 200 clean words after recovery is classed as not a report. Each record ends in exactly one state:

| State | Documents | paper_data.json |
|---|---|---|
| Clean text layer | 50,720 | corpus.clean |
| Repaired text layer | 2,272 | corpus.repaired |
| OCR, because there was no text layer | 2,614 | corpus.ocr_no_text_layer |
| OCR, after a failed extraction | 203 | corpus.ocr_fallback |
| Not a report | 238 | corpus.excluded_not_report |
| Unreadable | 144 | corpus.excluded_unreadable |
| Extraction failed | 10 | corpus.failed_extract |
| Download failed | 1 | corpus.failed_download |

The first four states are eligible: 55,809 documents [corpus.documents]. Of these, 52,715 have a readable text layer [corpus.text_layer].

### 1.3 De-identification and pseudonyms

De-identification removes report headers and known usernames. It then sweeps the corpus for any word that only one submitter uses and that repeats across that submitter's documents. The authors reviewed the candidates by hand. The sweep found one remaining username, in 17 documents of one submitter, and it was removed from the source files. Each student keeps a stable pseudonym: a salted SHA-256 hash of the student's identifier. The salt is kept separately, so a pseudonym cannot be reversed by hashing candidate names. The pseudonym lets the analysis keep a student's reports together without knowing who the student is.

### 1.4 Unit of analysis

The unit of analysis is the cohort, never the student. A cell is one project in one term. The study has 56 cells: four projects in each of fourteen terms. Text measures are computed within each cell. A term's value is the unweighted mean of its four cells, and a year's value is the mean of its terms.

## 2. Text measures

### 2.1 Tokens and n-grams

Lower-case the report text. Keep only runs of the letters a to z as words, so digits, punctuation and apostrophes split or drop out. An n-gram, meaning a run of n consecutive words, is formed over the whole word sequence of the report, across sentence boundaries. The spans are 5, 8 and 12 words. Each report becomes the set of its distinct n-grams, so a phrase repeated inside one report counts once. No stop words are removed.

### 2.2 Sampling and sharing

In each cell, draw 400 reports at random [method.cell_sample]. Use Python's `random.Random` with seed 13 [method.seed], and visit the cells in sorted (project, term) order. A cell with fewer than 400 eligible reports is skipped; no cell in this corpus was skipped.

For every n-gram, count how many of the 400 sampled reports contain it. Apply the leave-one-out correction, meaning that a sampled report's own copy is subtracted from each count when that report is scored. An n-gram of the report is shared when at least 3 [method.min_sharing_docs] and at most 200 of the other sampled reports contain it. The upper limit is the 50% cap [method.boilerplate_cap]. An n-gram in more than half of the sample is treated as boilerplate, such as template or assignment wording. The report's within-term score, meaning its sharing inside its own project and term, is the share of its distinct n-grams that are shared.

### 2.3 Cross-term control and excess overlap

The cross-term control, meaning the same score measured against other terms of the same project, is built as follows. For a cell, choose 3 other terms of the same project at random. Pool all their eligible reports and draw 400 of them as the reference sample. Then draw up to 200 reports of the cell at random, from all its eligible reports. Score each report against the reference sample with the same floor of 3 and the same cap of 200. Subtract nothing, because the scored report is not in the reference sample. A student who retook the course can have an earlier report in the reference sample. This raises the control and lowers the excess, so it works against the reported effect.

The cell's within-term value is the median of its within-term scores. Its control value is the median of the scores against the reference sample. Excess overlap, meaning the extra sharing found only inside one cohort, is the within-term value minus the control value, in percentage points.

### 2.4 Windows and trend

The pre value is the mean excess of the three 2022 terms, and the post value is the mean of the two 2026 terms. The headline is post minus pre [prose.delta5]. The trend is the slope of an ordinary least-squares line through the fourteen term values, against the term index 0 to 13. The within-term value and the control value are also averaged by year. The decomposition in Section 4.1 of the paper compares how much of the change in excess comes from each.

### 2.5 Uncertainty and tests

Student bootstrap, meaning resampling of students with replacement [method.bootstrap_reps]: for each term, let N be the number of students among the term's scored reports. Draw N students with replacement. Each drawn student brings all of that student's scored values, from every project cell of the term, once for each time the student is drawn. Recompute the cell medians, the term excess, the post-minus-pre difference and the slope. Keep the reference samples fixed; nothing is re-scored. Repeat 2,000 times, and report the 2.5th and 97.5th percentiles.

Cell bootstrap: resample the four project cells within each term with replacement, 10,000 times. This interval is wider, because four cells are few.

Permutation test, meaning a test that shuffles the order of the terms [method.permutations]: put the fourteen term values in 10,000 random orders and compute the absolute slope each time. The p-value is the number of orders with an absolute slope at least as large as the observed one, plus one, divided by 10,001.

The trend through spring 2025 uses the same slope, bootstrap and permutation test on the first ten terms only.

### 2.6 Robustness checks

- Assignment-text filter: remove every n-gram that also occurs in the project's assignment text, and turn the 50% cap off. The filter uses one version of each project's assignment text, so it removes revised wording only when the wording matches that version exactly.
- Project drop: repeat the analysis without each project in turn, and for each project alone, with and without the filter.
- Threshold sweep: set the sharing floor to 2, 3, 5 or 10 other reports [sweep.floor_min, sweep.floor_max] and the cap to 25%, 50%, 75% or no cap [sweep.cap_min]. First vary one threshold at a time from the published setting (floor 3, cap 50%). Then run all 16 combinations [sweep.grid_count]. Before the sweep ran, the authors committed the reading criterion: every single-threshold setting must give a positive 2026-minus-2022 difference with a student-resampled 95% interval above zero.
- Text layer only: repeat every text measure on the 52,715 documents with a text layer.
- Report length: repeat within bands of report length.

### 2.7 Exact-sentence sharing

Split the text into sentences at whitespace that follows a period, exclamation mark or question mark. Lower-case each sentence and keep only letter runs. Keep sentences of at least 12 words [method.min_sentence_words]. Each report is the set of its kept sentences. Score sentences with the same sampling rule, floor, cap, leave-one-out correction and cross-term control as n-grams. For sentences, a cell's value is the mean of the report scores, not the median.

### 2.8 Document features

- Citations. A citation is a web host name or an author-year reference. Host names come from `<URL: ...>` tags, from `http://` or `https://` links, and from bare names ending in .com, .org, .net, .edu, .gov, .io, .app, .co or .ai. They are lower-cased, and a leading "www." is removed. An author-year reference is a capitalised word of at least three characters, followed within 60 characters on the same line by a year or "n.d." in parentheses. "Figure", "Table", "Equation" and "Section" are not authors. Each report contributes the set of its distinct citations, sorted so that the draw can be repeated, to its cell's pool. Draw 300 citation occurrences from the pool. The top-ten share is the fraction of the 300 that go to the ten most frequent citations. Citation entropy is the Shannon entropy, in bits, of the same 300.
- Vocabulary. Draw a reservoir sample of 150,000 word tokens from each cell. The vocabulary entropy is the plug-in Shannon entropy of the sample, in bits.
- Headings. A heading is a line that holds only an optional section number and a capitalised phrase of 5 to 50 letters, spaces, hyphens, slashes or ampersands. It is lower-cased and kept if it has 1 to 8 words.
- Feature excess. Sentences, citations and headings each also get a within-term score, a cross-term control and an excess, built as in Sections 2.2 and 2.3 but with the cell mean in place of the median.

### 2.9 Distribution of similarity scores

The similarity score of a report is its within-term five-gram score from Section 2.2. It is the share of the report's distinct five-word sequences that at least 3 and at most 200 of the other 399 sampled reports in its cell also contain. It is not a similarity between two particular reports. For each year, pool the scores of every sampled report in every cell of that year's terms. That is 4,800 scores for 2022 and 3,200 for 2026. Compute the 10th, 25th, 50th, 75th, 90th, 95th and 99th percentiles. A percentile p is the sorted value at position int(p/100 × n), with no interpolation. Each 2026 percentile is then divided by its 2022 value: the median rose 26%, and the 99th percentile fell 21%.

### 2.10 Marker-word check

The check uses twelve candidate marker words and six domain control words:

| Group | Words |
|---|---|
| Candidate marker words | `delve`, `underscore`, `underscores`, `intricate`, `pivotal`, `seamless`, `robust`, `leverage`, `showcase`, `meticulous`, `realm`, `testament` |
| Domain control words | `portfolio`, `market`, `return`, `window`, `value`, `data` |

A word is ranked only if at least 50 of the combined 2022 and 2026 reports contain it [method.marker_floor]. Rank the words by their 2026 rate per 1,000 words divided by their 2022 rate.

### 2.11 Rising five-grams

This audit names the five-grams whose share of reports rose most. For each project, it compares pooled windows of terms: the 2022 cohorts against the 2026 cohorts; summer and fall 2025 against the 2026 cohorts; and the 2022 cohorts against fall 2024 and spring 2025. A five-gram's share in a window is the fraction of the window's reports that contain it. It is listed only if at least 25 reports of the later window contain it. Five-grams in the project's assignment text are removed. So are five-grams used by more than half of the reports in any one cell of either window. The 25 largest rises in share are kept. The audit writes shares only, never report text.

### 2.12 Changepoints

Each term-level series is fitted by weighted least squares over its fourteen points. A share series is weighted by the number of reports in each term. The excess series has equal weights. Every break position that leaves at least three terms on each side is tried with two models: a slope change and a level shift. The best break of each model is compared with a straight line without a break. The comparison uses the Bayesian information criterion (BIC), a fit score that penalises extra parameters: 2 parameters for the line, 4 for a break model. The difference ΔBIC is BIC(no break) − BIC(break). The preferred model is the one with the larger positive ΔBIC; if neither is positive, no break is identified. For a share series, the interval for the break position comes from 2,000 resamples of documents within terms [method.changepoint_reps], as the 2.5th and 97.5th percentiles. For the excess series, it comes from a wild bootstrap of the residuals, in which each term's residual is randomly re-signed.

## 3. Declared design choices in Project 6

### 3.1 Splitting a report into indicator sections

The assignment asks each student to describe several technical indicators, each in its own section. When the extractor looks for section headings, it skips empty lines, figure and table captions, and lines that hold only a page number. It looks for three kinds of headings:

- numbered subsection headings: a line that starts with a number pair, such as "3.2 Relative Strength Index (RSI)", with at most 91 characters of text after the number. Headings with the same first number form one group, so "3.1" to "3.5" are one candidate split;
- lines that start with "Indicator N", optionally after a number, with at most 90 characters after it. These form one group;
- other heading-like lines, which form one group. Such a line has at most 80 characters and 10 words, starts with a capital letter, does not end in a full stop, comma, semicolon or colon, and contains at least one lexicon match.

Only a group of 3 to 9 headings can be the split. Among the numbered and "Indicator N" groups, the extractor keeps the group with the most headings that contain a lexicon match. A tie goes to the group whose size is nearest to five, and then to the group that comes first in the report. If no such group qualifies, or the best group names no indicator, the extractor tries the heading-like group by the same rule. If that also fails, the report counts as not segmented, and no design comes from it. A section's body is the text between its heading and the next heading of the group. The body of the last section is at most 119 lines long.

### 3.2 Matching indicator names

Appendix A lists the lexicon of indicator names. For each section, the extractor searches the heading (up to 240 characters). Only if the heading has no match does it search the first 800 characters of the section body. The rules are:

- Matching ignores case.
- A space in a lexicon form matches any run of spaces, slashes or hyphens.
- A match must not be next to another letter.
- Within one lexicon entry, longer forms are tried first.
- The generic "moving average" entry is dropped when any other entry matches the same text.
- Of the remaining matches, the one that starts earliest wins. If two entries match at the same position, the key that comes first in alphabetical order wins. So a heading "Stochastic RSI" counts as the listed stochastic oscillator, not as the off-list stochastic RSI.

Each section yields at most one indicator, even when it names several. A segmented section with no match is unnamed.

### 3.3 Listed indicators, free choices and composites

The assignment gives a closed list of indicators. The listed keys are Bollinger Bands, the simple moving average (SMA), the exponential moving average (EMA), moving average convergence/divergence (MACD), the relative strength index (RSI) and momentum. The rest of the list is the rate of change (ROC), the stochastic oscillator, the commodity channel index (CCI) and the percentage price oscillator (PPO). The weighted moving average (WMA) and the double, triple and generic moving averages also count as listed, under the assignment's list of moving averages. At most two indicators may come from the named subset of SMA, Bollinger Bands and RSI. A report uses a free choice when at least one of its indicators is off the list. Off-list indicators are the "other" entries in Appendix A. A report defines a composite when a section heading contains one of these words: golden cross, death cross, crossover, cross over, crossing, combined, composite, hybrid or custom. Since summer 2025, the assignment grades only the first five indicators, but the extractor does not stop at five.

### 3.4 Extraction health

Three series check that the extraction works equally well in every term. They are the share of reports that are segmented, the number of named indicators per segmented report, and the share of sections that are unnamed. The paper's Figure 3 shows them.

### 3.5 Validation

A stratified sample of 42 reports was drawn, three per term [extract.sampled], with extra weight on reports that mention an off-list indicator. The coding sheet showed each report's extracted headings but not the machine's indicator labels. The first author coded 33 reports [extract.reports]; 8 were unusable and 1 was not coded. Precision is true positives over all machine positives, and recall is true positives over all human positives. The scores were precision 0.952, recall 0.963 and F₁ 0.958 [extract.precision, extract.recall, extract.f1]. Because one person coded the sample, there is no inter-rater agreement.

### 3.6 Shares and intervals

For each listed indicator, its share in a term is the number of segmented reports that name it, divided by the number of segmented reports. The free-choice and composite shares use the same denominator. Intervals are Wilson score intervals with z = 1.96. The pooled contrast adds the counts and the denominators over the 2022 cohorts and over the 2026 cohorts. The trend t-statistics are the slope divided by its standard error, from the weighted line of Section 2.12.

### 3.7 Designs and effective design diversity

A design is the sorted set of all lexicon keys, listed and off-list, that a segmented report names. Two sections that name the same key count once. For example, two simple moving averages with different windows give the single key sma. A report with no named indicator has no design. For the trading replay, meaning the re-run of each design as a trading strategy in Section 5, the file `replay/designs.json` lists each term's designs with their numbers of students. Each student contributes one design per term, so the share of a design is the share of the term's students who reported it. The number of distinct designs is the number of different sets in the term. Effective design diversity, meaning the number of equally common designs that would give the same concentration, is the inverse Simpson index, that is, 1 / Σ wᵢ², where wᵢ is the share of design i. Its interval comes from 500 multinomial resamples of the term's students across designs, with the 2.5th and 97.5th percentiles.

### 3.8 Mention counts without splitting

As a check that needs no splitting, count the raw mentions of each indicator in every Project 6 and Project 8 report. Matching ignores case and must not touch another letter. The patterns are "rsi" or "relative strength index", "sma" or "simple moving average", "macd" or "moving average convergence", and "cci" or "commodity channel index". The result is the share of reports that mention RSI more often than SMA.

### 3.9 What the extraction does not record

The extraction records only which indicators a report names. It does not record:

- an indicator's window or any other parameter;
- the buy or sell thresholds that a student describes;
- how a student combines indicators into signals;
- any result that a student reports.

The trading replay therefore does not re-run a student's own strategy. It gives each indicator the fixed window in Appendix B, and its learner finds its own thresholds in the training data (Section 5.4).

## 4. Accepted answers, grades and the specification audit

### 4.1 Project 8 accepted benchmark values

The assignment defines a benchmark. The paper accepts its value under three definitions: the report definition, the zero-cost convention and the autograder's sell-on-last-day definition [correct.benchmark_hold, correct.benchmark_hold_nocost, correct.benchmark_sell]. A report states an accepted value if it contains a number that agrees with any of the three to four decimal places, that is, within ±0.00005. The raw share uses all Project 8 reports. The conditional share uses only reports that quote at least one six-decimal number, matched by the pattern `-?\d\.\d{6}(?!\d)`.

### 4.2 Project 6 optimal-strategy value

The Project 6 theoretically optimal strategy has one correct return [p6.tos_value]. A report states it if any number in the report has significant digits that begin with the first five significant digits of the correct value. Numbers are found with the pattern `-?\d[\d,]*\.\d{1,8}`. Because the comparison uses significant digits, a value written as a percentage also counts.

### 4.3 Difference-in-differences contrasts

Both contrasts compare the change from spring 2025 to summer 2025, the term in which Project 8 added its six-decimal rule:

- [p6.did_precision] is the change in the Project 8 six-decimal share minus the change in the Project 6 six-decimal share.
- [p6.did_accuracy] is the change in the Project 8 accepted-value share minus the change in the Project 6 optimal-value share.

These contrasts have no interval, and they assume parallel trends.

### 4.4 Positive control

For each report that states an accepted value, find the share of its stated accepted values that at least one other report in the same term also states. The positive control is the mean of these shares in a term. It is 100% in the last term.

### 4.5 Full-credit shares

Grades come from the course's grading workbooks. These are protected student records and are not shared. The script reads no name, e-mail or identifier column. The components are the report scores of Projects 1, 3, 6 and 8 and the code scores of Projects 3 and 8. A student is at full credit on a component if the student lost no points under the rubric. Shares are computed per term. A year's value is the unweighted mean of its term shares. The authors teach and grade the course, so these grades are not independent of the authors, and grader drift cannot be excluded.

### 4.6 Specification audit

Seven clauses govern what the paper measures:

- Project 6: the free-choice rule.
- Project 6: the rule of at most two indicators from SMA, Bollinger Bands and RSI.
- Project 6: the rubric penalty for fewer than five distinct indicators.
- Project 6: the list of moving averages.
- Project 8: the buy-and-hold benchmark definition.
- Project 8: the buy-first, sell-on-last-day definition.
- Project 8: the six-decimal reporting rule.

For spring 2022 to fall 2023, the clauses were checked on the public course pages and recorded by hand. For spring 2024 to summer 2026, they were checked in the assignment files issued to students. In those files, whitespace is collapsed, and each clause must appear word for word as a substring. To compare whole instructions between terms, the audit uses the Jaccard index, meaning the number of shared five-grams divided by the number of distinct five-grams in either term. Each term is compared with the term before it and with the first term.

## 5. Trading replay

The replay, meaning the re-run of each declared design as a trading strategy, asks how each design would trade under one standard implementation. It scores the design choice, not the student's code or grade. Because the extraction keeps only the indicator names (Section 3.9), every design uses the same windows and the same learner.

### 5.1 Prices and periods

- Prices are daily adjusted closes from the course's price files, in `replay/prices`. The stock is JPMorgan Chase (JPM), the stock that Project 8 assigns.
- The trading calendar is the set of trading days of the S&P 500 index fund (SPY). Missing prices are filled forward, then backward.
- Open, high and low are scaled to the adjusted-close basis, and volume is adjusted in the opposite direction.
- Training uses 1 January 2008 to 31 December 2009. The test uses 1 January 2010 to 31 December 2011, with no further tuning.
- The frame starts 90 SPY trading days before 2008, so that every indicator has history at the start of training.

### 5.2 Features

A design is turned into one feature column per indicator. Appendix B gives the formula and window of each of the 34 implemented indicators. An indicator in a design that is not implemented is left out of the features. Such indicators cover 0.5% of indicator use. Infinite values become missing. Missing values are filled forward, then backward, then with zero. Each column is standardised with the mean and standard deviation of the training period; a zero standard deviation is replaced by one.

### 5.3 Labels

The forward return of a day is the adjusted close 10 trading days later, divided by today's close, minus one [crowd.label_horizon]. The threshold is the 2% move [crowd.label_threshold] plus the assignment's market-impact rate of 0.005, that is, ±2.5%. A day is labelled +1 (buy) above +2.5%, −1 (sell) below −2.5%, and 0 otherwise. Only training days whose 10-day window ends by 31 December 2009 are used, so no label sees a test-period price.

The quantile-label variant sets the thresholds at the 37.6th and 61.0th percentiles of those training forward returns. It was added after inspection. The fixed threshold suits JPM's volatility in the 2008 crisis but leaves calmer stocks with few buy and sell labels. With these percentiles, every stock gets JPM's split of labels.

### 5.4 Learner

The learner is a bag of 20 random trees [crowd.bags]:

- Each tree is trained on a bootstrap sample of the training rows, drawn with replacement.
- At each node, the tree picks a random feature and two different random rows. It splits at the mean of their two feature values. If the split leaves one side empty, it tries again, up to 10 times. If all ten tries fail, the node becomes a leaf.
- A node becomes a leaf when it holds 5 rows or fewer [crowd.leaf_size] or when all its labels agree. A leaf predicts its majority label; a tie goes to the lowest label.
- The bag predicts by majority vote over its trees. Ties go to the first label in the order −1, 0, +1.

Each run of a design's learner starts a new NumPy `default_rng` generator with the run's seed. The bootstrap samples and the split choices change with the seed, and so do the design's trades, so one run is one draw from many possible results. One draw is mostly noise: computed from one draw's paths alone, with the observed student weights, the spring contrast (late minus early ensemble Sharpe, Section 5.11, step 13) ranges from −0.551 to +0.021 over the 40 draws [replay.single_min, replay.single_max], while the mean paths give −0.204 [outcome.contrast]. Each design is run with learner seeds 1 to 20, and its replay path is the mean of its daily returns over the draws. JPM with fixed labels, the run that gives the per-term statistics, the spring contrast and breadth, has seeds 1 to 40, because the precision rule of Section 5.11, step 18, added seeds 21 to 40. Every statistic in Sections 5.6 to 5.9 is computed from these mean paths. Section 5.7 gives the effect on the intervals, and Section 6 says when this choice was made.

### 5.5 Trading and returns

On each test day, the position is the predicted label times 1,000 shares: −1,000, 0 or +1,000. A trade is the change in position, and the first test day trades into the first position. The portfolio starts with $100,000 in cash. Trades are valued as the autograder values them, with zero commission and zero market impact. The portfolio value is cash plus shares held times the adjusted close. Daily returns are the day-to-day changes in portfolio value, with the first day at zero. The Sharpe ratio, meaning the annualised ratio of mean daily return to its standard deviation, is √252 × mean ÷ standard deviation. The standard deviation here is the population form, which divides by n. The risk-free rate is zero, and a series with zero standard deviation scores zero. A path with a non-finite value would be dropped; all 1,499 designs [crowd.designs] produced usable paths.

### 5.6 Cohort statistics

A cohort is the students of one term who have a design (Section 3.7). Each student has equal weight, so a design's weight wᵢ is the share of the cohort's students who reported it.

| Statistic | Definition |
|---|---|
| Ensemble return | Weighted mean of the designs' daily returns |
| Ensemble Sharpe | Sharpe ratio of the ensemble return |
| Mean member Sharpe | Weighted mean of the designs' Sharpe ratios |
| Mean pairwise correlation | Pearson correlations between different designs' daily return paths, averaged with pair weights wᵢwⱼ that are scaled to sum to one. A design that never trades has no defined correlation, which counts as zero |
| Effective designs | Inverse Simpson index of the weights (Section 3.7) |
| Diversification ratio | √(weighted mean member variance ÷ ensemble variance), with population variances |

### 5.7 Uncertainty

Each interval has 500 replicates [replay.bootstrap_reps]. A replicate resamples the run's learner draws with replacement, which gives new mean paths, and it resamples each cohort's students across designs with a multinomial draw. The interval runs from the 2.5th to the 97.5th percentile of the replicates. The spring contrast resamples Spring 2022 and Spring 2026 independently and records late minus early ensemble Sharpe. A pooled comparison (Section 5.9) resamples its five terms in the same way. The intervals therefore include the learner's noise. They leave out uncertainty from the market window, and the dependence that retaking students create between cohorts. The Monte Carlo standard error is the part of the uncertainty that comes from using a limited number of draws. It is the standard deviation of the replicates when only the draws are resampled (Section 5.11, step 18). One exception to the intervals: resampling the draws adds noise, and noise lowers a correlation, so the interval of the mean pairwise correlation lies below its estimate. Figure 4 therefore shows the correlation without an interval; the interval stays in the data.

### 5.8 Breadth

Breadth, meaning the number of independent bets, is N / (1 + (N − 1)ρ̄), with ceiling 1/ρ̄. N is the cohort's effective design count, and ρ̄ is its mean pairwise correlation [law.rho_first, law.rho_last]. For Spring 2022, N is 54.6 and ρ̄ is 0.73, so breadth is 1.37 [law.breadth_first]. With one learner draw, the correlation would look much lower (about 0.39), because noise makes designs look independent.

### 5.9 Robustness

- Other stocks: Apple (AAPL), Microsoft (MSFT), Exxon Mobil (XOM), Walmart (WMT) and the health-care company JNJ (Johnson & Johnson), with the same dates and calendar.
- Quantile labels (Section 5.3) for all six stocks.
- Every run uses the mean paths of Section 5.4: 40 learner draws for JPM with fixed labels and 20 for the other runs. The other runs use only the 770 designs of the five pooled terms, because no other design enters a pooled value.
- Each variant pools the 2022 cohorts and the 2026 cohorts. A pooled value is the unweighted mean of the term values. The difference is late minus early, and the percentage change is 100 × difference ÷ early. Each difference has a 95% interval (Section 5.7).
- If the early ensemble Sharpe is below 0.25 in absolute value, the base is near zero.
- If a design's portfolio value is exactly zero on one day, its return on the next day is infinite, and its path is unusable (Section 5.11, step 10). This can happen on another stock when a short position loses all of the starting cash. The replay log gives the number of dropped designs in each run.

### 5.10 Checks and determinism

The simulator must reproduce the assignment's published benchmark values. To check this, it runs the buy-and-hold benchmark of 1,000 shares over both periods before the replay starts. Designs run in parallel processes. Each run depends only on its design, the price frame and the seed, so the results do not depend on the number of processes. With `--seeds 13`, the replay runs one learner draw per design, which is how it worked before the averaging (Section 6).

### 5.11 Order of computation, for exact reproduction

The steps below fix every choice that changes the numbers in the last digits, including the order of each random draw. `replay/replay.py` follows them, and `replay/designs.json` and `replay/prices/` supply its inputs. NumPy and pandas calls are named where they matter.

1. Calendar. Take the dates in SPY's price file from 1 January 2008 to 31 December 2011, both included. Put the 90 SPY dates just before 2008 in front of them.
2. Frame. Read the stock's price file, sort it by date, reindex it to the calendar, then fill missing values forward and then backward. Compute factor = Adj Close ÷ Close. Set close = Adj Close; open, high and low = their column × factor; volume = Volume ÷ factor, with a zero factor giving a missing value. Fill missing values forward, then backward.
3. Features. Take the design's keys in their sorted order and skip any key without an implementation; each remaining key gives one column, in that order. Compute each indicator on the whole frame with pandas, replace infinite values with missing values, then fill forward, then backward, then with zero.
4. Scaling. Training rows are the frame dates from 1 January 2008 to 31 December 2009, and test rows are the dates from 1 January 2010 to 31 December 2011. For each column, take the pandas mean and the pandas standard deviation (n − 1 form) over the training rows; replace a standard deviation of zero with one. Scale every row as (value − mean) ÷ standard deviation.
5. Labels. The forward return of a row is close 10 rows later ÷ close − 1, and the row's end date is the date 10 rows later. A training row is eligible when its end date exists, is not after 31 December 2009, and its forward return is finite. Fixed labels compare every forward return with ±0.025. Quantile labels use thresholds from `numpy.quantile(eligible forward returns, [0.376, 0.610])`, with NumPy's default linear interpolation. A row whose forward return is missing gets label 0.
6. Learner. For each design and each learner seed s of the run (1 to 40 for JPM with fixed labels, 1 to 20 for the other runs), create `rng = numpy.random.default_rng(s)`. Let n be the number of eligible training rows. For each of the 20 trees, in turn: draw `idx = rng.integers(0, n, size=n)` and build the tree from rows `idx`, in that order, with the same `rng`.
7. Tree. A node with 5 rows or fewer, or with one label only, is a leaf with the most common label, where a tie goes to the lowest label. Otherwise, repeat up to 10 times: `f = rng.integers(number of features)`; `pair = rng.choice(number of node rows, size=2, replace=False)`; split = mean of the two values of feature f; a row goes left when its value is at most the split. Stop at the first try that sends rows both ways. If no try does, the node is a leaf. Build the left subtree completely before the right subtree. Both keep their rows in order.
8. Prediction. A test row goes left at a node when its value is at most the split. The design's label is the label with the most votes among the 20 trees; a tie goes to the first label in the order −1, 0, +1.
9. Portfolio. On each test day, the position is label × 1,000 shares. Trades are the day-to-day changes in position, and the first test day trades into the first position. With trades t and adjusted close c, the cash is 100,000 plus the running sum of −(t × c), and the value is the cash plus c times the running sum of t. The daily return is pandas `pct_change()` of the value, with the first day set to zero.
10. Designs and mean paths. Each run backtests every distinct design in `designs.json`, in sorted order, once with each learner seed (step 6). JPM with fixed labels uses all designs; the other runs use the designs of the five pooled terms (Section 5.9). A path is usable if it covers every test day and every return is finite. Put the paths in an array of draws × designs × days, with zero in place of an unusable path. For draw weights w (one weight per draw), a design's mean path is `numpy.tensordot(w, paths, axes=1)` divided by the sum of w over the draws in which the design's path is usable. A design with no usable draw is unusable. The mean paths of the run use w = 1 for every draw.
11. Cohort statistics. Visit the terms in calendar order. Within a term, keep the designs in the order of `designs.json` and drop unusable ones. Stack their mean paths into a matrix with one row per design, and set w = each design's students ÷ the total students of the kept designs. Compute the statistics of Section 5.6 with `numpy.corrcoef` for the correlations, with missing values set to zero, and with population standard deviations and variances.
12. Cohort intervals. Create one `rng = numpy.random.default_rng(13)` for the whole run. For each term, in calendar order, first make the crowd-size draws, which the paper does not report. For each size in 1, 2, 5, 10, 25, 50, 100, 200 and 400, draw 200 times `rng.choice(number of designs, size=size, replace=True, p=w)`. Then draw 500 times `rng.multinomial(total students, w)`. Draw b gives the new weights of replicate b, divided by their sum. In replicate b, compute the ensemble Sharpe, the mean pairwise correlation and the inverse Simpson index from these weights and from the mean paths of replicate b (step 17), with the correlation matrix of those paths. The interval is the 2.5th and 97.5th percentiles of the 500 values.
13. Spring contrast. Create a new `rng = numpy.random.default_rng(13)`. Draw 500 multinomial weights for Spring 2022, then 500 for Spring 2026, as in step 12. In replicate b, compute the ensemble Sharpe of each term with its b-th weights on the mean paths of replicate b, and subtract the Spring 2022 value from the Spring 2026 value. The interval is the 2.5th and 97.5th percentiles of these differences.
14. Breadth. Use the Spring 2022 and Spring 2026 results of step 11: N is the inverse Simpson index and ρ̄ is the mean pairwise correlation. Breadth is N / (1 + (N − 1)ρ̄) when N > 1, and N otherwise.
15. Robustness runs. Repeat steps 2 to 11 for AAPL, MSFT, XOM, JNJ and WMT with fixed labels, and for the six stocks with quantile labels. JPM with fixed labels uses the run of steps 2 to 11. For each run and statistic, early is the plain mean of the three 2022 term values, and late is the plain mean of the two 2026 term values.
16. Pooled intervals. For each run, create `rng = numpy.random.default_rng([13, 2])`. For each pooled term in the order Spring 2022, Summer 2022, Fall 2022, Spring 2026, Summer 2026, draw 500 times `rng.multinomial(total students, w)`. In replicate b, compute each term's ensemble Sharpe with its b-th weights on the run's mean paths of replicate b; the replicate's difference is the mean of the two 2026 values minus the mean of the three 2022 values. The interval is the 2.5th and 97.5th percentiles of these differences.
17. Draw resample. For a run with K draws, draw `picks = numpy.random.default_rng([13, 1]).integers(0, K, size=(500, K))`. Replicate b's draw weights are `numpy.bincount(picks[b], minlength=K)`, so a draw that is picked twice counts twice, and replicate b's mean paths use these weights in step 10. Runs with the same K use the same 500 draw weights. In a replicate, a design with no usable draw is dropped together with its weight.
18. Monte Carlo standard error. In replicate b, compute the spring contrast, or a pooled difference, with the observed student weights on the mean paths of replicate b. The Monte Carlo standard error is the standard deviation (n − 1 form) of these 500 values. The plan fixed before the run added seeds 21 to 40 if this error for the spring contrast was above 0.03. With seeds 1 to 20 it was 0.034, so JPM with fixed labels has seeds 1 to 40. Because a full second set of 20 draws for every run would not have finished in the time available, an amendment fixed before any averaged result existed limited the extra seeds to that run. The other runs keep seeds 1 to 20, and their intervals include their own Monte Carlo error.

## 6. Choices made after inspection

These choices were made after the authors saw the data. The paper treats its analyses as exploratory. A follow-up study can test them.

- The inverse Simpson index for design diversity. Bootstrap resamples drop rare designs, which makes the exponential of Shannon entropy unstable.
- The endpoint comparisons: spring against spring, with the summer pair as a check.
- The quantile-label variant of the replay.
- The averaging of each design over many learner draws: 20, and 40 for JPM with fixed labels. The submitted paper used one draw, seed 13. After acceptance, a check of 50 seeds showed that one draw is mostly noise, and that seed 13 gave the fifth smallest spring decline of the 50. The averaging, its intervals and the precision rule (Section 5.11, step 18) were written down and committed before any averaged result was computed.
- The 50% cap and the floor of 3. Only the threshold sweep had its reading criterion recorded before it ran.
- One coder validated the extraction, and that coder wrote the lexicon.

## Appendix A. Indicator lexicon

Forms are matched as described in Section 3.2. Listed keys are in the first table. Off-list keys, the "other" group, are in the second.

| Key | Family | Forms |
|---|---|---|
| bollinger | bands | bollinger band percentage, bollinger band percent, bollinger bandwidth, bollinger band, bollinger, bbp, bb%, bb_value, bb value, %b, percent b, percent bollinger |
| sma | moving average | simple moving average, price/sma, price / sma, price-to-sma, price to sma, price over sma, sma ratio, psma, sma |
| ema | moving average | exponential moving average, ema |
| wma | moving average | weighted moving average, wma |
| dema | moving average | double exponential moving average, dema |
| tema | moving average | triple exponential moving average, tema |
| moving_average_generic | moving average | moving average crossover, moving average cross, moving average |
| rsi | momentum | relative strength index, relative strength indicator, rsi |
| momentum | momentum | momentum indicator, momentum |
| roc | momentum | price rate of change, rate of change, roc |
| stochastic | momentum | stochastic oscillator, stochastic indicator, slow stochastic, fast stochastic, full stochastic, stochastic, %k, %d |
| ppo | momentum | percentage price oscillator, percentage price indicator, percent price oscillator, price oscillator, ppo |
| cci | momentum | commodity channel index, cci |
| macd | momentum | moving average convergence divergence, moving average convergence/divergence, moving average convergence-divergence, macd |

| Key | Family | Forms |
|---|---|---|
| obv | volume | on balance volume, on-balance volume, obv |
| mfi | volume | money flow index, mfi |
| cmf | volume | chaikin money flow, chaikin oscillator, chaikin, cmf |
| vwap | volume | volume weighted average price, volume-weighted average price, vwap |
| force_index | volume | elder force index, force index |
| ad_line | volume | accumulation distribution, accumulation/distribution, a/d line, adl |
| pvt | volume | price volume trend, price-volume trend, pvt |
| nvi | volume | negative volume index, positive volume index, nvi, pvi |
| klinger | volume | klinger oscillator, klinger volume oscillator, klinger, kvo |
| eom | volume | ease of movement, emv |
| pvo | volume | percentage volume oscillator, percent volume oscillator, pvo |
| volume_ratio | volume | relative volume, volume ratio, volume oscillator |
| atr | volatility | average true range, atr |
| keltner | volatility | keltner channel, keltner |
| donchian | volatility | donchian channel, donchian |
| ulcer | volatility | ulcer index |
| hist_vol | volatility | historical volatility, realized volatility |
| choppiness | volatility | choppiness index |
| adx | trend | average directional movement index, average directional index, directional movement index, adx, dmi |
| aroon | trend | aroon oscillator, aroon |
| psar | trend | parabolic sar, parabolic stop and reverse, psar |
| supertrend | trend | supertrend, super trend |
| ichimoku | trend | ichimoku kinko hyo, ichimoku cloud, ichimoku, kumo |
| vortex | trend | vortex indicator, vortex |
| trix | trend | trix |
| dpo | trend | detrended price oscillator, dpo |
| hma | trend | hull moving average, hull ma, hma |
| kama | trend | kaufman adaptive moving average, kaufman's adaptive moving average, kama |
| vidya | trend | variable index dynamic average, vidya |
| linreg | trend | linear regression channel, linear regression, regression channel |
| price_channel | trend | price channel, moving average envelope, envelope indicator |
| schaff | trend | schaff trend cycle, stc |
| williams_r | oscillator | williams percent range, williams %r, williams r, %r |
| ultimate | oscillator | ultimate oscillator |
| awesome | oscillator | awesome oscillator, accelerator oscillator |
| tsi | oscillator | true strength index, tsi |
| cmo | oscillator | chande momentum oscillator, cmo |
| stochrsi | oscillator | stochastic rsi, stochrsi, stoch rsi |
| rvi | oscillator | relative vigor index, relative volatility index, rvi |
| kst | oscillator | know sure thing, kst |
| coppock | oscillator | coppock curve, coppock |
| mass_index | oscillator | mass index |
| qstick | oscillator | qstick |
| bop | oscillator | balance of power, bop |
| disparity | oscillator | disparity index |
| elder_ray | oscillator | elder ray, bull power, bear power |
| fisher | oscillator | fisher transform |
| trin | oscillator | arms index, trin |
| mcclellan | oscillator | mcclellan oscillator, mcclellan |
| fibonacci | structure | fibonacci retracement, fibonacci |
| pivot | structure | pivot point |
| zigzag | structure | zigzag, zig zag |
| heikin | structure | heikin ashi, heiken ashi |
| renko | structure | renko |
| fractal | structure | williams fractal, fractal indicator |
| gann | structure | gann |
| alligator | structure | gator oscillator, alligator indicator, alligator |
| zscore | statistical | z-score, zscore |

## Appendix B. Replay indicators

Each indicator is computed on the adjusted price frame. Rolling windows use all the data available at the start of the series (minimum one period). EMA(x, n) is an exponential moving average with span n and no bias adjustment. WMA(x, n) weights the last n values from 1 to n, with the largest weight on the latest day. The standard deviation (SD) is the sample standard deviation over the same window. A zero denominator gives a missing value, which the fill rule in Section 5.2 replaces. The average directional index row uses the directional indicator (DI) and the directional movement index (DX). The feature is the value in the second column.

| Key | Feature | Window |
|---|---|---|
| bollinger | (close − (SMA − 2·SD)) / (4·SD) | 20 |
| sma, moving_average_generic | close / SMA − 1 | 20 |
| ema | close / EMA − 1 | 20 |
| wma | close / WMA − 1 | 20 |
| dema | close / (2E − EMA(E)) − 1, with E = EMA(close) | 20 |
| tema | close / (3E − 3EMA(E) + EMA(EMA(E))) − 1 | 20 |
| rsi | 100 − 100 / (1 + EMA(gains) / EMA(losses)), with EMA smoothing, not Wilder smoothing | 14 |
| momentum | close / close 10 days earlier − 1 | 10 |
| roc | 100 × (close / close 12 days earlier − 1) | 12 |
| stochastic | 100 × (close − lowest low) / (highest high − lowest low) | 14 |
| ppo | 100 × (EMA12 − EMA26) / EMA26 | 12, 26 |
| cci | (typical price − its SMA) / (0.015 × rolling mean of the absolute gap between typical price and its SMA); typical price is (high + low + close) / 3 | 20 |
| macd | (EMA12 − EMA26) − EMA9 of (EMA12 − EMA26) | 12, 26, 9 |
| mfi | 100 − 100 / (1 + rising money flow / falling money flow) | 14 |
| obv | cumulative sum of sign(close change) × volume | none |
| tsi | 100 × EMA13(EMA25(change)) / EMA13(EMA25(absolute change)) | 25, 13 |
| atr | EMA of the true range, divided by close | 14 |
| adx | EMA of DX, where DX = 100 × the gap between +DI and −DI, divided by their sum, and each DI = 100 × EMA of the directional movement ÷ EMA of the true range | 14 |
| williams_r | −100 × (highest high − close) / (highest high − lowest low) | 14 |
| aroon | 100 × (position of the highest high − position of the lowest low) / window | 25 |
| cmf | rolling sum of money-flow volume / rolling sum of volume | 20 |
| bop | (close − open) / (high − low) | none |
| vwap | close / rolling volume-weighted typical price − 1 | 20 |
| volume_ratio | volume / SMA of volume − 1 | 20 |
| ad_line | cumulative close-location multiplier × volume | none |
| zscore | (close − SMA) / SD | 20 |
| trix | 100 × daily change of EMA(EMA(EMA(close))) | 15 |
| hma | close / Hull moving average − 1, where the Hull average is the 4-day WMA of (2 × 10-day WMA − 20-day WMA) | 20 |
| ichimoku | (9-day midpoint − 26-day midpoint) / close | 9, 26 |
| force_index | EMA of (close change × volume) | 13 |
| eom | SMA of (midpoint change × range / volume) | 14 |
| dpo | close − SMA shifted by 11 days | 20 |
| cmo | 100 × (rolling gains − rolling losses) / (rolling gains + rolling losses) | 14 |
