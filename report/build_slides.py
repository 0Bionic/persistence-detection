"""Build report/Persistence_Detection_Slides.pptx (16:9, speaker notes).

Layout: 11 main slides for a 10-minute talk, a "Questions?" slide, then
backup slides (B1-B6) to pull up during Q&A. The full spoken script is in
presentation/PRESENTER_SCRIPT.md; the notes here are its short cues.

Numbers come from report/stats.py (results/final_run/); figures from
report/figures.py. Run with a Python that has python-pptx installed.
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

import stats

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
L = stats.latency()
LT = stats.latency_by_technique()
R = stats.resources()
D = stats.detection()
V = stats.alert_volume()

INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x6B, 0x72, 0x80)
BG = RGBColor(0xFA, 0xFA, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLUE = RGBColor(0x00, 0x72, 0xB2)
ORANGE = RGBColor(0xE6, 0x9F, 0x00)
GREEN = RGBColor(0x00, 0x9E, 0x73)
RED = RGBColor(0xC2, 0x41, 0x0C)
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
MAIN_TOTAL = 11
_count = {"main": 0}


def slide(title=None, notes="", backup=None):
    """Add a slide. backup='B1' etc. marks a Q&A backup slide."""
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    if title:
        text(s, title, 0.6, 0.4, 12.1, 0.9, size=30, bold=True)
    s.notes_slide.notes_text_frame.text = notes
    if backup:
        tag = f"Backup {backup}"
    else:
        _count["main"] += 1
        tag = f"{_count['main']} / {MAIN_TOTAL}" if _count["main"] <= MAIN_TOTAL else ""
    if tag and title is not None:
        text(s, tag, 11.3, 7.0, 1.8, 0.35, size=11, color=MUTED, align=PP_ALIGN.RIGHT)
    return s


def text(s, t, x, y, w, h, size=18, bold=False, color=INK, align=None, anchor=None, font=FONT):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    if anchor:
        tf.vertical_anchor = anchor
    lines = t if isinstance(t, list) else [t]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = ln
        r.font.size, r.font.bold, r.font.name = Pt(size), bold, font
        r.font.color.rgb = color
        if align:
            p.alignment = align
        p.space_after = Pt(6)
    return tb


def bullets(s, items, x, y, w, h, size=20, gap=12):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        head, _, rest = it.partition("|")
        if rest:
            r = p.add_run(); r.text = head; r.font.bold = True
            r.font.size, r.font.name, r.font.color.rgb = Pt(size), FONT, INK
            r2 = p.add_run(); r2.text = rest
            r2.font.size, r2.font.name, r2.font.color.rgb = Pt(size), FONT, INK
        else:
            r = p.add_run(); r.text = it
            r.font.size, r.font.name, r.font.color.rgb = Pt(size), FONT, INK
        p.space_after = Pt(gap)
    return tb


def card(s, x, y, w, h, head, body_lines, color, size=15):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.adjustments[0] = 0.05
    box.fill.solid(); box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = color; box.line.width = Pt(2.25)
    box.shadow.inherit = False
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.12))
    bar.fill.solid(); bar.fill.fore_color.rgb = color; bar.line.fill.background(); bar.shadow.inherit = False
    text(s, head, x + 0.2, y + 0.25, w - 0.4, 0.6, size=20, bold=True, color=color)
    text(s, body_lines, x + 0.2, y + 0.9, w - 0.4, h - 1.0, size=size)


def pic(s, name, x, y, w=None, h=None):
    kw = {}
    if w: kw["width"] = Inches(w)
    if h: kw["height"] = Inches(h)
    s.shapes.add_picture(str(FIG / name), Inches(x), Inches(y), **kw)


def stat(s, x, y, big, small, color=INK, w=3.6):
    text(s, big, x, y, w, 1.1, size=54, bold=True, color=color)
    text(s, small, x, y + 1.15, w, 0.9, size=16, color=MUTED)


def table(s, rows, x, y, col_w, row_h=0.45, size=14, head_color=INK):
    """rows[0] is the header row. col_w is a list of column widths in inches."""
    shape = s.shapes.add_table(len(rows), len(col_w), Inches(x), Inches(y),
                               Inches(sum(col_w)), Inches(row_h * len(rows)))
    tbl = shape.table
    for j, w in enumerate(col_w):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = head_color if i == 0 else (WHITE if i % 2 else RGBColor(0xF1, 0xF2, 0xF4))
            tf = cell.text_frame
            tf.word_wrap = True
            tf.paragraphs[0].text = ""
            r = tf.paragraphs[0].add_run()
            r.text = str(val)
            r.font.size, r.font.name = Pt(size), FONT
            r.font.bold = i == 0
            r.font.color.rgb = WHITE if i == 0 else INK
    return tbl


# ====================================================================== MAIN
# Timing target: 10:00. Cue format in notes: [time on slide | speaker].

# 1 ----------------------------------------------------------------- title
s = slide(notes="[0:20 | Hamza] Good morning. We are Hamza and Raghib. Our project asks: when an attacker sets up "
          "persistence on a Linux machine, which file-level defenders notice, how fast, at what cost, and how easily "
          "are they fooled? Full script: presentation/PRESENTER_SCRIPT.md.")
text(s, "Detecting Linux Persistence Techniques", 0.8, 2.2, 11.9, 1.2, size=42, bold=True)
text(s, "Baseline diffing vs inotify vs auditd", 0.8, 3.4, 11.7, 0.8, size=28, color=BLUE)
text(s, "Muhammad Hamza Bin Tariq  ·  Raghib Ahmed", 0.8, 5.3, 11.7, 0.5, size=20)
text(s, "Applied OS, Cyber Defense and AI Agents  ·  Section L4", 0.8, 5.8, 11.7, 0.5, size=16, color=MUTED)

# 2 -------------------------------------------------------- question
s = slide("Attackers want to stay. Can we see them stay?",
          notes="[1:10 | Hamza] Persistence = MITRE ATT&CK TA0003: keep access across logout and reboot. On Linux, "
          "almost every technique is just a file the system already runs, so it leaves a trace on disk. We picked six "
          "common techniques (read them off) and asked five questions: coverage, speed, false alarms, cost, evasion.")
bullets(s, [
    "Persistence|  means surviving logout and reboot. On Linux, that is usually just editing a file the system already runs.",
    "Six techniques:|  cron, systemd user unit, ~/.bashrc, SSH authorized_keys, XDG autostart, /etc/ld.so.preload",
    "Our questions:|  what does each defender catch, how fast, at what cost, with how many false alarms, and how easily is it evaded?",
], 0.8, 1.7, 11.7, 4.5, size=24)

# 3 -------------------------------------------------------- detectors
s = slide("Three ways to watch a file",
          notes="[1:00 | Hamza] All three read the same list of watched paths and write the same JSON alert format, so "
          "the only difference is the OS mechanism. Baseline diff: hash every N seconds, OS does nothing for us. "
          "inotify: kernel pushes an event when a watched directory changes. auditd: kernel audit rule logs every write "
          "with the process and user that did it.")
card(s, 0.6, 1.6, 3.9, 4.6, "Baseline diff", ["Hash the watched files,", "rescan every N seconds", "(5, 30 or 60).", "", "Polling: simple, but only", "sees a change at the next scan."], GREEN, 17)
card(s, 4.7, 1.6, 3.9, 4.6, "inotify", ["Kernel tells us when a", "watched file or directory", "changes.", "", "Event-driven and fast, but", "only covers paths we chose."], BLUE, 17)
card(s, 8.8, 1.6, 3.9, 4.6, "auditd", ["Kernel audit rules log each", "write with process and user.", "", "Most detail and context,", "but a heavier subsystem", "and more log volume."], ORANGE, 17)

# 4 -------------------------------------------------------- setup
s = slide("Four experiments on one Ubuntu 24.04 VM",
          notes="[1:10 | Hamza] One VM, 2 CPUs, 3.8 GiB, one clock for every timestamp in nanoseconds. "
          "A: 180 plants = 6 techniques x 3 scan intervals x 10 trials. B: no implant, only normal admin work, so every "
          "alert is a false positive. C: CPU, memory, disk from /proc once a second. D: evasion by path and by timing. "
          "Implants are harmless: payload only appends a marker line to a log. Hand over to Raghib.")
card(s, 0.6, 1.6, 2.95, 3.3, "A  Coverage", ["180 plants", "6 techniques ×", "3 intervals × 10", "", "detected? how fast?"], BLUE, 16)
card(s, 3.7, 1.6, 2.95, 3.3, "B  False alarms", ["No implant.", "Package install, edit", ".bashrc, real cron job,", "SSH login × 10"], ORANGE, 16)
card(s, 6.8, 1.6, 2.95, 3.3, "C  Cost", ["CPU, memory, disk", "from /proc at 1 s,", "60 s idle and 60 s", "active per detector"], GREEN, 16)
card(s, 9.9, 1.6, 2.85, 3.3, "D  Evasion", ["Implant at a path the", "detector does not watch;", "plant-and-remove", "between scans"], RED, 16)
text(s, "VM: Ubuntu 24.04.4 LTS · kernel 7.0.0-44 · 2 CPUs · 3.8 GiB RAM · VMware.  Implants are harmless simulations.",
     0.6, 5.5, 12.1, 0.6, size=16, color=MUTED)

# 5 -------------------------------------------------------- coverage
s = slide("Coverage: every detector caught every plant",
          notes="[1:00 | Raghib] 30 of 30 in all 18 cells. But we did not start there: early runs had auditd finding "
          "cron 0 of 4. Two bugs: crontab saves by writing a new file and renaming it over the old one, which orphans an "
          "inode-based audit watch; and auditd logged the path relative to the working directory, which never matched our "
          "absolute path. Fix: watch the directory, resolve relative paths. Lesson: a detector that passes a simple test "
          "can still miss how real tools write files.")
stat(s, 0.8, 1.7, "180 / 180", "plants detected by each of the three detectors", GREEN, 5.5)
gx, gy = 6.7, 1.7
cols = ["inotify", "auditd", "diff"]
for j, c in enumerate(cols):
    text(s, c, gx + 2.3 + j * 1.2, gy, 1.2, 0.4, size=13, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
for i, t in enumerate(stats.TECHS):
    yy = gy + 0.45 + i * 0.5
    text(s, t, gx, yy, 2.4, 0.4, size=13)
    for j, d in enumerate(stats.DETECTORS):
        a, n = D[(d, t)]
        text(s, f"{a}/{n}", gx + 2.3 + j * 1.2, yy, 1.2, 0.4, size=13, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
text(s, ["Earlier quick runs: auditd found cron 0 of 4.",
         "Fixed: watch the directory (crontab renames its file) and resolve relative audit paths."],
     0.8, 4.3, 5.5, 2.2, size=17, color=RED)

# 6 -------------------------------------------------------- latency
ratio = L[("auditd", None)]["median"] / L[("inotify", None)]["median"]
s = slide(f"Latency: inotify ~{ratio:.0f}× faster than auditd",
          notes=f"[0:55 | Raghib] Log scale. inotify median {L[('inotify', None)]['median']:.0f} ms, auditd "
          f"{L[('auditd', None)]['median']:.0f} ms, baseline diff almost exactly one scan interval. auditd is slower "
          "because the event goes kernel -> audit log on disk -> our reader, and we wait for all records of one event; "
          "cron and xdg_autostart sit near 1.3 s, consistent with their events lacking an end-of-event record so a 1 s timeout "
          "closes them. Caveat: our runner plants right after a scan, so diff shows its worst case; random timing "
          "would average about half the interval.")
pic(s, "latency.png", 0.6, 1.6, w=7.4)
bullets(s, [
    f"inotify|  {L[('inotify', None)]['median']:.0f} ms median",
    f"auditd|  {L[('auditd', None)]['median']:.0f} ms, groups multi-record events",
    "baseline diff|  ≈ one scan interval (4.4, 29.4, 59.4 s)",
    "Caveat:|  our plants land right after a scan, so this is polling's worst case",
], 8.3, 1.8, 4.6, 4.5, size=18)

# 7 -------------------------------------------------------- false positives
s = slide("False positives: all three raise the same 40 alarms",
          notes="[0:45 | Raghib] No implant here, so every alert is false by construction. 40 for each detector: "
          "adding and removing a real cron job (20) and a .bashrc alias (20). The package install and SSH login raised "
          "nothing because they do not touch a watched file. Identical because all three ask 'did this file change', "
          "not 'who changed it or what was written'.")
pic(s, "false_positives.png", 0.6, 1.7, w=6.2)
stat(s, 7.4, 1.8, "40", "false positives per detector in 10 iterations (20 cron, 20 .bashrc)", ORANGE, 5.2)
text(s, ["Every legitimate edit of a watched file alerts. The detectors see that a file changed, not whether it is malicious.",
         "Package install and SSH login: 0 alerts."], 7.4, 4.1, 5.4, 2.6, size=18)

# 8 -------------------------------------------------------- resources
s = slide("Resource cost: all three are cheap, with a caveat",
          notes="[0:40 | Raghib] All tiny: tens of MiB, CPU well under 1%. Baseline diff uses the most memory because "
          "it is one Python process holding hashes. CPU for auditd and diff rounds to zero at 1 s sampling. The caveat: "
          "we measured only our own detector processes. auditd's real cost is in the kernel audit subsystem and the "
          "auditd daemon, which we did not attribute, so auditd is understated. Hand back to Hamza.")
pic(s, "resources.png", 0.6, 1.6, w=7.4)
bullets(s, [
    f"Memory|  diff {R[('baseline_diff', 'idle')]['mem_mean_kb'] / 1024:.0f} MiB, inotify {R[('inotify', 'idle')]['mem_mean_kb'] / 1024:.0f}, auditd {R[('auditd', 'idle')]['mem_mean_kb'] / 1024:.0f} (per process)",
    f"CPU|  inotify {R[('inotify', 'idle')]['cpu_mean']:.2f}% idle, {R[('inotify', 'active')]['cpu_mean']:.2f}% active; others ~0",
    "Caveat:|  excludes the kernel audit work and the auditd daemon, so auditd's cost is understated",
], 8.3, 1.8, 4.6, 4.5, size=18)

# 9 -------------------------------------------------------- evasion
s = slide("Evasion: wrong path beats all three; timing beats polling",
          notes="[1:30 | Hamza] Two attacks. Path: same payload, different location: ~/.profile, authorized_keys2, "
          "/etc/xdg/autostart, LD_PRELOAD in .bashrc. 0 of 40 for every detector: a configuration gap, not a mechanism "
          "limit. Timing: plant, hold a third of the scan interval, remove. inotify and auditd caught 180 of 180. "
          "Baseline diff 90 of 180, split by technique: it never saw systemd_user, xdg_autostart, ld_preload because "
          "those create a file and delete it, so the next scan sees the baseline again. cron, shell_rc, authorized_keys "
          "edit a file that stays, and its mtime changed, so the diff sees it. Honesty point: first run had one shared "
          "'detected' flag and showed a false 100%; we fixed it and reran everything.")
pic(s, "evasion.png", 0.6, 1.7, w=6.4)
text(s, "Path evasion", 7.4, 1.7, 5.4, 0.5, size=22, bold=True)
text(s, "0 of 40 caught by each detector. The paths were never on a watch list.", 7.4, 2.25, 5.3, 1.0, size=18)
text(s, "Plant-and-remove", 7.4, 3.5, 5.4, 0.5, size=22, bold=True, color=RED)
text(s, ["inotify, auditd: 180 / 180.", "Baseline diff: 90 / 180. It missed systemd_user, xdg_autostart and ld_preload every time: they create a file and delete it, so nothing is left at the next scan."],
     7.4, 4.05, 5.3, 2.8, size=17)

# 10 ------------------------------------------------------- hypotheses
s = slide("Hypotheses: what held up",
          notes="[0:35 | Hamza] H1 supported. H2 mostly not: coverage tied, false positives identical, userspace cost "
          "lowest (kernel side unmeasured); auditd's real advantage is context: process and user. H3 partly: no miss "
          "with correct paths and a plant that stays; path evasion hurt all three, timing hurt only baseline diff.")
rows = [
    ("H1", "inotify fastest, baseline diff slowest", "Supported", GREEN),
    ("H2", "auditd: best coverage, highest cost, most false alerts", "Mostly not supported", RED),
    ("H3", "Every detector misses something; evasion hurts all", "Partly: path hurts all; timing only baseline diff", ORANGE),
]
for i, (h, claim, verdict, col) in enumerate(rows):
    y = 1.7 + i * 1.5
    text(s, h, 0.8, y, 1.0, 0.8, size=34, bold=True, color=col)
    text(s, claim, 1.9, y + 0.05, 6.0, 1.2, size=20)
    text(s, verdict, 8.3, y + 0.05, 4.5, 1.2, size=20, bold=True, color=col)
text(s, "H2 detail: coverage tied at 100%, false positives identical, userspace cost lowest. What auditd adds is context: which process and user.",
     0.8, 6.1, 11.8, 0.9, size=15, color=MUTED)

# 11 ------------------------------------------------------- conclusion
s = slide("Takeaways",
          notes="[0:40 | Hamza] Read the bold part of each line. Close with: in practice you would combine them: "
          "inotify for speed, auditd for who-did-it, and a periodic diff as a safety net, all with a much wider path "
          "list and content-aware rules. Thank you, we are happy to take questions.")
bullets(s, [
    "With the right paths, all three caught everything.|  They differ in speed (17 ms, 0.5 s, up to a full scan interval) and in context.",
    "None can tell an implant from a legitimate edit.|  False positives are identical, so rules need to look at content.",
    "Unwatched paths beat all three.|  Coverage of where persistence can live matters more than the mechanism.",
    "Polling loses short-lived implants.|  Baseline diff missed 3 of 6 techniques when the implant was removed before the next scan; event-driven detectors missed none.",
    "Next:|  include kernel-side audit cost in resource numbers; randomise plant timing; content-aware rules.",
], 0.8, 1.5, 11.7, 5.6, size=20)

# 12 ------------------------------------------------------- questions
s = slide(notes="Leave this up during Q&A. Backup slides follow: B1 techniques and paths, B2 how one trial runs, "
          "B3 per-technique latency, B4 bugs we fixed, B5 limitations, B6 live demo.")
text(s, "Questions?", 0.8, 2.4, 11.7, 1.3, size=60, bold=True, align=PP_ALIGN.CENTER)
text(s, "Code, data, report and these slides: github.com/0Bionic/persistence-detection",
     0.8, 4.0, 11.7, 0.6, size=20, color=BLUE, align=PP_ALIGN.CENTER)
text(s, "Muhammad Hamza Bin Tariq  ·  Raghib Ahmed", 0.8, 4.7, 11.7, 0.5, size=18, color=MUTED, align=PP_ALIGN.CENTER)

# ==================================================================== BACKUP

# B1 ------------------------------------------------------ techniques table
s = slide("Six techniques: what we watched, where they hid", backup="B1",
          notes="For questions like 'why these six', 'which ATT&CK IDs', 'what were the evasive variants'. We did not "
          "build evasive variants for cron and systemd_user. System-wide locations (/etc/cron.d, /etc/systemd/system) "
          "would be the obvious ones; they need root and would be a fair extension.")
table(s, [
    ["Technique", "ATT&CK", "Watched path", "Evasive variant (Exp. D)"],
    ["cron", "T1053.003", "/var/spool/cron/crontabs/<user>", "none"],
    ["systemd user unit", "T1543.002", "~/.config/systemd/user/", "none"],
    ["shell rc", "T1546.004", "~/.bashrc", "~/.profile"],
    ["SSH authorized_keys", "T1098.004", "~/.ssh/authorized_keys", "~/.ssh/authorized_keys2"],
    ["XDG autostart", "T1547.013", "~/.config/autostart/", "/etc/xdg/autostart/"],
    ["LD_PRELOAD", "T1574.006", "/etc/ld.so.preload", "LD_PRELOAD export in ~/.bashrc"],
], 0.6, 1.6, [2.7, 1.6, 4.0, 3.8], row_h=0.6, size=16)
text(s, "Every payload only appends a marker line to ~/.local/share/pd-markers/markers.log, so it proves it ran without doing harm.",
     0.6, 6.1, 12.1, 0.8, size=15, color=MUTED)

# B2 ------------------------------------------------------ one trial
s = slide("How one trial runs (Experiment A)", backup="B2",
          notes="For methodology questions: how latency is measured, why detectors restart every trial, why cleanup "
          "happens last. Cleanup last matters because sed -i rewrites the file even with no match, which itself is a "
          "filesystem event the detector would report.")
bullets(s, [
    "1. Clean up|  so every trial starts from a known state",
    "2. Start all three detectors fresh|  on the technique's paths, sharing one run_id",
    "3. Wait for each one to print 'ready'|  so nothing is planted before a watch exists",
    "4. Plant|  and record the plant time (ns, same clock as the alerts)",
    "5. Wait|  scan interval + 15 s if baseline diff runs, otherwise 20 s",
    "6. Stop detectors with SIGINT|  so they flush, then merge their JSONL alerts",
    "7. Only now clean up|  so the cleanup's own file writes are not counted as detections",
], 0.8, 1.6, 11.7, 4.6, size=19, gap=8)
text(s, "Detected = at least one alert from that detector for the run_id.  Latency = first alert time − plant time.",
     0.8, 6.2, 11.7, 0.6, size=17, bold=True, color=BLUE)

# B3 ------------------------------------------------------ per-technique latency
s = slide("Event-driven latency by technique (median / max, ms)", backup="B3",
          notes="Why auditd is slower for cron and xdg_autostart: most likely those operations produce audit record groups without "
          "an end-of-event (EOE) record, so our reader closes the group after a 1 s fallback timeout. inotify's one "
          "outlier, 215 ms for ld_preload, is a single trial; the median is 24 ms.")
rows = [["Technique", "inotify median", "inotify max", "auditd median", "auditd max"]]
for t in stats.TECHS:
    i, a = LT[("inotify", t)], LT[("auditd", t)]
    rows.append([t, f"{i['median']:.0f}", f"{i['max']:.0f}", f"{a['median']:.0f}", f"{a['max']:.0f}"])
table(s, rows, 0.6, 1.6, [3.3, 2.2, 2.2, 2.2, 2.2], row_h=0.55, size=17)
text(s, "Likely cause of auditd ~1.3 s for cron and xdg_autostart: no end-of-event record, so a 1 s fallback timeout closes the group.",
     0.6, 5.7, 12.1, 0.8, size=16, color=MUTED)

# B4 ------------------------------------------------------ bugs
s = slide("Bugs we found and fixed on the way", backup="B4",
          notes="Good answer to 'what was hardest' or 'how do you know your results are right'. Every one of these "
          "would have produced a wrong number that looked plausible.")
bullets(s, [
    "auditd missed cron (0 / 4):|  crontab saves by rename, orphaning an inode watch. Now we watch the directory (same for authorized_keys).",
    "auditd path mismatch:|  audit logs relative names; we resolve them against the recorded cwd.",
    "sudo resets $USER:|  cron's path was built for root, so detectors watched the wrong file. We now pass --home/--user explicitly.",
    "cron spool is root-only:|  baseline diff and inotify are run with sudo for cron, and so is the resource sampler.",
    "ld_preload cleanup:|  did not undo its evasive ~/.bashrc line; fixed and verified.",
    "Timing evasion:|  one shared 'detected' flag gave baseline diff a false 100%. Fixed per-detector attribution and reran: 90 / 180.",
], 0.8, 1.5, 11.9, 5.5, size=18, gap=8)

# B5 ------------------------------------------------------ limitations
s = slide("Limitations", backup="B5",
          notes="Say these before the examiner does. Each one is also a piece of future work.")
bullets(s, [
    "One VM, one session.|  No confidence intervals for resource cost (one 60 s window per phase).",
    "Resource sampling at 1 s.|  CPU below one clock tick rounds to 0; kernel audit and auditd daemon cost not counted.",
    "Polling latency is worst case.|  Plants land right after a scan; random timing would average about N / 2.",
    "False positives are a count,|  from four activities, not a rate against all benign activity.",
    "Simulated implants, six techniques.|  They make the same file changes as real persistence, but are not real malware.",
    "Path-based detectors only.|  No content inspection, no process or network signals.",
], 0.8, 1.5, 11.9, 5.5, size=19, gap=8)

# B6 ------------------------------------------------------ demo
s = slide("Demo: plant an implant, watch inotify catch it", backup="B6",
          notes="Only if asked and the VM is up. Two terminals. Left: the detector. Right: plant, then cleanup. "
          "Expect alerts within tens of milliseconds. Always run cleanup so ~/.bashrc is restored. "
          "Runbook: presentation/DEMO.md.")
code = ("# terminal 1 - detector\n"
        "python3 detectors/inotify_watch.py --experiment-id demo \\\n"
        "  --run-id d1 --technique shell_rc --output - \\\n"
        "  | jq -c '{detector,operation,paths}'\n\n"
        "# terminal 2 - attacker\n"
        "bash implants/shell_rc.sh plant\n"
        "bash implants/shell_rc.sh cleanup")
tb = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(4.2))
tb.adjustments[0] = 0.03
tb.fill.solid(); tb.fill.fore_color.rgb = INK; tb.line.fill.background(); tb.shadow.inherit = False
text(s, code.split("\n"), 1.1, 1.9, 11.1, 3.9, size=17, color=RGBColor(0xE5, 0xE7, 0xEB), font="Consolas")
text(s, "Expect alerts on ~/.bashrc within tens of milliseconds.", 0.8, 6.2, 11.7, 0.6, size=18, color=MUTED)

out = HERE / "Persistence_Detection_Slides.pptx"
prs.save(out)
print("wrote", out, "-", len(prs.slides), "slides")
