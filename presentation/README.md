# Presentation

Format: **10 minutes of presentation, then 10 minutes of Q&A.**

| File | What it is |
|---|---|
| [`../report/Persistence_Detection_Slides.pptx`](../report/Persistence_Detection_Slides.pptx) | The deck: 11 talk slides, a "Questions?" slide, and 6 backup slides (B1–B6) for Q&A. Speaker cues are in the notes. |
| [`Persistence_Detection_Slides.pdf`](Persistence_Detection_Slides.pdf) | The same deck as a PDF, in case the room's PC has no PowerPoint. |
| [`PRESENTER_SCRIPT.md`](PRESENTER_SCRIPT.md) | Word-for-word script with per-slide timings, speaker split, and a rehearsal checklist. |
| [`QA_PREP.md`](QA_PREP.md) | Numbers cheat sheet plus ~40 likely questions with short answers. |
| [`DEMO.md`](DEMO.md) | Optional live-demo runbook (inotify catching a `.bashrc` implant), with fallbacks. |
| [`../report/Persistence_Detection_Report.docx`](../report/Persistence_Detection_Report.docx) | The full written report (IEEE style). |
| [`../results/final_run/`](../results/final_run/) | The data every number comes from. |

## Backup slides (jump in slideshow: type the number, press Enter)

| Backup | Slide # | Use it when asked about |
|---|---|---|
| B1 Techniques, ATT&CK IDs, paths, evasive variants | 13 | "Why these six?", "what were the evasive paths?" |
| B2 How one trial runs | 14 | Methodology, how latency/detection is measured |
| B3 Latency per technique | 15 | "Why is auditd slower for cron?" |
| B4 Bugs we found and fixed | 16 | "What was hard?", "how do we trust the results?" |
| B5 Limitations | 17 | Any "what are the weaknesses" question |
| B6 Live demo | 18 | Only if asked and the VM is ready |

## Rebuilding the deck

Numbers are computed from `results/final_run/` by `report/stats.py`, so the
slides can't drift from the data:

```bash
cd report
pip install python-pptx matplotlib
python figures.py        # only if the data changed
python build_slides.py
```
