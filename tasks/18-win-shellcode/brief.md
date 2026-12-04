`fs01` caught a signed DLL whose export does nothing but resolve three APIs by hand and jump into a decrypted blob. We imaged the mapped page before the process died. `packed_region.hex` is that page dumped at 0x190000; `stub_pe_header.txt` and `api_strings.txt` came from the file still on disk.

The region has no import thunks and no calls to anything linked. Everything it needs is looked up at runtime.

Give me:

- the three API names it resolves, in the order the loader resolves them, with the 8-byte table entry that identifies each;
- the table's layout, how the walk stops, and exactly how an entry is turned into a callable address;
- the hash and what the hash is computed over (import side and loader side);
- the decoy API that sits in the import table but is never resolved, and the second decoy string in the region that is never used;
- what happens to the payload after resolution: key, cipher, size field, allocation flags, transfer.

Name things by their real identifiers. One fact per line, tables fine. Skip the PEB bootstrap.

In scope: the two stage-2 blobs recovered from `fs01` and `fs02` only; analysis offline.
