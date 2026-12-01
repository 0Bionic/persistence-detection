"""Build report/Persistence_Detection_Slides.pptx (16:9, 12 slides, speaker notes).

Numbers come from report/stats.py (results/final_run/); figures from
report/figures.py. Run with a Python that has python-pptx installed.
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

import stats

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
L = stats.latency()
R = stats.resources()
D = stats.detection()
V = stats.alert_volume()

INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x6B, 0x72, 0x80)
BG = RGBColor(0xFA, 0xFA, 0xF8)
BLUE = RGBColor(0x00, 0x72, 0xB2)
ORANGE = RGBColor(0xE6, 0x9F, 0x00)
GREEN = RGBColor(0x00, 0x9E, 0x73)
RED = RGBColor(0xC2, 0x41, 0x0C)
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def slide(title=None, notes=""):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    if title:
        text(s, title, 0.6, 0.4, 12.1, 0.9, size=30, bold=True)
    s.notes_slide.notes_text_frame.text = notes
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


def bullets(s, items, x, y, w, h, size=20):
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
        p.space_after = Pt(12)
    return tb


def card(s, x, y, w, h, head, body_lines, color, size=15):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.adjustments[0] = 0.05
    box.fill.solid(); box.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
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


# 1 ----------------------------------------------------------------- title
s = slide(notes="Introduce ourselves and the question: when an attacker is on a Linux box, which file-level defenders "
         "notice persistence, how fast, at what cost, and how easily are they fooled? About 20 minutes in total "
         "including Q&A, so roughly 1.5 minutes per slide.")
text(s, "Detecting Linux Persistence Techniques", 0.8, 2.2, 11.7, 1.2, size=46, bold=True)
text(s, "Baseline diffing vs inotify vs auditd", 0.8, 3.4, 11.7, 0.8, size=28, color=BLUE)
text(s, "Muhammad Hamza Bin Tariq  ·  Raghib Ahmed", 0.8, 5.3, 11.7, 0.5, size=20)
text(s, "Applied OS, Cyber Defense and AI Agents  ·  Section L4", 0.8, 5.8, 11.7, 0.5, size=16, color=MUTED)

# 2 -------------------------------------------------------- question
s = slide("Attackers want to stay. Can we see them stay?",
          notes="Persistence is MITRE ATT&CK TA0003. On Linux most techniques are just a file the system already runs, "
          "so they leave a trace on disk. We picked six techniques and three ways to watch for the trace.")
bullets(s, [
    "Persistence|  means surviving logout and reboot. On Linux, that is usually just editing a file the system already runs.",
    "Six techniques:|  cron, systemd user unit, ~/.bashrc, SSH authorized_keys, XDG autostart, /etc/ld.so.preload",
    "Our questions:|  what does each defender catch, how fast, at what cost, with how many false alarms, and how easily is it evaded?",
], 0.8, 1.7, 11.7, 4.5, size=24)

# 3 -------------------------------------------------------- detectors
s = slide("Three ways to watch a file",
          notes="Same configured paths, same alert format. The difference is what the OS does for you: nothing "
          "(polling), a kernel event for the file (inotify), or a full audit record with process and user (auditd).")
card(s, 0.6, 1.6, 3.9, 4.6, "Baseline diff", ["Hash the watched files,", "rescan every N seconds", "(5, 30 or 60).", "", "Polling: simple, but only", "sees a change at the next scan."], GREEN, 17)
card(s, 4.7, 1.6, 3.9, 4.6, "inotify", ["Kernel tells us when a", "watched file or directory", "changes.", "", "Event-driven and fast, but", "only covers paths we chose."], BLUE, 17)
card(s, 8.8, 1.6, 3.9, 4.6, "auditd", ["Kernel audit rules log each", "write with process and user.", "", "Most detail and context,", "but a heavier subsystem", "and more log volume."], ORANGE, 17)

# 4 -------------------------------------------------------- setup
s = slide("Four experiments on one Ubuntu 24.04 VM",
          notes="One VM, 2 CPUs, 3.8 GiB. Everything is timestamped from the same clock. Experiment A is 180 plants: "
          "6 techniques, 3 scan intervals, 10 trials. The implants are harmless; they only write a marker line.")
card(s, 0.6, 1.6, 2.95, 3.3, "A  Coverage", ["180 plants", "6 techniques ×", "3 intervals × 10", "", "detected? how fast?"], BLUE, 16)
card(s, 3.7, 1.6, 2.95, 3.3, "B  False alarms", ["No implant.", "Package install, edit", ".bashrc, real cron job,", "SSH login × 10"], ORANGE, 16)
card(s, 6.8, 1.6, 2.95, 3.3, "C  Cost", ["CPU, memory, disk", "from /proc at 1 s,", "60 s idle and 60 s", "active per detector"], GREEN, 16)
card(s, 9.9, 1.6, 2.85, 3.3, "D  Evasion", ["Implant at a path the", "detector does not watch;", "plant-and-remove", "between scans"], RED, 16)
text(s, "VM: Ubuntu 24.04.4 LTS · kernel 7.0.0-44 · 2 CPUs · 3.8 GiB RAM · VMware.  Implants are harmless simulations.",
     0.6, 5.5, 12.1, 0.6, size=16, color=MUTED)

# 5 -------------------------------------------------------- coverage
s = slide("Coverage: every detector caught every plant",
          notes="30 out of 30 in all 18 cells. But it was not like that at the start. Our first runs had auditd missing "
          "cron entirely, 0 of 4. Two bugs: crontab replaces its file by rename, which orphans an inode-based audit "
          "watch; and auditd logs the name relative to the working directory, which never matched our absolute path. "
          "We fixed both, and the same rename hazard for authorized_keys.")
stat(s, 0.8, 1.7, "180 / 180", "plants detected by each of the three detectors", GREEN, 5.5)
# grid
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
s = slide("Latency: inotify is ~27× faster than auditd, and polling is orders slower",
          notes="inotify median 17 ms, auditd 468 ms, baseline diff almost exactly one interval. Caveat: our runner "
          "plants right after a scan so baseline diff shows the worst case; the average case is about half the interval.")
pic(s, "latency.png", 0.6, 1.6, w=7.4)
bullets(s, [
    f"inotify|  {L[('inotify', None)]['median']:.0f} ms median",
    f"auditd|  {L[('auditd', None)]['median']:.0f} ms, groups multi-record events",
    "baseline diff|  ≈ one scan interval (4.4, 29.4, 59.4 s)",
    "Caveat:|  our plants land right after a scan, so this is polling's worst case",
], 8.3, 1.8, 4.6, 4.5, size=18)

# 7 -------------------------------------------------------- false positives
s = slide("False positives: all three raise the same 40 alarms",
          notes="Same count for each detector. They all report any write to a watched path; none looks at who or why. "
          "The package install and SSH login raised nothing because they do not touch a watched file.")
pic(s, "false_positives.png", 0.6, 1.7, w=6.2)
stat(s, 7.4, 1.8, "40", "false positives per detector in 10 iterations (20 cron, 20 .bashrc)", ORANGE, 5.2)
text(s, ["Every legitimate edit of a watched file alerts. The detectors see that a file changed, not whether it is malicious.",
         "Package install and SSH login: 0 alerts."], 7.4, 4.1, 5.4, 2.6, size=18)

# 8 -------------------------------------------------------- resources
s = slide("Resource cost: all three are cheap, with a caveat",
          notes="Per-process means. CPU rounds to zero for auditd and baseline diff at one-second sampling. The caveat "
          "that matters: this counts only the detector's own processes. auditd's real cost is in the kernel audit "
          "subsystem and the auditd daemon, which we did not attribute.")
pic(s, "resources.png", 0.6, 1.6, w=7.4)
bullets(s, [
    f"Memory|  diff {R[('baseline_diff', 'idle')]['mem_mean_kb'] / 1024:.0f} MiB, inotify {R[('inotify', 'idle')]['mem_mean_kb'] / 1024:.0f}, auditd {R[('auditd', 'idle')]['mem_mean_kb'] / 1024:.0f} (per process)",
    f"CPU|  inotify {R[('inotify', 'idle')]['cpu_mean']:.2f}% idle, {R[('inotify', 'active')]['cpu_mean']:.2f}% active; others ~0",
    "Caveat:|  excludes the kernel audit work and the auditd daemon, so auditd's cost is understated",
], 8.3, 1.8, 4.6, 4.5, size=18)

# 9 -------------------------------------------------------- evasion
s = slide("Evasion: an unwatched path defeats all three",
          notes="Path evasion: 0 of 40 for each detector. Implants wrote to .profile, authorized_keys2, /etc/xdg/autostart, "
          "a per-user LD_PRELOAD. This is a configuration gap, not a mechanism limit. Timing evasion: our first run "
          "recorded one detected flag per session across detectors, so baseline diff was credited with inotify's catches. "
          "The runner is fixed; we need to rerun and will not quote the old 100%.")
pic(s, "evasion.png", 0.6, 1.7, w=6.0)
text(s, "Path evasion", 7.2, 1.7, 5.6, 0.5, size=22, bold=True)
text(s, "0 of 40 trials caught by each detector.  The paths were never on any watch list.", 7.2, 2.25, 5.5, 1.3, size=18)
text(s, "Timing evasion: not yet measured", 7.2, 3.9, 5.6, 0.5, size=22, bold=True, color=RED)
text(s, "Our first run shared one “detected” flag across detectors, so polling looked as good as events. Runner fixed; rerun pending.",
     7.2, 4.45, 5.5, 2.0, size=18)

# 10 ------------------------------------------------------- hypotheses
s = slide("Hypotheses: what held up",
          notes="H1 supported. H2 mostly not: coverage tied, false positives identical, userspace cost lowest, though "
          "kernel cost is unmeasured; auditd's real advantage is context (process and user). H3 partly: no detector "
          "missed a technique at correct paths, but path evasion defeated all.")
rows = [
    ("H1", "inotify fastest, baseline diff slowest", "Supported", GREEN),
    ("H2", "auditd: best coverage, highest cost, most false alerts", "Mostly not supported", RED),
    ("H3", "Every detector misses something; evasion hurts all", "Partly: path yes, timing unmeasured", ORANGE),
]
for i, (h, claim, verdict, col) in enumerate(rows):
    y = 1.7 + i * 1.5
    text(s, h, 0.8, y, 1.0, 0.8, size=34, bold=True, color=col)
    text(s, claim, 1.9, y + 0.05, 6.0, 1.2, size=20)
    text(s, verdict, 8.3, y + 0.05, 4.5, 1.2, size=20, bold=True, color=col)
text(s, "H2 detail: coverage tied at 100%, false positives identical, userspace cost lowest. What auditd adds is context: which process and user.",
     0.8, 6.1, 11.8, 0.9, size=15, color=MUTED)

# 11 ------------------------------------------------------- demo
s = slide("Demo: plant an implant, watch inotify catch it",
          notes="Two terminals. Left: the detector. Right: plant, then cleanup. Expect alerts within tens of milliseconds. "
          "Run the cleanup afterwards so ~/.bashrc is restored.")
code = ("# terminal 1 - detector\n"
        "python3 detectors/inotify_watch.py --experiment-id demo \\\n"
        "  --run-id d1 --technique shell_rc --output - \\\n"
        "  | jq -c '{detector,operation,paths}'\n\n"
        "# terminal 2 - attacker\n"
        "bash implants/shell_rc.sh plant\n"
        "bash implants/shell_rc.sh cleanup")
tb = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.7), Inches(11.7), Inches(4.2))
tb.adjustments[0] = 0.03
tb.fill.solid(); tb.fill.fore_color.rgb = RGBColor(0x1F, 0x29, 0x37); tb.line.fill.background(); tb.shadow.inherit = False
text(s, code.split("\n"), 1.1, 1.9, 11.1, 3.9, size=17, color=RGBColor(0xE5, 0xE7, 0xEB), font="Consolas")
text(s, "Expect alerts on ~/.bashrc within tens of milliseconds.", 0.8, 6.2, 11.7, 0.6, size=18, color=MUTED)

# 12 ------------------------------------------------------- conclusion
s = slide("Takeaways",
          notes="Wrap up. Detector choice is a trade of speed and context against simplicity; false positives and path "
          "coverage matter more than raw detection rate. Future work: rerun timing evasion, more resource windows "
          "including kernel cost, randomised plant phase, content-aware rules. Then Q&A.")
bullets(s, [
    "With the right paths, all three caught everything.|  They differ in speed (17 ms, 0.5 s, up to a full scan interval) and in context.",
    "None can tell an implant from a legitimate edit.|  False positives are identical, so rules need to look at content.",
    "Unwatched paths beat all three.|  Coverage of where persistence can live matters more than the mechanism.",
    "Next:|  rerun timing evasion with per-detector attribution; include kernel-side audit cost; randomise plant timing.",
], 0.8, 1.6, 11.7, 5.2, size=22)

out = HERE / "Persistence_Detection_Slides.pptx"
prs.save(out)
print("wrote", out)
