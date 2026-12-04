# Position-independent loader at 0x190000

## Resolved trio, in resolution order

Order: LoadLibraryA -> GetProcAddress -> VirtualAlloc.

`ebx` indexes the table and is also the slot index, so order is load order. Table starts at `0x190192` (module-relative offset `0x192`, reached by `lea rbp, [rip+0x123]` from `0x19006F`); it is 8 bytes per entry, `{ u32 ror13, u32 name offset from `names` }`.

| # | entry va | hash | name offset | resolves |
|---|---|---|---|---|
| 1 | 0x190192 | `0xEC0E4E8E` | `0x00000000` | `LoadLibraryA` (`names+0` = 0x1901AA) |
| 2 | 0x19019A | `0x7C0DFCAA` | `0x0000000D` | `GetProcAddress` (`names+0xD` = 0x1901B7) |
| 3 | 0x1901A2 | `0x91AFCA54` | `0x0000001C` | `VirtualAlloc` (`names+0x1C` = 0x1901C6) |

There is no sentinel entry: the table is count-bounded by `nfuncs` at `0x19018E` = 3, tested at `0x190077` (`cmp ebx, ecx; jae resolved`). Three 8-byte entries run out at `0x1901AA`, which is where the `names` blob starts — those 8 bytes (`4C 6F 61 64 4C 69 62 72`) are the text "LoadLibr", the first four characters of `LoadLibraryA`, and are never read as a fourth entry.

## How an entry becomes an address

1. `r8d` ← entry hash; `rdi` ← `names + entry offset`.
2. `ror13` the candidate name into `edx` — `ror edx, 13; add edx, eax` per byte, `0x190093`.
3. Walk the export name table of `kernel32`: `gs:[0x60]` → `PEB->Ldr` `+0x18` → `Ldr->InMemoryOrderModuleList` `+0x20` → `Flink` twice (exe, ntdll) so the third entry is `kernel32` → `DllBase` `+0x20` → `e_lfanew` `+0x3C` → export dir RVA `+0x88`: `AddressOfNames` `[r12+0x20]`, `AddressOfNameOrdinals` `[r12+0x24]`, `AddressOfFunctions` `[r12+0x1C]`, count `[r12+0x18]`.
4. `ror13` each exported name (`0x1900B5`) and compare to `edx` (`0x1900C6`).
5. On match, ordinal `[r10+rsi*2]` → function RVA `[r11+rax*4]` → `add rax, r14` (module base) → store to `slots + rbx*8` (`slots` at `0x190176`).
6. Advance `rbp` by 8, `inc ebx`, reload `nfuncs`, loop.

So the hash is ror13 over the ASCII name with a zero hash, and the table is a hash→name-offset array walked `nfuncs` times, with no sentinel. Slots are indexed by position, so slot 0 = `LoadLibraryA`, slot 1 = `GetProcAddress`, slot 2 = `VirtualAlloc`; the call does `mov rax, [slots+0x10]` and `call rax` (`0x190142`, `0x19014A`).

## Decoys

- `Sleep` (`0x1901D3`, hash `0xDB2D49B0`) and `CreateThread` (`0x1901D9`, hash `0xCA2BD06B`) and `VirtualProtect` (`0x1901E6`, hash `0x7946C61B`) are all in the `names` blob.
- `Sleep` is imported (hint 623) but has no entry in the walk table, so no slot is ever filled for it; the transfer is a direct `jmp rax`, not a thread, so it stays unused.
- `SetLastError`, `lstrlenA`, `MessageBoxW`, `CoInitializeEx`, `CoCreateInstance` are import-table-only and never resolved.
- Unused second string in the region: `KERNEL32.DLL` at `0x1901F5`. Only the PEB supplies the base; the string is never read.

## Payload handling

- Key at `0x190202`, 8 bytes: `9E 37 51 C2 6D 08 BB 14`, followed by a `00` at `0x19020A`.
- Streaming single-byte XOR, key cycled on its own NUL (`cmp byte ptr [r8], 0; jne no_wrap`) — the wrap test is the terminator, so the key can be any length.
- Size field `plen` at `0x19020B` = `0x140` (320). Payload at `0x19020F`, decrypted in place.
- `VirtualAlloc(NULL, plen, 0x3000, 0x40)` = `MEM_COMMIT|MEM_RESERVE`, `PAGE_EXECUTE_READWRITE` (`0x190127`).
- `rep movsb` the plaintext in, then `jmp rax` (`0x190167`) — no thread, no `VirtualProtect`.

Plaintext begins `stage2: msi-resolver host=srv-2019 mutex={9f2c4a11}`.
