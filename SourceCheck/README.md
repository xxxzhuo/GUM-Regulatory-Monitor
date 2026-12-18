# Source verification · 18 December 2026 HKT

Scope is 18 September to 18 December 2026 inclusive, partial final day. Run python SourceCheck/check.py 2026-12-18 from the project root with the V2 dependencies installed. Keep SourceCheck next to V2. Only audit metadata and text digests are retained by the checker. The original V2 archive and frozen labels are unchanged.

|English source|Index results|Body checks|PDF first pages|
|---|---:|---:|---:|
|MPFA press releases|14|14|No direct PDF links identified inside the article selector|
|SFC circulars|15|15|4 of 4 listed appendices|
|AMCM English news|15|15|12 of 12 fileInfo links|
|IA releases|Blocked|Unverified|Unverified|

An OK notice means at least 100 normalized characters were extracted. An OK attachment requires a PDF signature, parser success and text on page one. Hashes cover this text only. These are access checks, not factual validation. One page per listing request. Other channels, translations, indirect attachments and total publication coverage remain unverified.

SFC uses an HTML shell for both notices and appendix links. The public circular content response contains html. The appendix endpoint returns a PDF. AMCM sends content and fileInfo with the English list. MPFA serves article HTML directly after its public listing request.

IA returned HTTP 403 from Cloudflare for the index in both requests and Chrome. The circular list and sitemap also returned 403 via requests. The exact rule is unknown. No IA CSV rows enter the live counts. Two additional paraphrased search leads are in IA-candidates.csv. Confirm independently before importing. Treat failures as missing coverage. Ask IA for a supported feed or subscription access if automated access remains unavailable.
