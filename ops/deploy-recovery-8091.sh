#!/bin/sh
# Isolated recovery release. No shared network, input owner or baseline restart.
set -eu
stamp=20261018-2245
root=/opt/semantic-v06-rtc
archive=/opt/version-archives/ws-recovery-$stamp
stage=$root/recovery-staging-$stamp
image=semantic-ws-h264-v07:recovery-$stamp
previous=semantic-ws-h264-v07:before-recovery-$stamp
expected=sha256:aad61e2356dbdcf17e4337653f5c6cce2e2f1bcc78a387b977ce1459b896fb16
current=$(docker inspect --format '{{.Image}}' semantic-rtc-v06-viewer-1)
test "$current" = "$expected"
test ! -e "$archive"
test ! -e "$stage"
mkdir -m 700 "$archive" "$stage"
docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' semantic-adaptive-v04-viewer-1 semantic-mobile-v05-viewer-1 semantic-mobile-access-tunnel-1 video-processor > "$archive/protected-before.txt"
docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' semantic-rtc-v06-viewer-1 > "$archive/viewer-before.txt"
ss -ltn > "$archive/listeners-before.txt"
curl --fail --silent http://127.0.0.1:8091/api/status > "$archive/status-before.json"
docker tag "$current" "$previous"
docker cp semantic-rtc-v06-viewer-1:/app/experiment_v07 "$archive/experiment_v07"
cp "$root/compose.ws.yml" "$archive/compose.ws.yml"
tar -xf /opt/recovery-overlay-$stamp.tar -C "$stage"
docker build --network none --build-arg BASE_IMAGE="$previous" -f "$stage/Dockerfile.recovery" -t "$image" "$stage"
docker run --rm --network none --entrypoint python "$image" -c 'from experiment_v07.server import application; from experiment_v07.delivery import SendWindow; from experiment_v07.diagnostics import TraceBook; import hashlib; from pathlib import Path; assert SendWindow(2400,20).hard_age_ms==4000; assert hashlib.sha256(Path("experiment_v05/codec.py").read_bytes()).hexdigest()=="3bf3d20f8b0db07e546368019e9437c2039458c4017efda1e14236a2a457a269"; print("Recovery image imports and unchanged encoder verified")'
rollback() {
    docker tag "$previous" semantic-ws-h264-v07:local
    SHM_READER_GID=1000 docker compose -f "$root/compose.ws.yml" up -d --no-deps --no-build viewer
}
trap 'rollback' HUP INT TERM
docker tag "$image" semantic-ws-h264-v07:local
if ! SHM_READER_GID=1000 docker compose -f "$root/compose.ws.yml" up -d --no-deps --no-build viewer; then
    rollback
    exit 1
fi
sleep 3
verify() {
    curl --fail --silent http://127.0.0.1:8091/api/status > "$archive/status-after.json" || return 1
    curl --fail --silent http://127.0.0.1:8091/api/diagnostics > "$archive/diagnostics-initial.json" || return 1
    docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' semantic-adaptive-v04-viewer-1 semantic-mobile-v05-viewer-1 semantic-mobile-access-tunnel-1 video-processor > "$archive/protected-after.txt"
    diff "$archive/protected-before.txt" "$archive/protected-after.txt" || return 1
    curl --fail --silent --output /dev/null http://127.0.0.1:8089/ || return 1
    curl --fail --silent --output /dev/null http://127.0.0.1:8090/ || return 1
}
if ! verify; then
    rollback
    exit 1
fi
docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' semantic-rtc-v06-viewer-1 > "$archive/viewer-after.txt"
ss -ltn > "$archive/listeners-after.txt"
trap - HUP INT TERM
printf 'Deployed %s; protected containers unchanged; rollback %s\n' "$image" "$previous"
