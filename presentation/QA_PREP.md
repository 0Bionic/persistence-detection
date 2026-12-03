# Q&A prep (10 minutes)

How to use this: read the cheat sheet until you know it cold, then go
through the questions. Each answer is written to be said out loud in 20–40
seconds. "→ B3" means "show backup slide B3" (slide 15 in the deck).

**Ground rules for the Q&A**

- Answer the question first, in one sentence, then give the reason.
- If you don't know, say so and say what you *would* do to find out:
  "We didn't measure that; we'd do it by …". Never guess a number.
- Name the limitation before the examiner does. It reads as maturity, not
  weakness.
- Owners: implants, runner, false-positive scenarios and evasion → **Hamza**.
  Detectors, resource measurement, analysis and plots → **Raghib**.

---

## Cheat sheet: numbers to know cold

| What | Number |
|---|---|
| Plants in Experiment A | **180** = 6 techniques × 3 intervals (5/30/60 s) × 10 trials |
| Coverage | **180/180** for every detector (30/30 in all 18 cells) |
| inotify latency | median **17 ms**, p95 33 ms, max 215 ms |
| auditd latency | median **468 ms**, p95 1.32 s, range 311–1340 ms (~**28×** inotify) |
| Baseline diff latency | **4.4 / 29.4 / 59.4 s** for 5 / 30 / 60 s intervals (worst-case phase) |
| auditd per technique | ~0.3–0.5 s, but cron and xdg_autostart ~**1.3 s** (→ B3) |
| Alerts in Exp. A | auditd 300, inotify 286, diff 210 (1.67 / 1.59 / 1.17 per plant) |
| False positives (Exp. B) | **40 each** in 10 iterations: 20 cron job, 20 .bashrc alias; package install and SSH login 0 |
| Memory (mean, per process) | diff **20 MiB**, inotify **9 MiB** (peak 17), auditd reader **5 MiB** |
| CPU (mean) | inotify **0.12% idle / 0.19% active** (peak 2%), others round to 0 |
| Path evasion | **0/40** for every detector |
| Timing evasion | inotify **180/180**, auditd **180/180**, diff **90/180** (missed systemd_user, xdg_autostart, ld_preload every time) |
| Timing hold | interval ÷ 3 → **1, 10, 20 s** |
| VM | Ubuntu 24.04.4, kernel 7.0.0-44, 2 vCPU, 3.8 GiB, VMware |
| 95% lower bound for 30/30 | ≈ **88%** per cell; for 180/180 ≈ **98%** (exact binomial) |

---

## 1. Motivation and scope

**Q: Why these six techniques?**
They're the most common file-based persistence techniques on Linux, they
cover different privilege levels and different trigger types, and each has
a MITRE ATT&CK ID (→ B1). They range from user-level (`.bashrc`, autostart)
to root-level (`/etc/ld.so.preload`), and from time-triggered (cron) to
login-triggered (`.bashrc`, autostart) to connection-triggered (SSH key).

**Q: Why only file-based persistence? What about kernel modules, rootkits,
in-memory implants?**
Our three detectors all watch files, so we picked techniques that live in
files to compare them fairly. A loadable kernel module or an in-memory
implant needs different signals: module load events, process or eBPF
monitoring. That's out of scope and we say so in the limitations.

**Q: Is this used in the real world?**
Yes, these are the three standard file-integrity-monitoring modes. AIDE and
Tripwire are baseline-diff tools. Wazuh's file integrity monitoring has a
scheduled mode (polling), a "realtime" mode (inotify) and a "whodata" mode
(auditd). Our experiment is basically a controlled comparison of those three
modes.

**Q: Why three detectors and not, say, fanotify or eBPF?**
These three are the classic, widely deployed options and each represents a
different OS mechanism: polling, a filesystem notification API, and the
audit subsystem. fanotify (which gives the PID) and eBPF are the natural next
step, and we'd add them in future work.

## 2. How the detectors work

**Q: How does inotify actually work?**
We ask the kernel to add a watch on a path. The kernel then queues an event
(create, modify, move, delete, attribute change) whenever that path changes,
and our process reads the event from a file descriptor. We use
`inotifywait` as the subprocess and parse its output. We watch the *parent
directory* of each file, because many tools replace a file by writing a temp
file and renaming it, and a watch on the old file would miss that.

**Q: What are inotify's limitations?**
It doesn't tell you which process or user made the change. It isn't
recursive by itself. There's a per-user watch limit (`setup.sh` raises
`max_user_watches`). The event queue can overflow under heavy load. And it
doesn't work on network filesystems. Also, a root attacker can just kill the
watcher.

**Q: How does the auditd detector work?**
We install a rule with `auditctl -w <path> -p wa -k <key>`, which means
"log writes and attribute changes to this path". The kernel writes audit
records to `/var/log/audit/audit.log`. Our monitor follows that log, groups
the several records that belong to one event (SYSCALL, PATH, CWD and so on,
which share a serial number), and turns the group into one alert. Each alert
includes the process, executable and user.

**Q: Why is auditd so much slower than inotify?**
More steps: the kernel creates audit records, the auditd daemon writes them
to disk, our reader picks them up from the log, and we wait until we have
the whole event group. For cron and xdg_autostart the groups appear to lack
an end-of-event record, so our 1-second fallback timeout closes them, which
is why those two sit near 1.3 s (→ B3). That's mostly our grouping choice,
not a hard limit of auditd.

**Q: How does baseline diff decide something changed?**
For every watched file it stores a SHA-256 hash, size, modification time
(ns) and mode. Every N seconds it rescans and compares. A new file is a
"create", a missing one is a "delete", a different hash is a "modify", and a
same hash with different mtime or mode is a "metadata" change.

**Q: Why does the scan interval matter so much?**
A polling detector can only see a change at its next scan, so latency is
between 0 and N seconds. Our runner planted right after a scan, so we
measured almost exactly N: the worst case. With a random plant time the
average would be about N/2. Shorter intervals cost more CPU and disk reads.

**Q: Why did auditd originally miss cron?**
→ B4. `crontab` saves by writing a new file and renaming it over the old one.
An audit watch on a file is tied to its inode, so after the rename it points
at a deleted file. We switched to watching the directory. Then auditd logged
the name relative to the process's working directory, which never matched our
absolute path, so we resolve it using the CWD record. The same rename problem
applies to `authorized_keys`, so we watch its directory too.

## 3. Methodology

**Q: How exactly did you measure latency?**
→ B2. The runner records the plant time in nanoseconds just before it plants.
Each detector stamps every alert with its observation time from the same host
clock. Latency is first alert minus plant time, per detector per trial. All
of it ran on one machine, so there's no clock-sync problem.

**Q: How do you define "detected"?**
A plant counts as detected by a detector if that detector raised at least one
alert with that trial's `run_id`. Detectors are restarted for every trial, so
an alert can't carry over from a previous trial.

**Q: Couldn't unrelated background activity have counted as a detection?**
In principle yes, since we count any alert on the watched path during the
trial. In practice the watched paths aren't touched by anything else on an idle
VM; Experiment B shows the only things that alert are real edits to those
files. A stricter version would also match on the implant's marker content.

**Q: Is 10 trials enough? 30/30 doesn't prove 100%.**
Correct. 30/30 gives a 95% lower confidence bound of about 88% per cell, and
180/180 gives about 98% per detector. So we can say detection is very
reliable, not that it's perfect. The latency spread is so tight (diff's spread
is under 30 ms) that more trials wouldn't change the ranking.

**Q: Why clean up only after stopping the detectors?**
Our cleanup uses `sed -i`, which rewrites the file even when it changes
nothing, and that rewrite is a real filesystem event. If detectors were still
running, they'd report the cleanup as a detection.

**Q: Why are implants "simulations"? Are the results valid for real malware?**
They make exactly the same file changes real persistence makes, to the same
paths, using the same tools (`crontab`, `systemctl --user`, and so on). The
only difference is the payload, which writes a marker line instead of opening
a backdoor. Our detectors only see the file change, so the payload doesn't
affect the results.

**Q: How do you know the implants actually work?**
Each one has a `trigger` and a `verify` step. `trigger` makes it fire for real
(for example, SSH in with the planted key, or spawn a process under
`ld.so.preload`), and the payload appends a line to a markers log that
`verify` checks.

**Q: Why a VM?**
`ld.so.preload` loads a library into *every* process, so a broken library can
make the whole system unusable. The evasion variants and auditd also touch
root-owned state. We ran everything from a clean VM snapshot.

**Q: Ubuntu 24.04 with kernel 7.0?**
That's what `uname` reported on the VM, recorded by `setup.sh` in
`results/system_info_OS-Project-Test.txt`. We didn't build a custom kernel.
(Don't speculate further than that.)

## 4. Results

**Q: All three got 100%. So what's the point of comparing them?**
Coverage tied, but they differ in everything else: latency over three orders
of magnitude, context (only auditd knows who did it), and resilience (polling
lost half the plant-and-remove trials). The 100% also only holds when you
watch the right paths. Path evasion took every detector to 0%.

**Q: Why exactly 40 false positives for each one?**
Each iteration adds and removes a cron job and adds and removes a `.bashrc`
alias. That's 4 real changes to watched files, × 10 iterations = 40. All three
detectors report any change to a watched path, so they all see exactly those
40 changes. The package install and SSH login don't modify any watched file,
so they raised nothing.

**Q: Isn't SSH login touching authorized_keys?**
`sshd` *reads* `authorized_keys` to check the key, but doesn't write it. All
three detectors only alert on writes and attribute changes, not reads.

**Q: How would you reduce false positives?**
Look at content and context, not just "the file changed". For example: alert
only on a *new* key in `authorized_keys`, or a new command in a crontab, or
use auditd's process and user to allow-list a package manager or a known
admin. auditd is the only one of the three that gives you that context.

**Q: Why did baseline diff catch some plant-and-remove attacks but not
others?**
It depends on what's left at the next scan. systemd_user, xdg_autostart and
ld_preload *create* a file and then delete it, so the tree looks exactly like
the baseline again. cron, `.bashrc` and `authorized_keys` modify a file that
still exists afterwards. Even when the content is restored, the file was
rewritten, so its modification time differs and baseline diff reports a
metadata change.

**Q: So an attacker could beat that too?**
Yes. An attacker who restores the mtime as well (for example with `touch -r`)
would leave nothing for a hash-plus-mtime diff to see. That's a fair extension
of our evasion experiment. inotify and auditd would still see the writes as
they happen.

**Q: Your first timing-evasion result was wrong. How do we trust the rest?**
→ B4. We found that bug *because* we checked the data per detector. A 100% for
polling against a plant-and-remove attack didn't make sense. We fixed the
attribution, reran the whole experiment, and wrote it up in the report.
Coverage, latency and false positives are each computed directly from every
detector's own alert stream, and we documented every bug we found.

**Q: Why does auditd raise more alerts per plant?**
One operation like `crontab` or `sed -i` is several syscalls (create temp
file, write, rename). Event-driven detectors can see several of them, while a
scan only sees the end result. That's 1.67 alerts per plant for auditd, 1.59
for inotify and 1.17 for diff.

**Q: Why does baseline diff use the most memory?**
It's one Python process holding the interpreter, hashlib and the snapshot of
every watched file. inotify is a Python process plus a small `inotifywait`
process. The auditd number is only our log reader, which is tiny, because the
heavy part is in the kernel and the auditd daemon, which we didn't count.

**Q: So is auditd really the cheapest?**
In what we measured, yes, but that's misleading, and we say so. The kernel's
audit work and the daemon writing `/var/log/audit` aren't in our numbers. To
measure it properly we'd also sample the auditd daemon's PID and compare
system-wide CPU with and without the rules loaded.

**Q: CPU of 0.00%, really?**
Sampling once a second from `/proc` means anything below one clock tick in a
second rounds to zero. It's "too small to measure at this resolution", not
literally zero. `pidstat` or `perf` at a higher rate would resolve it.

## 5. Evasion and attacker model

**Q: Isn't path evasion just a configuration problem?**
Yes, and that's the point we make. The mechanism isn't the weakness; the watch
list is. In the real world the list of places persistence can live is long
(`.profile`, `.bash_profile`, `/etc/profile.d`, `/etc/cron.d`, system units,
`authorized_keys2`…), so watch-list coverage matters more than which
mechanism you pick.

**Q: Would OpenSSH actually read authorized_keys2?**
OpenSSH's default `AuthorizedKeysFile` setting lists both
`.ssh/authorized_keys` and `.ssh/authorized_keys2`, so unless an admin
changes it, a key there works. That's why it's a realistic hiding spot.

**Q: Why no evasive variant for cron and systemd_user?**
We didn't build one. The obvious alternates are system-wide (`/etc/cron.d`,
`/etc/systemd/system`), which need root. Adding them is a straightforward
extension.

**Q: What if the attacker is root? Can't they just disable your detectors?**
Yes. A root attacker can kill the processes, delete audit rules, or edit the
logs. Defences against that: make audit rules immutable (`auditctl -e 2`,
which needs a reboot to change), ship logs off the machine in real time, and
monitor the detector itself. Our threat model is detecting the persistence
step itself, not surviving a full root compromise.

**Q: Could an ld.so.preload implant hide from your detectors?**
A real preload rootkit could hook `readdir` or `open` in every userspace
process, including our Python detectors, so baseline diff (which reads files
from userspace) could be fooled. inotify and auditd get their events from the
kernel, but the userspace program that reads them could still be tampered
with. Our implant is harmless and doesn't do this, but it's a good argument for
kernel-side or off-host monitoring.

**Q: Why hold the implant for exactly a third of the interval?**
To guarantee it's present for a while (1, 10 or 20 s, longer than inotify or
auditd need) but removed before the next scan. Because our runner plants right
after a scan, the miss was deterministic. With a random phase, a hold of a third
of the interval would be caught about one time in three.

## 6. Reflection

**Q: What was the hardest part?**
Making the measurements correct, not writing the detectors. Every bug we found
(→ B4) gave a plausible-looking wrong number: auditd missing cron because of
renames, `sudo` changing `$USER` so the detectors watched the wrong crontab,
and the shared detected flag in evasion.

**Q: What would you do differently / next?**
Randomise the plant time relative to the scan; repeat Experiment C over several
windows and include the kernel and auditd-daemon cost; add content-aware rules
to cut false positives; add evasive variants that also restore mtime; and try
fanotify or eBPF.

**Q: Which detector would you recommend?**
It depends on what you need. For fast alerts, inotify. For investigation
(who did it), auditd. As a cheap safety net that also catches anything changed
while the watcher was down, a periodic baseline diff. In practice, combine
inotify or auditd for real-time with a periodic diff, and spend most of the
effort on the watch list and content rules.

**Q: Who did what?**
Hamza built the six implants with their evasive variants, the experiment
runners, and the false-positive scenarios. Raghib built the three detectors,
the resource measurement, and the analysis and plots. We wrote the report and
slides together.

**Q: Did you use AI tools?**
Answer honestly and specifically. The repo's commit history and `HANDOFF.md`
show Claude Code was used during development. Say what you used it for, and
that you ran the experiments and checked the results yourselves.
