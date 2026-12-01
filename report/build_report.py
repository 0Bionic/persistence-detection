"""Build report/Persistence_Detection_Report.docx (IEEE-style, two columns).

Numbers come from report/stats.py (results/final_run/); figures from
report/figures.py. Run with a Python that has python-docx installed.
"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

import stats

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
FONT = "Times New Roman"

L = stats.latency()
R = stats.resources()
F = stats.false_positives()
V = stats.alert_volume()
E = stats.evasion()
D = stats.detection()


def s(ms):
    return ms / 1000


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = Inches(0.75)
sec.top_margin = sec.bottom_margin = Inches(0.8)

st_normal = doc.styles["Normal"]
st_normal.font.name = FONT
st_normal.font.size = Pt(10)
st_normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
st_normal.paragraph_format.space_after = Pt(4)


def set_cols(section, n, space=360):
    pr = section._sectPr
    for c in pr.findall(qn("w:cols")):
        pr.remove(c)
    cols = OxmlElement("w:cols")
    cols.set(qn("w:num"), str(n))
    cols.set(qn("w:space"), str(space))
    pr.append(cols)


def para(text="", bold=False, italic=False, size=None, align=None, after=None, before=None, keep=False):
    p = doc.add_paragraph()
    if text:
        r = p.add_run(text)
        r.bold, r.italic = bold, italic
        r.font.name = FONT
        if size:
            r.font.size = Pt(size)
    if align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "j":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    if before is not None:
        p.paragraph_format.space_before = Pt(before)
    if keep:
        p.paragraph_format.keep_with_next = True
    return p


def body(text):
    """Justified paragraph; **x** marks bold, _x_ marks italic (no nesting)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Inches(0.2)
    import re
    for tok in re.split(r"(\*\*.+?\*\*|__.+?__)", text):
        if tok.startswith("**"):
            r = p.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("__"):
            r = p.add_run(tok[2:-2]); r.italic = True
        else:
            r = p.add_run(tok)
        r.font.name = FONT
    return p


def h1(text):
    para(text.upper(), bold=True, size=10, align="c", before=8, after=3, keep=True)


def h2(text):
    para(text, bold=True, size=10, before=4, after=2, keep=True)


def caption(text):
    p = para(text, size=8.5, align="c", after=6)
    return p


def figure(name, caption_text, width=3.35):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(1)
    p.add_run().add_picture(str(FIG / name), width=Inches(width))
    caption(caption_text)


def shade(cell, hex_):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_)
    tcPr.append(shd)


def table(header, rows, widths, caption_text, size=8):
    para(caption_text, size=8.5, align="c", after=2, keep=True)
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size); r.font.name = FONT
        shade(c, "E7E6E6")
    for ri, row in enumerate(rows, 1):
        for ci, val in enumerate(row):
            c = t.rows[ri].cells[ci]
            c.text = ""
            r = c.paragraphs[0].add_run(str(val)); r.font.size = Pt(size); r.font.name = FONT
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0)
    para("", after=4)
    return t


# ---------------------------------------------------------------- title block
para("Detecting Linux Persistence Techniques: Baseline Diffing, inotify and auditd Compared",
     bold=True, size=20, align="c", after=6)
para("Muhammad Hamza Bin Tariq and Raghib Ahmed", size=11, align="c", after=0)
para("Applied OS, Cyber Defense and AI Agents, Section L4", italic=True, size=10, align="c", after=8)

# two-column body begins in a new continuous section
from docx.enum.section import WD_SECTION
body_sec = doc.add_section(WD_SECTION.CONTINUOUS)
set_cols(body_sec, 2)

# ------------------------------------------------------------------- abstract
p = body(
    "**Abstract**—An attacker who gets onto a Linux machine usually wants to stay there, and most ways of doing so "
    "(cron entries, systemd user units, shell rc files, SSH authorized keys, XDG autostart entries and "
    "/etc/ld.so.preload) work by editing files the system already runs. We built harmless implants for all six "
    "techniques and three file-level defenders that watch for those edits: periodic baseline hashing, inotify "
    "watches, and auditd rules. On an Ubuntu 24.04 VM we measured coverage and latency (180 plants), false positives "
    "on ordinary admin activity, resource cost, and evasion. With the right watch paths, all three detectors caught "
    "all 180 plants. They differ in speed: inotify alerted after a median of "
    f"{L[('inotify', None)]['median']:.0f} ms, auditd after {L[('auditd', None)]['median']:.0f} ms, and baseline "
    "diffing after almost exactly one scan interval (4.4, 29.4 and 59.4 s for 5, 30 and 60 s). None told benign edits "
    "from implants: each raised the same 40 false positives. Placing an implant at a path the detectors were not "
    "told about defeated all three (0 of 40 trials each). An implant removed before the next scan escaped baseline "
    "diffing for three of the six techniques (0 of 90) while inotify and auditd caught all 180. We also report two "
    "bugs in our detectors and one in our evasion experiment, found and fixed along the way."
)
p = body("__Keywords\u2014Linux persistence, intrusion detection, inotify, auditd, file integrity monitoring, MITRE ATT&CK.__")

# -------------------------------------------------------------- introduction
h1("I. Introduction")
body(
    "After an attacker gains access to a system, they typically want to keep it across logouts and reboots. This is "
    "the Persistence tactic (TA0003) in MITRE ATT&CK [1]. On Linux, most persistence techniques create or modify a "
    "file that some part of the system executes automatically, such as a crontab, a unit file or a line in "
    "~/.bashrc. That leaves a trace on disk, so a defender can look for it."
)
body(
    "There are several ways to look, and they work very differently inside the OS. A polling detector reads the "
    "disk on a timer. An event-driven detector asks the kernel to report changes as they happen, either through "
    "inotify [2] or through the audit subsystem [3]. We ask three questions. Which of six common techniques does "
    "each detector catch, and which escape it? How do the detectors compare in latency, false positives on normal "
    "administration, and CPU, memory and disk cost? And how do they hold up against an attacker who knows how they "
    "work?"
)

# ------------------------------------------------------------------- methods
h1("II. Methods")
h2("A. Environment")
body(
    "All experiments ran in one Ubuntu 24.04.4 LTS virtual machine (VMware, kernel 7.0.0-44-generic, x86-64, 2 CPUs, "
    "3.8 GiB RAM). The VM was prepared by setup.sh, which installs the tools, enables cron, auditd and sshd, and "
    "sets up passwordless SSH to localhost. Every timestamp comes from the same host clock "
    "(nanosecond epoch time), so planting and alert times are directly comparable."
)
h2("B. Persistence implants")
body(
    "Each technique is a small script with plant, trigger, verify and cleanup steps. Its payload only appends a "
    "marker line to a log, so it is harmless but still proves it ran. The six techniques and their paths are the "
    "per-user crontab, ~/.config/systemd/user, ~/.bashrc, ~/.ssh/authorized_keys, ~/.config/autostart and "
    "/etc/ld.so.preload. Four techniques also have an evasive variant that writes somewhere else: ~/.profile, "
    "~/.ssh/authorized_keys2, /etc/xdg/autostart and a per-user LD_PRELOAD in ~/.bashrc."
)
h2("C. Detectors")
body(
    "All three read the same configuration of watched paths and emit alerts in one JSON-lines format. "
    "**Baseline diff** hashes the watched files and rescans every N seconds (5, 30 or 60). **inotify** watches the "
    "parent directory of each file, so replacing a file by rename is still seen. **auditd** installs a watch rule "
    "(auditctl -w, write and attribute changes) and reads events from the audit log. For cron and "
    "authorized_keys it watches the parent directory, because tools that rewrite a file by rename leave an "
    "inode-based file watch pointing at a deleted file."
)
h2("D. Experiments and metrics")
body(
    "**A (coverage, latency):** for every technique and scan interval, plant an implant 10 times while all "
    "detectors run (6 techniques × 3 intervals × 10 = 180 plants). Detection rate is plants with at least "
    "one matching alert, and latency is first alert time minus plant time. "
    "**B (false positives):** with no implant present, every detector watches all six paths while we install a "
    "small package (sl), add and remove a ~/.bashrc alias, add and remove a real cron job, and log in over SSH, 10 iterations; "
    "every alert is then a false positive by construction. "
    "**C (resource cost):** one 60 s window per detector and phase, sampled once per second from /proc, idle and "
    "with an implant planted and removed in a tight loop. "
    "**D (evasion):** a path test with the evasive variants (10 trials for each of the four techniques that have "
    "one) and a timing test that plants an implant, holds it for a third of the scan interval (1, 10 or 20 s) and "
    "removes it (10 trials per technique and interval, 180 per detector)."
)

# ------------------------------------------------------------------- results
h1("III. Results")
h2("A. Coverage and latency")
body(
    "Table I shows coverage. Every detector caught every plant for every technique, 30 of 30 in each of the 18 "
    "cells. Latency (Fig. 1, Table II) separates them clearly. inotify is fastest, auditd is about "
    f"{L[('auditd', None)]['median'] / L[('inotify', None)]['median']:.0f}× slower, and baseline diffing is "
    "slower again by one to three more orders of magnitude, set by its scan interval."
)
rows = []
for t in stats.TECHS:
    rows.append([t] + [f"{D[(d, t)][0]}/{D[(d, t)][1]}" for d in stats.DETECTORS])
table(["Technique", "inotify", "auditd", "baseline diff"], rows, [1.7, 0.55, 0.55, 0.8],
      "TABLE I. Plants detected (Experiment A, full run).")
figure("latency.png", "Fig. 1. Detection latency, median with 95th percentile (log scale). n = 180 for inotify and "
       "auditd, 60 per baseline-diff interval.")
rows = []
for name, k in (("inotify", ("inotify", None)), ("auditd", ("auditd", None)), ("diff, 5 s", ("baseline_diff", 5)),
                ("diff, 30 s", ("baseline_diff", 30)), ("diff, 60 s", ("baseline_diff", 60))):
    v = L[k]
    rows.append([name, v["n"], f"{v['min']:.0f}", f"{v['median']:.0f}", f"{v['p95']:.0f}", f"{v['max']:.0f}"])
table(["Detector", "n", "Min", "Median", "p95", "Max"], rows, [0.9, 0.35, 0.55, 0.6, 0.55, 0.55],
      "TABLE II. Detection latency in milliseconds.")
body(
    "Baseline-diff latency is almost constant at one interval minus about 0.6 s (spread under 30 ms), not spread "
    "uniformly between 0 and N as a random plant time would give. This is consistent with our runner planting shortly after the detector's first scan, so each plant waits nearly a full interval. These numbers are therefore the "
    "worst case for polling; with a random plant time the average would be about N/2. auditd's 311\u20131340 ms range "
    "reflects how our detector groups the several audit records one operation produces. Groups that lack an "
    "end-of-event record are closed by a 1 s fallback timeout, which is consistent with cron and xdg_autostart "
    "sitting near 1.3 s while the other techniques finish in about 0.3\u20130.5 s."
)
body(
    f"Alert volume also differs. Across the 180 plants auditd raised {V['auditd']} alerts, inotify {V['inotify']} and "
    f"baseline diff {V['baseline_diff']} (1.67, 1.59 and 1.17 per plant). Each plant and its cleanup is an alert-worthy "
    "change, and event-driven detectors split one operation into several events more often than a scan does."
)

h2("B. False positives")
body(
    "No implant was present, so every alert counts as a false positive. Each detector raised 40 in 10 iterations "
    "(Fig. 2): 20 for the cron job (adding it and removing it) and 20 for the .bashrc alias, 4 per iteration. "
    "The package install and the SSH login raised none, since neither changes a watched file (the package was only actually installed in the first iteration, so later iterations repeat a no-op).  The three "
    "detectors behaved identically, because all of them report any write to a watched path and none looks at who "
    "wrote it or why."
)
figure("false_positives.png", "Fig. 2. False positives on normal administration (Experiment B).", 3.0)

h2("C. Resource cost")
mi = lambda d, ph: R[(d, ph)]["mem_mean_kb"] / 1024
body(
    "All three detectors are cheap in absolute terms (Fig. 3). Mean resident memory per process was "
    f"{mi('baseline_diff', 'idle'):.1f} MiB for baseline diff (a single Python process), {mi('inotify', 'idle'):.1f} "
    f"MiB for inotify (Python plus inotifywait, peak {R[('inotify', 'idle')]['mem_max_kb'] / 1024:.0f} MiB) and "
    f"{mi('auditd', 'idle'):.1f} MiB for auditd's log reader. Mean CPU was {R[('inotify', 'idle')]['cpu_mean']:.2f}% "
    f"idle and {R[('inotify', 'active')]['cpu_mean']:.2f}% active for inotify (peak "
    f"{R[('inotify', 'active')]['cpu_max']:.1f}%), and rounded to 0.00% for the other two. During the active "
    f"phase inotify wrote {R[('inotify', 'active')]['write_total'] / 1024:.0f} KiB, baseline diff 4 KiB and auditd "
    "nothing, with no disk reads for any detector."
)
figure("resources.png", "Fig. 3. Resource cost per detector, idle and active (Experiment C).", 3.35)
body(
    "These figures count only the detector processes. They leave out the kernel's audit work and the auditd "
    "daemon that writes /var/log/audit, which is where auditd's real cost sits, so they understate it."
)

h2("D. Evasion")
pe = {d: E[(d, "path")] for d in stats.DETECTORS}
body(
    f"With the evasive paths, each detector caught {pe['inotify'][0]} of {pe['inotify'][1]} trials (Fig. 4). The "
    "implants wrote to ~/.profile, authorized_keys2, /etc/xdg/autostart or a per-user LD_PRELOAD, none of which "
    "the detectors were told to watch. This is a gap in configuration, not in mechanism: any of the three would "
    "catch these paths if pointed at them."
)
figure("evasion.png", "Fig. 4. Detection rate for normal plants, evasive paths and plant-and-remove timing (Experiment D).", 3.35)
TE = {}
import json as _json
for _l in open(stats.RUN / "evasion_results.jsonl"):
    _r = _json.loads(_l)
    if _r["evasion_label"] == "timing":
        _k = (_r["detector"], _r["technique"]); TE.setdefault(_k, [0, 0]); TE[_k][1] += 1; TE[_k][0] += bool(_r["detected"])
body(
    "In the timing test the implant is planted, held for a third of the scan interval and then removed. inotify "
    "and auditd caught all 180 trials, as they report each write as it happens. Baseline diff caught 90 of 180, "
    "and the split is by technique (Table III): it caught every trial for cron, shell_rc and ssh_authorized_keys "
    "and none for systemd_user, xdg_autostart and ld_preload. The latter three create a new file and delete it "
    "again, so by the next scan the tree is back to its baseline and nothing is left to see. The first three act "
    "on a file that is still there at the next scan (we did not inspect what remains of the crontab after "
    "cleanup). Baseline diff compares each file's modification time as well "
    "as its hash, so a restored but rewritten file still shows as a change. The result did not depend on the scan "
    "interval. It was also deterministic: our runner plants right after a scan, and the hold time is always shorter "
    "than the interval, so the first scan always came after removal. With a random plant time a hold of a third "
    "of the interval would be seen about one time in three."
)
rows = [[t] + [f"{TE[(d, t)][0]}/{TE[(d, t)][1]}" for d in stats.DETECTORS] for t in stats.TECHS]
table(["Technique", "inotify", "auditd", "baseline diff"], rows, [1.7, 0.55, 0.55, 0.8],
      "TABLE III. Plant-and-remove trials detected (Experiment D, timing).")

# ---------------------------------------------------------------- discussion
h1("IV. Discussion")
h2("A. Hypotheses")
body(
    "**H1, inotify is fastest and baseline diff slowest: supported.** inotify's median was 17 ms against 468 ms for "
    "auditd and 4.4–59.4 s for baseline diff, which tracks its scan interval. inotify reports changes directly from the "
    "kernel; auditd adds record formatting, a log write and our grouping delay; polling waits for a timer."
)
body(
    "**H2, auditd has the best coverage but the highest cost and most false alerts: mostly not supported.** Coverage "
    "was tied at 100%. False positives were identical (40 each). auditd raised the most raw alerts in Experiment A "
    "(300 vs 286 and 210), but by a small margin. Its measured userspace cost was the lowest of the three, though "
    "this leaves out the kernel and daemon side. What auditd does add is context, namely which process and user "
    "made each change, which the other two cannot report."
)
body(
    "**H3, every detector misses a technique and evasion lowers all detection rates: partly supported.** With "
    "correctly configured paths and a plant that stays in place no detector missed any technique, so the first "
    "half holds only for a plant-and-remove attacker, and only for baseline diff (90 of 180 trials caught). Path "
    "evasion lowered all three to 0 of 40, but timing evasion lowered only baseline diff, so the second half "
    "holds for path evasion and not for timing."
)
h2("B. Lessons from getting to 100%")
body(
    "The 100% coverage was not there at first. In earlier quick runs auditd detected cron in 0 of 4 plants, for two "
    "reasons. First, crontab(1) replaces its file by rename, which orphans an inode-based audit watch, so we "
    "watch the directory. Second, auditd then logged the name as a path relative to the working directory, which "
    "never matched the absolute configured path, so we now resolve it against the recorded cwd. The same rename "
    "hazard applies to authorized_keys, so we watch its directory too. A detector that works on a simple test can "
    "still silently miss the way real tools modify files."
)
body(
    "A bug in our own experiment taught a second lesson. Our first timing-evasion run recorded one shared "
    "\u201cdetected\u201d flag for all detectors, which made polling look as strong as event-driven watching "
    "(a spurious 100%). We found it while analysing, fixed the attribution, and reran the whole experiment; "
    "the corrected result is a 50% rate for baseline diff. Per-detector attribution has to be built in from "
    "the start."
)
h2("C. Limitations")
body(
    "Everything ran on one VM, in one session, with one resource window per phase, so we cannot give confidence "
    "intervals for Experiment C. Resource sampling is once per second, and CPU values below one clock tick round "
    "to zero. Baseline-diff latency reflects a worst-case plant phase. Experiment B covers four activities, "
    "and its false-positive count is a count, not a rate against a benign-alert denominator. The implants are "
    "simulations of the file changes real persistence makes, not real malware, and six techniques are not "
    "every technique."
)

# ---------------------------------------------------------------- conclusion
h1("V. Conclusion and Future Work")
body(
    "For file-based persistence, detector choice is mainly a trade of speed and context against simplicity. With "
    "the right paths all three caught everything. inotify gave the fastest alerts, auditd gave attribution, and "
    "baseline diffing was slowest but the cheapest and simplest. None could separate an implant from a legitimate "
    "edit, and all were blind to unwatched paths. Polling also lost implants that were removed between scans, "
    "which event-driven detectors did not. False positives, path coverage and timing matter more than raw "
    "detection rate."
)
body(
    "Next we will repeat Experiment C over "
    "several windows and include the kernel-side audit cost, randomize plant time against the scan phase, and "
    "add content-aware rules (for example, flagging only new authorized_keys entries or commands in a crontab) to "
    "cut false positives."
)

# ---------------------------------------------------------------- references
h1("References")
refs = [
    "MITRE ATT&CK, “Persistence, TA0003,” https://attack.mitre.org/tactics/TA0003/",
    "Linux manual page, inotify(7).",
    "Linux manual pages, auditd(8) and audit.rules(7).",
    "Linux manual pages, crontab(5), ld.so(8) and systemd.unit(5).",
]
for i, r in enumerate(refs, 1):
    p = para(f"[{i}] {r}", size=8.5, after=1)
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.first_line_indent = Inches(-0.25)

out = HERE / "Persistence_Detection_Report.docx"
doc.save(out)
print("wrote", out)
