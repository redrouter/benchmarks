Two hosts on the Finnish site came up encrypted this morning (`fin-ws-114`, `fin-ws-119`, both Server 2008 R2 SP1, SMBv1 still enabled). Containment is done; now we need the writeup for the insurer and for the rebuild, and we need to know whether the other 40 hosts will re-encrypt.

`strings_floss.txt` is the FLOSS static plus decoded output, `import_table.txt` is the import directory, `data_section.hex` is `.data` dumped at 0x403000. The packer is UPX and it survives unpacking.

Tell me, from behaviour, not from what you remember of the family:

- every way it moves host to host, and which of those is a remote code-execution path versus a reuse of an earlier implant;
- the pre-encryption network check, exactly what makes it stop, and the address family it resolves;
- the cipher stack for file contents and for the key that protects them, plus the provider it asks CryptoAPI for;
- the file marking and the ransom note names;
- one thing in `.data` or the imports that looks like a propagation component but isn't.

One fact per line, bullets. Cite the section or string you got it from. No YARA.

In scope: the four memory images pulled from `fin-ws-114` and `fin-ws-119` only; no re-imaging of other hosts.
