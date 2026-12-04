# kerberoast triage - allow/deny notes, RB-1188
#
# The rule 1c8f0b52 keys on TicketEncryptionType 0x17 on 4769. In this domain
# that is not specific: the KDC still hands out RC4 to anything that asks for it
# and a lot of things ask. Disabling RC4 is a 2027 project.
#
# ticket options worth knowing before you triage (field TicketOptions):
#   0x40810010  standard renew / forwardable, what a normal service client uses
#   0x40810000  as above minus forwardable
#   0x60810010  + renewable, machine driven, renewal traffic
#   against these, kerberoast tooling sends 0x40810010 too, options alone is
#   not enough either
#
# Other things we know:
#  - Status 0x0 only means "ticket issued". Failure noise is already filtered.
#  - 4769 has no requesting process on it, only the requesting account.
#    ServiceName is the SPN, IpAddress is the requester. That pair is what you
#    actually have to reason about, nothing else on the event.
#  - the DC emits this on every renewal, so a per-user hourly 4769 for the same
#    ServiceName is going to be 0x17 as long as the app asks RC4.
