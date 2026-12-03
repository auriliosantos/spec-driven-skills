# Windows setup for pii-safe-analysis

The idea: the coding agent runs on your **normal user account** and the data lives on a **second account** (the *data account*). Windows file permissions keep the agent's account out of the data account's files. You carry scripts in one direction and checked results in the other.

```
Agent account (standard user)              Data account
<work>\                                    C:\Users\<data-account>\pii\
  to-admin\   scripts ──────► you copy ──►   tools\    reviewed scripts + pii_guard.py
                                             data\     real CSV/XLSX  (agent can't read)
  to-claude\  ◄── you copy approved ◄─────   staging\  raw outputs before you approve
  synthetic\  fake data for tests
```

The examples use `aurilio` as the agent account, `aurilio-adm` as the data account and `C:\Users\aurilio\pii-work` as `<work>`. Replace them with your own. On a domain machine, write accounts as `DOMAIN\name`; for local accounts use `$env:COMPUTERNAME\name`.

## 1. Agent account: must NOT be an administrator

In PowerShell, signed in as the agent account:

```powershell
whoami /groups | Select-String "S-1-5-32-544"
```

This must print **nothing**. If it prints a line, the account is in the local Administrators group and can raise itself to reach any folder, so the separation is weak. Ask IT to make it a standard user, or use a different account for the agent.

## 2. Agent account: create the work folders

```powershell
$work = "$HOME\pii-work"
$data = "$env:COMPUTERNAME\aurilio-adm"      # or "DOMAIN\aurilio-adm"
New-Item -ItemType Directory -Force "$work\to-admin", "$work\to-claude", "$work\synthetic" | Out-Null

# The data account may read scripts and write approved results, nothing else
icacls "$work\to-admin"  /grant "${data}:(OI)(CI)RX"
icacls "$work\to-claude" /grant "${data}:(OI)(CI)M"
```

Start your coding agent (e.g. `claude`) in `$work`.

## 3. Data account: create the data folders

Sign in to the data account with **Switch user** (Ctrl+Alt+Del → Switch user), not `runas` (see "Daily rules").

```powershell
New-Item -ItemType Directory -Force "$HOME\pii\data", "$HOME\pii\tools", "$HOME\pii\staging" | Out-Null
icacls "$HOME\pii"
```

The `icacls` output should list only `SYSTEM`, `Administrators` and the data account. If it shows `Users`, `Everyone`, `Authenticated Users` or the agent account, the folder is in the wrong place. Keep it inside the data account's profile.

Put the real files only in `pii\data\`. Never put them under the agent account, `C:\Users\Public`, `C:\Temp`, a USB stick, or a network share the agent account can reach.

## 4. Data account: install Python

Python from python.org installs **per user** by default, so install it again in the data account, or reinstall with "Install for all users". Then:

```powershell
python -m pip install pandas openpyxl tabulate
# only if your analyses need them:
python -m pip install scipy matplotlib
```

## 5. Copy and read the guard script once

On the first run, the skill places `pii_guard.py` in `<work>\to-admin\`. On the data account:

```powershell
Copy-Item C:\Users\aurilio\pii-work\to-admin\pii_guard.py $HOME\pii\tools\
notepad $HOME\pii\tools\pii_guard.py    # read it before using it
```

From now on, run only the copy in `tools\`.

## 6. Check that the separation works

Signed in as the **agent account**:

```powershell
Get-ChildItem C:\Users\aurilio-adm\pii\data
```

This must fail with **Access denied**. Then ask the agent to run the same command once; it must fail for the agent too. If either one lists files, stop and fix the permissions before using real data.

## Using it

1. In the agent session: `/pii-safe-analysis` with the header names, or with the output of:
   ```powershell
   # data account
   cd $HOME\pii
   python -I tools\pii_guard.py profile data\<file> --categories > staging\profile.json
   ```
   Read `profile.json` before you share it.
2. Answer the agent's questions about the analysis. It writes `to-admin\analysis_<slug>.py` and tests it on fake data.
3. On the data account:
   ```powershell
   cd $HOME\pii
   Copy-Item C:\Users\aurilio\pii-work\to-admin\analysis_<slug>.py tools\
   notepad tools\analysis_<slug>.py                        # review THIS copy
   python -I tools\analysis_<slug>.py --data data\<file> --out staging\<slug>
   ```
4. Look for `CHECK OK`, then read `staging\<slug>\summary.md` and any charts.
5. Copy the approved files to the agent account and tell the agent:
   ```powershell
   Copy-Item staging\<slug>\* C:\Users\aurilio\pii-work\to-claude\<slug>\ -Recurse -Force
   ```

`python -I` stops Python from loading modules from the current folder or the script's folder. The analysis script adds only `tools\` back, which is yours.

## Daily rules

- **Open the real data (Excel and so on) only in the data account's own session (Switch user).** Programs in the same desktop session can read the clipboard and capture the screen. Running a script with `runas /user:aurilio-adm powershell` from the agent's desktop works, but don't view raw data or unchecked outputs that way.
- **Review the copy in `tools\`, never the file in `to-admin\`.** The agent's account can still change the original after you've read it.
- **Copy, don't move,** results into `to-claude\`. A move inside the same drive keeps the data account's permissions, so the agent can't read the files.
- **Never accept Explorer's "You don't currently have permission… Continue" prompt** for the data folders from the agent account. It permanently adds that account to the folder's permissions.
- **When an analysis fails,** pass on only the `analysis failed: <ErrorType> at [...]` line. Never paste values, rows or full tracebacks from other tools.
- **Check your institution's rules.** With health data (LGPD), confirm with your data protection officer (*encarregado*) whether even aggregate results may be sent to an external AI service.
