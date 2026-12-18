# GUM Regulatory Update Monitor

Open Monitor.html in Chrome or Edge. No server, keys or installation are needed for the frozen demo. Walkthrough.mp4 is a silent sequence of actual browser captures, held for three seconds per step. Alert digest.pdf shows all High items. Sample digest.txt is an exported single-item example. No message is sent.

## Replay or refresh

In this extracted directory use Python 3.10 or newer.

    python -m pip install requests
    python monitor.py 2026-12-18 --offline
    python audit.py
    python monitor.py

The last command refreshes Monitor.html using the current HKT date. Open or reload the file afterwards. To replay the December window against today's public indexes use python monitor.py 2026-12-18. The returned set can drift. Do not override the archived snapshot. Files use UTF-8.

MPFA and SFC use the public data requests behind their English lists. AMCM uses the English news list. For IA, open the official release index, append dated English paraphrases and www.ia.org.hk links to IA.csv, then rerun. Quote fields containing commas. A manual sample remains partial until reconciled. No authentication or challenge bypass is used.

## Reading the results

Source buttons toggle a filter. Counts on buttons are global. Search portability, check the original, mark reviewed and export the filtered queue. Review state resets on reload. The page prioritises items by High, Medium and Low. A business label is a candidate reviewer, including on irrelevant items. For SFC confirm exposure before routing. Low items can repeat headline wording.

snapshot.json contains dated baseline rows in order of date, source, title, URL, line, rating, summary and action. review.csv preserves desk judgments. audit.py reproduces the baseline counts. monitor.py applies the later changes and notes.json contains selected English rewrites. Future unseen items use rules and title-based summaries. A source error can leave only a partial page. Restore the offline file with the replay command. Do not use this prototype for unattended advice.

## Submission guide

PRD covers product scope, acceptance gates and source links. Flowcharts compares current and proposed operations. Decision record includes the AI prompt log and assumptions. WIP.txt lists development checkpoints in HKT. Time estimate shows the model. Backtest and operations covers errors and rollout.
