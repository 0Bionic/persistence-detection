# Live demo runbook (optional, backup slide B6)

Only do this if the examiners ask for it, **or** you finish the talk early,
**and** the VM is running on your own laptop and you tested it that morning.
A failed live demo costs more than no demo.

## Before the presentation (same morning)

1. Boot the VM (Ubuntu 24.04, set up with `setup.sh`). Revert to the `clean`
   snapshot if you have one.
2. `cd ~/persistence-detection && git pull`
3. Open two terminals side by side and make the font big (Ctrl + Shift + +
   a few times).
4. Do one dry run of the steps below, then run the cleanup.

## The demo (about 60 seconds)

**Terminal 1: the defender**

```bash
python3 detectors/inotify_watch.py --experiment-id demo --run-id d1 \
  --technique shell_rc --output - | jq -c '{detector,operation,paths}'
```

Wait for the `[inotify] ready` line (it prints on stderr).

**Terminal 2: the attacker**

```bash
bash implants/shell_rc.sh plant      # adds a marked block to ~/.bashrc
```

Point at terminal 1: an alert appears within tens of milliseconds.

```bash
tail -4 ~/.bashrc                    # show what was planted
bash implants/shell_rc.sh cleanup    # removes it again (this alerts too)
```

Then stop the detector with **Ctrl-C** (it handles SIGINT; plain `kill` skips
its flush).

**What to say:** "The implant appended three lines to `.bashrc`. inotify got
the event from the kernel straight away. Notice the cleanup also alerted:
the detector can't tell an attacker's edit from an admin's edit, which is our
false-positive result."

## If something goes wrong

- No alert: check that terminal 1 printed `ready` before you planted.
- `jq: command not found`: drop the `| jq …` part; the raw JSON line is fine.
- Anything else: don't debug in front of the examiners. Say "I'll show you
  the recorded results instead" and go to slide 5 or 6.

## Always afterwards

```bash
bash implants/shell_rc.sh cleanup
grep -c pd-persist ~/.bashrc || true   # 0 means clean
```
