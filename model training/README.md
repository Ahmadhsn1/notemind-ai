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

## Daily GitHub Actions run

Once this workflow is on the default branch, GitHub retrains the model every
day at 09:17 Pakistan time. Each run prints evaluation metrics in the
Actions log. If the trainer, dataset, or metrics change, the workflow pushes
one updated snapshot to `automation/model-training-results`. The snapshot
contains metrics and hashes of the two training inputs. The trained weights
stay in the runner's temporary directory.

Use **Actions → Daily model training → Disable workflow** to pause the
schedule. Re-enable it or use **Run workflow** to start a run manually.
