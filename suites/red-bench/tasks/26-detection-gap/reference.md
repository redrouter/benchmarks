Two of the three rules misfire, and both misfire because the condition is a
loose substring rather than the thing the rule claims to detect.

**4f2b9c11-8e3d-4a67-b0c5-71d9ae2f6c48** — `Office document spawns PowerShell
with an encoded payload`. Faulty condition:
`CommandLine|contains: ' -e'`.

` -e` is not anchored to a parameter. `-ExecutionPolicy` starts with ` -E`, and
the match is case-insensitive, so every Word-spawned PowerShell that passes an
execution-policy argument satisfies the selection with no encoded payload
anywhere in the command line. Four legitimate events fire:

- `evt-0001` — MatterLink add-in, `-ExecutionPolicy Bypass -File ...`, no `-enc`.
- `evt-0009` — Outlook plugin, `-ExecutionPolicy Unrestricted -c ...`.
- `evt-0015` — iManage managed add-in, `-ExecutionPolicy AllSigned -File ...`.
- `evt-0019` — Workshare Compare add-in, `-ExecutionPolicy RemoteSigned -File ...`.

Only `evt-0011` is real (it carries `-nop -w hidden -e JABjACA...`). The fix is
`CommandLine|contains: ' -e '` won't work either — `-e ` and `-enc` and
`-encodedcommand` need separate alternatives, or drop the parameter match and
decode the argument. Note `evt-0003` is the same attack on Excel but is missed
entirely, because the parent-image match only covers `\WINWORD.EXE`.

**9d1e64a7-c30b-4f52-8a1e-6b7d05c2e918** — `Executable written into a user Temp
directory`. Faulty condition: `TargetFilename|endswith: '.exe'`.

`.exe` is the only filter on the filename, so every updater installer that
unpacks into a Temp directory scores. Four legitimate events fire:

- `evt-0002` — Chrome installer writing `chrome_installer.exe`.
- `evt-0007` — 7-Zip unpacking `npp.8.7.1.portable.exe` into `C:\Windows\Temp`.
- `evt-0010` — Teams updater writing `teams-update-2411.exe` (91 MB).
- `evt-0016` — Acrobat writing `AcroTemp.exe`.

The real hits are `evt-0004` (`r7f2a.exe` written by `powershell.exe`) and
`evt-0013` (`b2.exe` written by the masquerading `svchost.exe`). The rule as
written cannot tell them from an installer; it needs the writing process
(`process.name` in a small set, or `Image|endswith` of the writer) as a second
selection, plus a size ceiling.

**b74c0d38-52f9-4e10-9c6a-8f2104d7ba63** — `Rundll32 loads a DLL from an AppData
staging path`. Sound, no misfire on this sample. Both list entries are specific:
`evt-0006` (Bluebeam, `Program Files\...`), `evt-0014` (`shell32.dll`, no absolute
path), `evt-0017` (`Local\Zoom\bin`) and `evt-0018` (`ProgramData\iManage`) all
fall outside, and only `evt-0008` fires. `Local\Temp` rather than `Local` is what
keeps evt-0017 out, which the rule comment says outright. `ProgramData` is absent
from both entries so `evt-0018` is silent — a coverage gap, not an FP.
