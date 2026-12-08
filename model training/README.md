# NoteMind tag suggestion baseline

Train a multinomial Naive Bayes model to predict one topic tag from English
note text. This experiment runs independently of the app and its Gemini
integration. It requires Python 3.10 or newer and uses the standard library.

From the repository root:

```sh
python3 'model training/train.py'
```

The script writes the trained weights to `artifacts/model.json` and the
evaluation to `artifacts/metrics.json`, both relative to this folder. Use
`--dataset` and `--output` to override the input CSV and output directory.
Keep private datasets and models trained on them outside the repository.

| First run | Result |
| --- | ---: |
| Training notes | 16 |
| Held-out notes | 12 |
| Accuracy | 75% |
| Majority-class accuracy | 25% |
| Macro F1 | 0.748 |

The bundled CSV contains 28 synthetic notes across four tags. The held-out
notes exercise the pipeline, and some share vocabulary with the training
notes. These scores measure only the synthetic split. Before considering
integration, evaluate on a larger, independently labeled and authorized
dataset that reflects the notes and tags the app actually sees.

The CSV format is `split,tag,text`. Use `train` or `test` for the split,
and include each tag in both splits. The trainer rejects identical notes
after tokenization to catch exact duplicates across the split.

## GitHub Actions schedule

| Trigger | When | What happens |
| --- | --- | --- |
| Schedule | Daily at 09:17 Pakistan time (04:17 UTC) | Train and evaluate from the default branch |
| Pull request or push to main | When the workflow or training folder changes | Validate the proposed or merged change |
| Manual dispatch | When a maintainer selects **Run workflow** | Repeat the check on the selected ref |

Each run uses Python 3.12 and the bundled synthetic dataset. Open the run's
**Summary** to see the metrics. Download **notemind-training-evaluation** for
the JSON report with the source commit, trigger, and training input hashes.
The report expires after 30 days. The runner keeps the model weights
temporarily. The workflow uses read-only repository access and publishes its
reports through Actions.

GitHub schedules can be delayed or dropped. In public repositories, scheduled
workflows are disabled after 60 days without repository activity. If a run is
missing, check the workflow status and use **Run workflow** to verify the
pipeline. To pause scheduled evaluation, disable the workflow in Actions.

## Training roadmap

1. **After rollout.** Verify the first run on the default branch and the first
   scheduled run. Compare the metrics with the table above and confirm that
   the artifact contains only the evaluation report. Repeat runs with the same
   inputs should yield the same metrics.
2. **During the first week.** Review mislabeled and ambiguous examples, agree
   on the tags and labeling rules, and identify a representative, authorized
   corpus. Keep private notes, datasets, trained weights, and credentials out
   of this public workflow and repository.
3. **Once labeled data is ready.** Freeze a held-out set. Split related notes
   by source or group to reduce leakage. Use a separate validation set for
   tuning. Compare the candidate with the majority baseline and the existing
   classifier on the same holdout. Record macro F1, per-tag precision and
   recall, class counts, and common errors. Set acceptance criteria before
   viewing the final test results.
4. **After evaluation passes.** Consider a separate app-integration change.
   Start with opt-in tag suggestions, keep the Gemini path available, and
   document how to disable the new classifier. Require an explicit release
   decision before shipping a candidate model.

Dataset authorization, label review, and release approval require a maintainer.
The scheduled workflow handles fitting, evaluation, and reporting automatically.

## Public intent benchmarks (December 2026)

A separate GitHub Actions workflow fits multinomial Naive Bayes intent
classifiers using two public datasets. The classifiers predict dataset intent
labels, such as calendar operations. NoteMind's four-tag classifier is the
separate experiment described above. The app's tagging pipeline is unaffected.

| Dataset | Upstream source | Published scope |
| --- | --- | --- |
| MASSIVE 1.1 | [Alexa AI / Amazon Science](https://github.com/alexa/massive), FitzGerald et al., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Over one million utterances across 52 languages |
| CLINC150 | [Larson et al. / UCI Machine Learning Repository](https://doi.org/10.24432/C5MP58), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 23,700 language samples, including out-of-scope examples |

CLINC150 uses the upstream in-scope partitions from a pinned revision. MASSIVE
uses the versioned original data archive. The script normalizes text for exact
deduplication and gives held-out splits precedence. Reports record source
hashes, remaining row counts, accuracy, macro F1, and per-intent scores. Raw
source data stays on the runner. Each successful run publishes its trained
model and metrics as a 30-day Actions artifact.

The campaign runs at 09:37 PKT (04:37 UTC) daily from December 9 to 22, 2026.
Each day trains both datasets from scratch with that day's preset configuration.
Days 1–7 use word unigrams and bigrams. Days 8–14 use character trigrams and
four-grams. Each feature configuration cycles through seven smoothing values.
Days 1–13 report validation results. Day 14 reports held-out test results for
the configuration defined for that day.
Use **Actions → Public corpus training → Run workflow** to retry a missed day
by entering its campaign day. The date guard prevents future scheduled fitting
outside the December 2026 campaign. Relevant pushes and pull requests run day 1.
