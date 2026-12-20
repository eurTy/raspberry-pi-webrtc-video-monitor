#!/bin/sh
# One-time release, only the already-existing 8091 compose service.
set -eu
stamp=20261018-2210
root=/opt/semantic-v06-rtc
archive=/opt/version-archives/ws-delivery-$stamp
stage=$root/delivery-staging-$stamp
image=semantic-ws-h264-v07:delivery-$stamp
previous=semantic-ws-h264-v07:before-delivery-$stamp
expected=sha256:943e01aa3b86c591dd8ca464f9a6ae055af284b3314f9097e9a8fe3d52196094
current=$(docker inspect --format '{{.Image}}' semantic-rtc-v06-viewer-1)
test "$current" = "$expected"
test ! -e "$archive"
test ! -e "$stage"
mkdir -m 700 "$archive" "$stage"
docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' semantic-adaptive-v04-viewer-1 semantic-mobile-v05-viewer-1 semantic-mobile-access-tunnel-1 video-processor > "$archive/unrelated-before.txt"
docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' semantic-rtc-v06-viewer-1 > "$archive/viewer-before.txt"
ss -ltn > "$archive/listeners-before.txt"
docker tag "$current" "$previous"
docker cp semantic-rtc-v06-viewer-1:/app/experiment_v07 "$archive/experiment_v07"
docker cp semantic-rtc-v06-viewer-1:/app/experiment_v05 "$archive/experiment_v05"
cp "$root/compose.ws.yml" "$archive/compose.ws.yml"
tar -xf /opt/delivery-overlay-20261018-2210.tar -C "$stage"
docker build --network none --build-arg BASE_IMAGE="$previous" -f "$stage/Dockerfile.delivery" -t "$image" "$stage"
docker run --rm --network none --entrypoint python "$image" -c 'from experiment_v07.server import application; from experiment_v07.delivery import SendWindow; import hashlib; from pathlib import Path; assert SendWindow(2400,20).byte_limit==54000; assert hashlib.sha256(Path("experiment_v05/codec.py").read_bytes()).hexdigest()=="3bf3d20f8b0db07e546368019e9437c2039458c4017efda1e14236a2a457a269"; print("Image import, byte limit and unchanged encoder verified")'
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
if ! curl --fail --silent http://127.0.0.1:8091/api/status > "$archive/status-after.json"; then
    rollback
    exit 1
fi
docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' semantic-adaptive-v04-viewer-1 semantic-mobile-v05-viewer-1 semantic-mobile-access-tunnel-1 video-processor > "$archive/unrelated-after.txt"
diff "$archive/unrelated-before.txt" "$archive/unrelated-after.txt"
docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' semantic-rtc-v06-viewer-1 > "$archive/viewer-after.txt"
ss -ltn > "$archive/listeners-after.txt"
curl --fail --silent --output /dev/null http://127.0.0.1:8089/
curl --fail --silent --output /dev/null http://127.0.0.1:8090/
trap - HUP INT TERM
printf 'Deployed %s; unchanged services verified; rollback %s\n' "$image" "$previous"
