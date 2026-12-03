# Presenter script: 10 minutes

Deck: [`report/Persistence_Detection_Slides.pptx`](../report/Persistence_Detection_Slides.pptx)
(PDF copy: [`Persistence_Detection_Slides.pdf`](Persistence_Detection_Slides.pdf)).
Slides 1–11 are the talk. Slide 12 ("Questions?") stays up during Q&A, and
slides B1–B6 are backups for answering questions.

**Speaker split (suggested):** Hamza does slides 1–4 and 9–11, Raghib does
5–8. That gives two handovers, each marked below. If one person presents
alone, the script works as written.

**Pace:** about 130 words a minute. The script is roughly 1,260 words (about 9:45), which
leaves ~15 s of slack. Each slide's target time is in brackets. If you are
behind at slide 6, shorten slide 8 to its first and last sentences.

| Slide | Target | Running total | Speaker |
|---|---|---|---|
| 1 Title | 0:20 | 0:20 | Hamza |
| 2 Problem | 1:10 | 1:30 | Hamza |
| 3 Detectors | 1:00 | 2:30 | Hamza |
| 4 Experiments | 1:10 | 3:40 | Hamza |
| 5 Coverage | 1:00 | 4:40 | Raghib |
| 6 Latency | 0:55 | 5:35 | Raghib |
| 7 False positives | 0:45 | 6:20 | Raghib |
| 8 Resources | 0:40 | 7:00 | Raghib |
| 9 Evasion | 1:30 | 8:30 | Hamza |
| 10 Hypotheses | 0:35 | 9:05 | Hamza |
| 11 Takeaways | 0:40 | 9:45 | Hamza |

---

## 1. Title [0:20]

> Good morning. I'm Hamza, this is Raghib. Our project is about detecting
> Linux persistence. The question is simple: when an attacker sets up a way
> to come back to a Linux machine, which defenders notice, how fast, at what
> cost, and how easily are they fooled?

## 2. Attackers want to stay [1:10]

> Once attackers get into a machine, they usually want to stay there, even
> after the user logs out or the machine reboots. MITRE ATT&CK calls this the
> Persistence tactic.
>
> What makes Linux interesting is that almost every persistence technique is
> just a file the system already runs. Add a line to a crontab and it runs
> every minute. Add a line to `.bashrc` and it runs every time you open a
> shell. Add a key to `authorized_keys` and the attacker can SSH back in.
>
> We picked six common techniques: cron, a systemd user unit, `.bashrc`, SSH
> authorized keys, XDG autostart, and `/etc/ld.so.preload`, which loads a
> library into every process on the system.
>
> Because they all leave a trace on disk, a defender can watch for them. We
> asked five things about each defender: what does it catch, how fast, how
> many false alarms, what does it cost, and how easily is it evaded?

## 3. Three ways to watch a file [1:00]

> We built three detectors. They read the same list of paths and write the
> same alert format, so the only thing that differs is the OS mechanism
> underneath.
>
> **Baseline diff** is polling. Every N seconds it hashes the watched files
> and compares them to last time. The kernel does nothing special for us.
> It's simple, but it only notices a change at the next scan.
>
> **inotify** is event-driven. We ask the kernel to tell us whenever a watched
> file or directory changes, and it pushes the event to us straight away.
>
> **auditd** uses the kernel's audit subsystem. An audit rule logs every write
> to the path, together with *which process and which user* did it. It gives
> the most context, but it's a heavier subsystem.

## 4. Four experiments [1:10]

> Everything ran on one Ubuntu 24.04 VM with 2 CPUs and 4 GB of RAM. Every
> timestamp, for plants and alerts, comes from the same clock in
> nanoseconds, so we can subtract them directly.
>
> **Experiment A** is coverage and latency: 6 techniques, times 3 scan
> intervals, times 10 trials, so 180 plants, with all three detectors
> running.
> **B** is false positives: no implant at all, just normal admin work,
> installing a package, editing `.bashrc`, adding a real cron job, and
> logging in over SSH. Every alert there is a false alarm by construction.
> **C** is resource cost: CPU, memory and disk read from `/proc` once a
> second.
> **D** is evasion: hiding the implant somewhere the detector isn't
> watching, or planting it and removing it between scans.
>
> The implants are harmless. Each payload only writes a marker line to a log
> file, which proves it ran. Raghib will take you through the results.

*(handover → Raghib)*

## 5. Coverage [1:00]

> First, coverage. Every detector caught every plant, 30 out of 30 in all 18
> cells, so 180 out of 180 each.
>
> But we didn't start there. In our early runs auditd found cron zero times
> out of four, for two reasons. First, the `crontab` command doesn't edit the
> file in place. It writes a new file and renames it over the old one, so
> an audit watch on the old file is left pointing at a deleted inode. We
> fixed that by watching the directory instead. Second, auditd logged the
> file name *relative* to the working directory, so it never matched our
> absolute path. We now resolve it against the recorded working directory.
>
> The lesson is that a detector that passes a simple test can still
> silently miss the way real tools write files.

## 6. Latency [0:55]

> Where they really differ is speed. Note this is a log scale.
>
> inotify alerted after a median of **17 milliseconds**. auditd took **468
> milliseconds**, about 28 times slower. That's because the event goes from
> the kernel into the audit log on disk, then to our reader, and we wait for
> all the records belonging to one event before we alert.
>
> Baseline diff took almost exactly one scan interval: 4.4, 29.4 and 59.4
> seconds for 5, 30 and 60-second scans.
>
> One honest caveat: our runner plants right after the detector's first
> scan, so each plant waits nearly a full interval. That's the *worst case*
> for polling. With random timing it would average about half the interval.

## 7. False positives [0:45]

> In Experiment B there was no implant, so every alert is a false positive.
> All three detectors raised exactly the same number: **40** over 10
> iterations. 20 came from adding and removing a real cron job, and 20 from
> adding and removing a `.bashrc` alias.
>
> The package install and SSH login raised nothing, because they don't touch
> a watched file.
>
> They're identical because all three only ask "did this file change?" None
> of them asks *who* changed it or *what* was written. So none of them can
> tell an attacker from an admin.

## 8. Resource cost [0:40]

> All three are cheap: tens of megabytes of memory, and CPU well under one
> percent. Baseline diff uses the most memory, about 20 MB, because it's one
> Python process holding all the hashes. inotify is the only one with
> measurable CPU, about 0.1 to 0.2 percent.
>
> The important caveat: we measured only our own detector processes. auditd's
> real cost is inside the kernel audit subsystem and the auditd daemon that
> writes the log, which we didn't count. So auditd's number here is
> understated. Hamza will cover evasion.

*(handover → Hamza)*

## 9. Evasion [1:30]

> We tried two kinds of evasion.
>
> **Path evasion**: same payload, different location. `.profile` instead of
> `.bashrc`, `authorized_keys2` instead of `authorized_keys`, the system-wide
> autostart folder, and an `LD_PRELOAD` line in `.bashrc` instead of
> `/etc/ld.so.preload`. Every detector caught **0 out of 40**. This isn't a
> weakness of the mechanism. Any of them would catch those paths if told to
> watch them. It's a gap in the configuration.
>
> **Timing evasion**: plant the implant, keep it for a third of the scan
> interval, then remove it. inotify and auditd caught all 180, because they
> see every write as it happens. Baseline diff caught **90 of 180**, and the
> split is by technique. It never saw systemd, XDG autostart or ld.so.preload,
> because those *create* a file and then delete it, so the next scan sees the
> same state as the baseline. Cron, `.bashrc` and authorized keys edit a file
> that stays there, its modification time changed, and the diff notices.
>
> One more honest point: our first timing run had a bug. One shared
> "detected" flag made baseline diff look perfect. We caught it during
> analysis, fixed it so each detector is scored on its own alerts, and reran
> the whole experiment.

## 10. Hypotheses [0:35]

> We had three hypotheses.
> **H1**, inotify fastest and polling slowest: supported.
> **H2**, auditd has the best coverage but the highest cost and the most false
> alerts: mostly *not* supported. Coverage tied, false positives were
> identical, and its measured cost was lowest. auditd's real advantage is
> context, knowing which process and user made the change.
> **H3**, every detector misses something and evasion hurts all of them:
> partly. Path evasion hurt all three, but timing only hurt baseline diff.

## 11. Takeaways [0:40]

> To sum up:
> With the right paths, all three caught everything. They differ in speed
> and context.
> None can tell an implant from a legitimate edit.
> Unwatched paths beat all three, so *where* you watch matters more than
> *how*.
> And polling loses short-lived implants.
>
> In practice you'd combine them: inotify for speed, auditd for who did it,
> a periodic diff as a safety net, all with a wider path list and rules that
> look at content. Thank you. We're happy to take questions.

*(go to slide 12, "Questions?", and leave it up)*

---

## Rehearsal checklist

- [ ] Do one full timed run-through out loud with a stopwatch. Aim for
      9:30–10:00.
- [ ] Practise both handovers ("Raghib will take you through the results" /
      "Hamza will cover evasion").
- [ ] Both of you read [`QA_PREP.md`](QA_PREP.md). Agree who takes which
      kind of question: implants, runner and evasion → Hamza; detectors,
      resources and analysis → Raghib.
- [ ] Know how to jump to a backup slide in PowerPoint: type its number and
      press Enter during the slideshow. B1 = 13, B2 = 14, B3 = 15, B4 = 16,
      B5 = 17, B6 = 18.
- [ ] Bring the PDF copy on a USB stick in case the room's PC has no
      PowerPoint.
- [ ] Only plan the live demo if the VM is on your laptop and you've tested
      it that morning (see [`DEMO.md`](DEMO.md)).
