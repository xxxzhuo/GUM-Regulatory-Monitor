# GUM Regulatory Monitor

A local regulatory-monitoring prototype for MPFA, SFC, AMCM and IA public notices.

## Main directories

- `V2/`: current replay and live monitoring implementation.
- `Submission/`: frozen assignment submission copy.
- `SourceCheck/`: source availability and text/PDF verification tooling.
- `docs/`: project documentation and operating notes.
- `archive/`: intermediate scripts, data, screenshots and prior releases. Not committed.

## Quick start

Open `V2/Monitor.html` for the frozen replay. To rebuild it:

```powershell
cd V2
python -m pip install -r requirements.txt
python verify.py
python monitor.py 2026-12-18 --offline
```

Live refresh:

```powershell
cd V2
python monitor.py
```

## Scope

This prototype is an artificial decision-support demonstration. It is not an unattended compliance system, does not send messages, and must not be treated as personalized legal or regulatory advice.

IA content remains partially manual because official index access may be blocked. Review all source links and attachments before operational use.
