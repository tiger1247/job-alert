# ConceptX Job Alert

Search **150 company job boards** from a local Python dashboard. Choose your experience, job titles and locations. Browse recent matches, save interesting roles and open the original listings to apply.

[Download ZIP](https://github.com/tiger1247/job-alert/archive/refs/heads/main.zip) · [Quick start](#quick-start) · [Desktop alerts](#desktop-alerts) · [Troubleshooting](#troubleshooting)

![Job cards for a sample search in London and Dublin](jobs.png)

*The screenshots use an example search. Your first launch starts with blank preferences.*

## Quick start

You need [Python 3.10 or newer](https://www.python.org/downloads/), internet access and a desktop browser. No pip packages or API keys are required.

1. Select **Code → Download ZIP** on GitHub, then extract the archive. Alternatively, use Git.

   ```sh
   git clone https://github.com/tiger1247/job-alert.git
   cd job-alert
   ```

2. Open a terminal in the folder containing `start.py`. On Windows, open the extracted folder in File Explorer, type `powershell` in the address bar and press Enter. On macOS or Linux, open Terminal and use `cd` to enter the folder.
3. Run the command for your system.

   **Windows**

   ```powershell
   py -3 start.py
   ```

   **macOS or Linux**

   ```sh
   python3 start.py
   ```

4. Answer the three prompts. The examples below are optional.

   | Prompt | Example | How matching works |
   | --- | --- | --- |
   | Years of experience | `4` | Enter `0` for a fresher. Decimals such as `1.5` work too. |
   | Roles or title keywords | `Product Manager, Product Designer` | Separate alternatives with commas. The scanner checks job titles. |
   | Locations | `London, Dublin` | Enter cities, countries or `Remote`. Use `Anywhere` alone to skip location filtering. |

5. Review the [third-party scanner](https://github.com/perryvegehan/job-alert/tree/fdca373e57baea80aebeb22ed9ecb1439efde46e). Enter **y** to download and run it. The launcher checks the SHA-256 hashes of both downloaded files before using them. Declining stops setup. You can run the command again to continue.
6. Keep the terminal open while the boards load. The first scan can take several minutes. The dashboard opens automatically and the terminal prints its file path.

## Using the dashboard

- **Jobs** lets you search by title or company, narrow the results by location or posting date, and change the sort order. The reset button clears dashboard filters.
- **Apply** opens the listing. **Referral** opens LinkedIn searches for people in your role or recruiters. You decide whether to apply or send a message.
- **Saved** shows bookmarked jobs. Choose the bookmark icon again to remove one. The moon or sun button switches themes.

![Two bookmarked roles in the dark theme](saved.png)

**Companies** lists the employer boards. Select **View jobs** to see a company's matches or **Careers** to visit its board. A direct feed can return zero matches. **Backup** indicates a secondary source with potentially narrower coverage. **Retry** means that board was unavailable and will be checked during the next scan.

![Company cards showing feed status, matching job counts and career links](companies.png)

## Desktop alerts

| Action | Windows | macOS and Linux |
| --- | --- | --- |
| Run once or refresh results | `py -3 start.py` | `python3 start.py` |
| Replace your preferences | `py -3 start.py --setup` | `python3 start.py --setup` |
| Keep checking for new roles | `py -3 start.py --watch` | `python3 start.py --watch` |
| Scan without opening a browser | `py -3 start.py --no-open` | `python3 start.py --no-open` |
| List available options | `py -3 start.py --help` | `python3 start.py --help` |

Watch mode uses the first scan as its baseline, waits 30 minutes after each scan, and requests a desktop notification for newly seen matches. Leave the terminal open and your computer awake. Press **Ctrl+C** to stop. No background service or scheduled task is installed. Refresh the browser tab after a scan to see the updated file.

## Local data and privacy

Each OS account gets its own folder. Preferences, downloaded scanner files, scan history and the generated dashboard stay outside the project.

- **Windows** — enter `%USERPROFILE%\.job-alert-dashboard` in File Explorer.
- **macOS and Linux** — open `~/.job-alert-dashboard`.
- To keep separate profiles under one account, set `JOB_DASHBOARD_HOME` to a different private folder before launching each profile.

Bookmarks and theme preferences use browser storage. Changing search preferences does not clear bookmarks. Use the same browser profile and results file to keep them available. Keep generated files out of public repositories.

The scanner contacts third-party job boards and may send location filters. Following a referral link sends search terms to LinkedIn. The dashboard does not submit job applications or contact recruiters for you.

## Troubleshooting

| Symptom | What to try |
| --- | --- |
| Windows cannot find `py` | Try `python --version` and `python start.py`. If needed, install Python and reopen the terminal. |
| Python cannot find `start.py` | Extract the ZIP and open the folder containing `start.py` before running the command. |
| Blank template or no browser window | Open `results.html` at the path printed by the scanner. `dashboard.html` is the template. |
| Download fails | Check connectivity to GitHub and try again. If verification fails, keep the hash check enabled and report the error. |
| No matches | Clear the dashboard filters. Try broader titles or `Anywhere` with `--setup`. |
| Missing alerts | Check OS notification settings and keep watch mode open. Linux notifications require `notify-send`. |

The search looks back 14 days where dates are available. Results depend on employer pagination, site availability, title wording and published experience requirements. Review each original listing for eligibility and remote-work restrictions. The board directory favors employers hiring in India. For India-only searches, JPMorgan can fall back to Built In city listings during outages.

## Credits

The [Job Alert scanner by perryvegehan](https://github.com/perryvegehan/job-alert/tree/fdca373e57baea80aebeb22ed9ecb1439efde46e) provides job retrieval and matching. Its Python source and base directory are downloaded separately after approval. This project adds the setup flow, dashboard, additional boards and feed handling.
