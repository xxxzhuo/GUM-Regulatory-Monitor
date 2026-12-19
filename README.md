# GUM Regulatory Intelligence

[Interactive demo](https://101.200.156.166/gum/demo) · [Reviewer login](https://101.200.156.166/gum/) · [Platform setup](Platform/README.md)

Review public updates from MPFA, SFC, IA and AMCM. The English replay includes 44 text-based assessments and 23 IA records awaiting source verification. Open **demo.html** offline or run **Platform/Start.cmd** on Windows. On Linux use Python 3.12, install Platform/requirements.txt and run python Platform/app.py.

The live platform supports source collection, model-assisted review, evidence checks, manual approval and email delivery. In Alert Digest, choose a publication date range and Email digest to send AI results without prior approval. Enter your address and save the preview before sending. Credentials are excluded. Copy Platform/.env.example to Platform/.env for your local installation.

The historical folders below describe the first prototype. Use Platform for the current application.

---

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
