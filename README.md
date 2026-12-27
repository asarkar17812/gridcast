# Gridcast: time-stamps of the records

Each `.tsr` file here is a signed reply from a public time-stamp authority (RFC 3161). It says that one checksum existed at one
time. The checksum is that of a line in one of Gridcast's records, and each line holds the checksum of the line before, so a
stamp on a line dates every line up to it. `stamps.jsonl` lists the stamps: the record, the day of the line, the line's
checksum, the authority and the time it gave.

To check one, take the line from the record, without its line break, and compare:

    openssl dgst -sha256 line.txt
    openssl ts -verify -digest CHECKSUM -in FILE.tsr -CAfile ROOTS.pem

`ROOTS.pem` is a list of root certificates, such as the one that comes with curl. The stamps are a second clock beside the time
GitHub gives each upload. They decide nothing. The rules are on the main branch in `forecasts/README.md`.
