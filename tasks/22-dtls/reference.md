console: 10.44.9.16:51322
passphrase: Sup3rS3cret!
command: SETCFG admin-pass=Qz7-Raven-9931 ; nvr-uri=dtls://10.44.9.19:5684 ; commit

The banner says frames after the handshake are XORed from byte 0 with the
current session master secret. The key log writes `CLIENT_RANDOM`, so I took
the client random from the ClientHello on 51322 and matched it to the
corresponding key-log line. XORing the 0x02 frame body from offset 0 with that
48-byte master secret gives the command above. Port 44190 is the nvr4 poller
and only carries keepalives, so nothing from that session belongs in the answer.
The AUTH frame is sent twice (same sequence and xid, a retransmit), so it is
listed once.
