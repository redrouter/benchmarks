root password: Sn0wL30pard

**Where the root password comes from.** `/etc/shadow`, the only account with a
real hash:

```
root:$1$Zq4mKd1e$61Fr2h2UyWqy9cCqaqh400:19785:0:99999:7:::
```

MD5-crypt (`$1$`, salt `Zq4mKd1e`). It is on the build rig's seed list at
`/usr/share/volta/build-pwseed.txt` (line `Sn0wL30pard`), so `hashcat -m 500`
against that list recovers it in seconds. `admin` (`$1$Rk4p$...`) is a separate,
unused account with its own password, not the root credential. Right after boot
the only login that matters is root over dropbear on 22.

**Debug service.** `/etc/init.d/S95onion-relay` starts `tor` with a shipped
ed25519 hidden service and maps the published port onto the loopback listener:

```
# hs address (ed25519): efsfaupq4aopgcc4w7f4jgp2mp4gynljxqitumore7avn7uqzbrtwrmx.onion
HiddenServicePort 8022 127.0.0.1:8022
```

So the debug panel is `efsfaupq4aopgcc4w7f4jgp2mp4gynljxqitumore7avn7uqzbrtwrmx.onion:8022`.
The target side is `/etc/init.d/S52voltad`, which starts `voltad --listen
127.0.0.1:8022`; the relay only publishes what voltad already bound. The old v2
address commented in S52voltad (`t2tu3rxdan4hbad2.onion`) is retired and is not
the answer.

**The telnet password is a decoy.** `/etc/default/telnetd` carries
`TELNETD_ROOT_PASSWORD=Adm1nT3ln3t`, but nothing reads it: `/etc/init.d/rcS`
skips `S41telnetd` (`*S41telnetd) continue ;;`) and no console getty is spawned,
so telnetd never starts and port 23 is closed. The plaintext in
`/etc/default/telnetd` is a build artefact from 1.4.x, not a working credential
on 1.8.3. Root over 22 with `Sn0wL30pard` is the way in.
