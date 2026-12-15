#!/usr/bin/env bash
# Rootless Podman ROS 2 Jazzy lab for the four-fan demo path.
#
# The container gets no camera, I2C, GPIO or serial device and no network
# (--network none, ROS discovery on loopback only). The repository is mounted
# read-only; build output lives in a named volume.
#
#   tools/ros_container.sh image                  # build the lab image (needs internet)
#   tools/ros_container.sh build                  # colcon build interfaces + ros
#   tools/ros_container.sh test                   # colcon launch tests
#   tools/ros_container.sh replay GEOMETRY OUTPUT # replay a geometry log, record commands
#   tools/ros_container.sh shell
#   tools/ros_container.sh up                     # keep a container running (IPC dir mounted)
#   tools/ros_container.sh live                   # run live.launch.py in it (frames from the host)
#   tools/ros_container.sh down
#
# The live path shares only the private socket directory .workflow-local/ros-ipc
# (0700) with the container; tools/ros_live_host.py on the host owns camera and fans.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=${VAD_ROS_IMAGE:-localhost/vad-ros:jazzy}
VOLUME=${VAD_ROS_VOLUME:-vad-ros-ws}
BASE=${VAD_ROS_BASE:-docker.io/library/ros:jazzy-ros-base}
NAME=${VAD_ROS_NAME:-vad-ros-live}
IPC=${VAD_ROS_IPC:-$ROOT/.workflow-local/ros-ipc}

SETUP='source /opt/ros/jazzy/setup.bash
unset ROS_DISCOVERY_SERVER ROS_SUPER_CLIENT
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST MAKEFLAGS=-j1
cd /ws'
COLCON='--log-base /ws/log build --build-base /ws/build --install-base /ws/install'

run() {
    podman run --rm --network none -v "$ROOT:/src:ro" -v "$VOLUME:/ws" "$@"
}

case "${1:-}" in
image)
    podman build -t "$IMAGE" -f - "$ROOT/tools" <<EOF
FROM $BASE
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3-opencv python3-numpy python3-yaml \
        ros-jazzy-launch-testing-ament-cmake ros-jazzy-launch-testing-ros \
    && rm -rf /var/lib/apt/lists/*
EOF
    ;;
build)
    run "$IMAGE" bash -c "$SETUP
colcon $COLCON --base-paths /src/interfaces /src/ros --executor sequential"
    ;;
test)
    run "$IMAGE" bash -c "$SETUP
colcon --log-base /ws/log test --build-base /ws/build --install-base /ws/install \
    --base-paths /src/interfaces /src/ros --packages-select active_docking_sim
colcon test-result --test-result-base /ws/build --verbose"
    ;;
replay)
    [ $# -eq 3 ] || { echo "usage: $0 replay GEOMETRY OUTPUT" >&2; exit 2; }
    geometry=$(realpath "$2"); output=$(realpath -m "$3")
    mkdir -p "$(dirname "$output")"
    seconds=$(python3 -c "import json,sys;r=[json.loads(l)[0] for l in open(sys.argv[1])];print(int(r[-1]-r[0])+10)" "$geometry")
    run -v "$geometry:/data/geometry.jsonl:ro" -v "$(dirname "$output"):/out" "$IMAGE" bash -c "$SETUP
source /ws/install/local_setup.bash
timeout $seconds ros2 launch active_docking_sim demo_replay.launch.py \
    geometry:=/data/geometry.jsonl output:=/out/$(basename "$output") || [ \$? -eq 124 ]"
    ;;
shell)
    run -it "$IMAGE" bash
    ;;
up)
    mkdir -p "$IPC"; chmod 700 "$IPC"
    podman run -d --name "$NAME" --network none -v "$ROOT:/src:ro" -v "$VOLUME:/ws" \
        -v "$IPC:/ipc" "$IMAGE" sleep infinity
    ;;
live)
    podman exec -it "$NAME" bash -c "$SETUP
source /ws/install/local_setup.bash
exec ros2 launch active_docking_sim live.launch.py socket_dir:=/ipc"
    ;;
down)
    podman rm -f -t 2 "$NAME"
    ;;
*)
    sed -n '2,19p' "$0" >&2
    exit 2
    ;;
esac
