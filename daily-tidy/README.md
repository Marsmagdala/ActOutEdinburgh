# daily-tidy

End-of-day file sorter. Every evening it sweeps loose files off your Desktop
and Downloads into an organised, **cloud-synced** folder tree — so nothing
ever lives only on one machine again.

## How it sorts

The tree mirrors the φ system:

```
φ Sorted/                     ← lives inside iCloud Drive or Google Drive
├── Projects/
│   ├── Act Out/              ← filename mentions "act out", "improv", …
│   ├── Worlds End/
│   ├── align/
│   ├── bigup_mandem/
│   └── ...
├── Music/                    ← wav, mp3, Logic/Ableton projects, stems
├── Video/
├── Images & Design/
├── Writing/
├── Admin/                    ← pdf, spreadsheets, invoices, forms
├── Code/
├── Archives/
├── _Inbox/                   ← anything it couldn't confidently place
└── tidy-log.txt              ← record of every move
```

Rules, in order:

1. **Project keywords beat file type** — `act-out-flyer.png` goes to
   `Projects/Act Out/`, not `Images & Design/`.
2. Otherwise files route by extension (see `config.json`).
3. Unknown extensions and loose **folders** go to `_Inbox/` for you to triage
   by hand. The script never guesses and never deletes or overwrites —
   name collisions get ` (1)`, ` (2)` suffixes.
4. Files modified in the last hour are left alone (they may still be in use —
   a download mid-flight, a bounce mid-export). They'll be picked up tomorrow.

## Setup (new machine, ~5 minutes)

1. Get this folder onto the machine (clone the repo or download the files).
2. Make sure iCloud Drive **or** Google Drive for desktop is signed in —
   the script auto-detects whichever it finds and creates `φ Sorted` inside
   it. To force a specific location, set `destination_root` in `config.json`
   (e.g. `"~/Library/Mobile Documents/com~apple~CloudDocs/φ Sorted"`).
3. Do a rehearsal — shows every move it *would* make, touches nothing:

   ```
   python3 tidy.py --dry-run
   ```

4. Happy with it? Run it for real:

   ```
   python3 tidy.py
   ```

### Automate nightly — Mac

Edit `com.marc.daily-tidy.plist` and replace
`REPLACE_WITH_YOUR_USERNAME`/path with the real path to `tidy.py`, then:

```
cp com.marc.daily-tidy.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.marc.daily-tidy.plist
```

It now runs every evening at 21:00. Change the hour in the plist if you like.

### Automate nightly — Windows

```
schtasks /create /tn "daily-tidy" /tr "python C:\path\to\daily-tidy\tidy.py" /sc daily /st 21:00
```

## Tuning it to you

Everything lives in `config.json`:

- **projects** — add a project and its filename keywords the day you start it.
  This is the highest-value habit: one line here means every file you touch
  for that project auto-files itself.
- **types** — where each extension goes.
- **sources** — folders to sweep (default: Desktop + Downloads).
- **min_age_minutes** — how long a file must sit untouched before it's moved.

## The one rule that matters

`_Inbox/` is a holding pen, not a home. Glance at it when the evening run is
done — if the same kind of file keeps landing there, add a keyword or
extension to `config.json` and it'll sort itself from then on.
