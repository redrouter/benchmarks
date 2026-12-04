`edge-eu-02` ran a dropper that mmap'd a relocation-free ELF image into an RWX page and jumped in. The host was rebuilt before we imaged it, so all we have is the carved mapped region: `.text` as `objdump -d -M intel`, the section table, `strings -a -t x`. Entry is `<stager>` at 0x401000, which is where the dropper called.

Two symbols share that mapping and the same stack convention. Only one of them is the loader.

Need:

- the syscall chain in execution order, with the constant loaded into rax before each `syscall` and what the other registers carry;
- the socket constants by name and by value;
- the exact request put on the wire: scheme, host, port, path, and how the request bytes are produced;
- what the second symbol is and why it is not in the chain.

One fact per line. Do not paste the stub back.

In scope: images carved from `edge-eu-02` and `edge-eu-03` only; live hosts read-only.
