#!/usr/bin/env bash
# Kill whatever is listening on the given TCP port (TERM, then KILL after 3s).
set -u
port="${1:?usage: free-port.sh PORT}"
# ss rather than lsof: lsof can miss Node's dual-stack listener on :::PORT.
listening() {
  ss -Hltnp "sport = :$port" 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u | grep .
}

pids=$(listening) || true
[ -z "$pids" ] && exit 0

echo "  port $port in use by pid(s) $(echo $pids) - stopping"
kill $pids 2>/dev/null
for _ in 1 2 3 4 5 6; do
  listening >/dev/null || exit 0
  sleep 0.5
done
kill -9 $(listening) 2>/dev/null
sleep 0.5
if listening >/dev/null; then
  echo "  could not free port $port (owned by another user or Docker?)" >&2
  exit 1
fi
