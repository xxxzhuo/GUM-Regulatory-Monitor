# GUM Regulatory Monitor · V2

Extract the ZIP before opening files. Start with Monitor.html in Chrome or Edge. No installation, account or internet connection is needed for the replay. Walkthrough.mp4 is a 96-second captioned recording of the browser workflow.

## Try a decision

1. Choose High and search portability. Compare the event date with the publication date and read the eligibility excerpt. Original opens the regulator site.
2. Select Escalate. Filter by Escalated and export the draft. This is a local flag. No message is sent. Click the status again to undo it. Reset clears filters only. Browser storage depends on local file permissions.
3. Try ORSO, then IA. The first has body evidence. The second uses a manual sample. Confirm exposure before relying on business tags, especially SFC.
4. Search account information to inspect a baseline miss. Open Backtest and operations.pdf for the other failures and rollout plan.

## Reading guide

- PRD.pdf and Flowcharts.pdf describe the decision, source links and target workflow.
- Alert digest.pdf shows three High notices and one Medium example. Sample digest.txt is an actual single-item export.
- Decision record.pdf contains prompts, revisions and assumptions. WIP.txt records agent checkpoints.
- Time estimate.pdf compares workloads. timing.csv is a blank measurement sheet. No staff trial took place.
- snapshot.json and review.csv preserve the initial 49 records and AI-assisted reference labels. comparison.csv contains the revised replay. earlier.csv and challenge.csv contain additional MPFA and SFC cases. Join on URL.
- The release remains a shadow pilot. No unattended compliance use, automatic delivery or personalised advice.

## Reproduce from this folder with Python 3.10+

    python -m pip install -r requirements.txt
    python audit.py
    python verify.py
    python monitor.py 2026-12-18 --offline
    python monitor.py

The last command creates Live.html with the current Hong Kong date. Use python monitor.py 2026-12-18 to check current public lists for the replay window. Indexes can drift. Offline replay is pinned to the supplied window. verify.py rebuilds Monitor.html and comparison.csv. audit.py reports only baseline results.

MPFA and SFC use public English list requests. AMCM uses English news. Each request reads one page per list or year. Check the oldest date, missing attachments, empty results and language coverage manually. IA requests encountered a challenge. Review its official releases and circulars directly and append dated English release paraphrases with official links to IA.csv. Five selected releases cannot establish coverage.

## Analysis boundaries

Rules screen titles. Selected titles use AI-assisted notes. Seven priority MPFA records have short body excerpts in evidence.json. Live mode checks the normalized text hash before reusing them. A mismatch requires manual verification. Direct MPFA PDF responses support text extraction from the first 12 pages. Linked attachments, scans, dynamic detail pages and complete amended-document monitoring remain outside this build.

Optional experiment with an already installed local Ollama model. Set LOCAL_MODEL to the installed model name and run python monitor.py 2026-12-18 --ai. The connector sends priority MPFA text only to the loopback endpoint. It checks a contiguous quote and numeric consistency. It cannot validate meaning. Drafts appear separately and stay out of exports. The shipped replay needs no model. Only fixtures were tested for this feature.

Review flags are local browser state, never evidence of formal approval. No private client data belongs in the tool.
