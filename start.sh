#!/bin/sh
# Starts Melophily from the graphical session: music stick, screen, audio, Bluetooth, player.
# Optional settings: copy config.example.sh to config.sh and edit it.
DIR=$(dirname "$(readlink -f "$0")")
MUSIC_UUID=
XRANDR_ARGS=
[ -r "$DIR/config.sh" ] && . "$DIR/config.sh"

# Music on a USB stick: wait for it and point ~/Music/cle to it, so that saved playlists
# survive a change of mount point.
if [ -n "$MUSIC_UUID" ]; then
    m=
    for i in $(seq 30); do
        m=$(findmnt -rno TARGET -S UUID="$MUSIC_UUID" | head -n 1)
        [ -n "$m" ] && break
        sleep 2
    done
    mkdir -p "$HOME/Music"
    [ -n "$m" ] && ln -sfn "$m" "$HOME/Music/cle"
fi

# Screen correction, for machines that need one (unquoted on purpose: several arguments).
if [ -n "$XRANDR_ARGS" ]; then
    xrandr $XRANDR_ARGS
    sleep 2
fi

# Audio through PipeWire, which also drives Bluetooth speakers and headsets.
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
if [ -z "$DBUS_SESSION_BUS_ADDRESS" ]; then
    # antiX with IceWM: take the address of the desktop's session bus.
    wm=$(pgrep -n icewm)
    bus=
    [ -n "$wm" ] && bus=$(tr '\0' '\n' < "/proc/$wm/environ" | sed -n 's/^DBUS_SESSION_BUS_ADDRESS=//p')
    if [ -n "$bus" ]; then
        export DBUS_SESSION_BUS_ADDRESS="$bus"
    else
        unset DBUS_SESSION_BUS_ADDRESS
    fi
fi
for d in pipewire wireplumber pipewire-pulse; do
    pgrep -x -u "$(id -u)" $d > /dev/null && continue
    setsid $d > /tmp/$d.log 2>&1 < /dev/null &
    sleep 3
done
rfkill_bin=/usr/sbin/rfkill; [ -x $rfkill_bin ] && $rfkill_bin unblock bluetooth
export SDL_AUDIODRIVER=pipewire
# Forwards the buttons of Bluetooth devices to Melophily, and the track titles to them.
pgrep -x -u "$(id -u)" mpris-proxy > /dev/null || { setsid mpris-proxy > /tmp/mpris-proxy.log 2>&1 < /dev/null & }
# Reconnects the device whose address is written in bluetooth.txt (an amplifier, a headset),
# for as long as Melophily runs (this shell becomes Melophily through exec).
player=$$
(
    while kill -0 $player 2> /dev/null; do
        address=$(head -n 1 "$DIR/bluetooth.txt" 2> /dev/null)
        if [ -n "$address" ] && ! bluetoothctl info "$address" | grep -q 'Connected: yes'; then
            timeout 20 bluetoothctl connect "$address" > /dev/null 2>&1
        fi
        sleep 20
    done
) > /dev/null 2>&1 &
cd "$DIR" || exit 1
exec python3 melophily.py > run.log 2>&1
