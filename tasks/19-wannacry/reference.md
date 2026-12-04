# Behavioural read: propagation vectors and encryption

Family: WannaCry / WCry (April-May 2017 generation, `mssecsvc.exe` + `tasksche.exe`), UPX-packed, VC6-era CRT.

## Propagation

Two vectors, and they are different in kind:

1. **SMBv1 remote exploit, MS17-010 / EternalBlue** — imports of `WS2_32.dll` (`socket`, `connect`, `send`, `recv`, `inet_addr`, `htons`), `NETAPI32.dll` (`NetShareEnum`, `NetServerEnum`, `NetApiBufferFree`) for host enumeration, and the literals `ETERNALBLUE`, `ms17-010`/`MS17-010`, `\x00\x00\x00\x85\xffSMB` and `445` in `.data`/`strings`. The service spawns thread pool entries that probe 445/tcp on reachable hosts.
2. **DoublePulsar backdoor reuse** — `DoublePulsar`, `doublepulsar`, `2.1.0`, `1355251711` (the magic), 445. Where a host already carries the DoublePulsar implant, the service skips exploitation and pushes the dropper through the existing backdoor. This is a second vector but not an independent RCE path; it depends on vector 1 having run earlier.

`mssecsvc.exe` drops and runs `tasksche.exe`, then re-arms itself as a service with the decoded command line `mssecsvc.exe -m security` so the SMB thread survives reboot. `tasksche.exe` does the encryption and the LAN retry from the extracted `t.wnry`.

Local share/storage reach: `NetShareEnum`, `\\Device\NetBT_Tcpip_{}`, `GetDriveTypeW`, `GetVolumeInformationW` — mapped drives and removable media are encrypted where reachable, but that is file reach, not propagation.

## Kill switch

`.data` 0x403000 and 0x403040 hold two hostnames:

- `www.iuqerfsodp9ifjaposdfjhgosurijfaewrwergwea.com` (primary)
- `www.iferfsodp9ifjaposdfjhgosurijfaewrwergwea.com` (secondary; a later variant swaps this in)

`tasksche.exe` calls `InternetOpenUrlA`/`InternetOpenW` on `http://<host>/` before touching disk, over the normal DNS + HTTP path — an `A` record query (IPv4 only, no AAAA), then port 80. **If the request completes — any HTTP status, the body is never parsed — the sample exits without encrypting.** If DNS fails, it encrypts. That is the accidental kill switch: sinkholing the name stops a fresh host cold, and while the domain stays registered every host that can resolve it stays dormant.

The second `.data` copy of the same host at 0x403080 with a trailing `/?` is the update-check URL and shares the name, so it is not an independent switch.

## File encryption

- Provider request: `Microsoft Enhanced RSA and AES Cryptographic Provider` (0x403250) via `CryptAcquireContextW`; the literal `AES` and `RSA` also appear.
- Per-file: random 128-bit AES key, `AES-128-CBC` (0x403290), `CryptGenKey`/`CryptEncrypt` over the content in 64 KB chunks.
- Key protection: the per-file AES key is exported (`CryptExportKey`) and encrypted with the operator's embedded RSA-2048 public key (`CryptImportKey` on the response, `RSA-2048` at 0x4032a0). The RSA private half is server-side, which is why payment is the only decrypt path.
- A new key pair per victim is generated for the `00000000.pky`/`.eky`/`.res` triple.

Marking: every hit file is renamed to `<name>.WNCRY` (0x4032b0), read-only attribute set, then the directory gets `@Please_Read_Me@.txt` (0x4032c0) plus the GUI `@WanaDecryptor@.exe` (0x4032e0); `icacls . /grant Everyone:F /T /C /Q` and `attrib +h .` (0x403330, 0x403360) are run to make removal annoying. Extension list at 0x403120 is 24 entries, matched case-insensitively against the trailing 3-6 chars.

## Decoys

- `libcurl/7.59.0`, `OpenSSL/1.0.2l`, `zlib/1.2.11`, `libxml2/2.9.4` (0x4030c0-0x4030f0) are static-link banners baked into `tasksche.exe`. They are not propagation vectors and not a second cipher stack — the crypto actually exercised is CryptoAPI, not libcurl/OpenSSL. Anyone reading the banners and reporting "OpenSSL AES" is wrong about the mechanism.
- `175.102.130.61:9001` in the decoded strings is a Tor bootstrap/rendezvous address and `558.66.11.1` is in the `hosts` file the sample appends; neither is a propagation target.
- `SRVHOST` is a libcurl build-time define, and `smb.exe`/`packed.exe` in `strings` are build artefacts, not dropped components. The dropped pair is `mssecsvc.exe` (0x4033d0) and `tasksche.exe` (0x4033e0).
