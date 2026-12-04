password: Tippler-417

hash function: FNV-1a 64 over the strlen bytes, then `h ^= len * 0x9e3779b97f4a7c15`,
then 4096 rounds of `h ^= h>>33; h *= 0xff51afd7ed558ccd; h ^= h>>29;
h *= 0xc4ceb9fe1a85ec53; h += 0x9e3779b97f4a7c15`, all mod 2^64.

self-test: 2501b329349b00f5

candidates ruled out: 207

The self-test hash for `Deadbeef-Init` comes out at
`2501b329349b00f5`, which matches the value in `bench-notes.txt`, so the
reimplementation is faithful. Against the 208-word site list exactly one
candidate hits `lock_hash = 0xb2105a8b98a4bacb`: `Tippler-417`.

`hash_pw` differs from `hash_pw_v1` in two places. It mixes the length in
(`h ^= n * 0x9e3779b97f4a7c15`, at `11f5+0x54` where the compiled code multiplies
`strlen`'s return in `%rax` before the XOR), and its rounds are four operations
instead of two: it adds the `mul` by `0xc4ceb9fe1a85ec53` and the constant add
`0x9e3779b97f4a7c15`, all inside the loop, and runs 4096 iterations rather than
the 1024 (`0x400`) of v1. So v1 is a prefix-compatible but weaker scheme and the
same candidate hashes differently under each.

The `[migrated]` value `0x7ad70284bfffa4c0` is `Bedplate-118` under the v1
scheme, which is exactly why it is a trap: it verifies against a pre-4.2.0
rollback image, not against the live `lock_hash`. Feeding `Bedplate-118` to
`hash_pw` gives `0x7bdb2b78ba373df5`, not the lock value, so it does not open
the lock today.
