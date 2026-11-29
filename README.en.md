# Melophily Legacy

[Version française](README.md)

A light music player for old Linux PCs, 32-bit ones included, to sit next to an amplifier or a Bluetooth speaker. It is the Python/Kivy version of [Melophily](https://github.com/old-dov/Melophily-by-AudioFeel), whose current Flutter version cannot be built for 32-bit Linux.

![Melophily Legacy on an 800 × 480 screen](docs/capture.png)

The story of the machine it was adapted for: [A 2006 UMPC becomes the living room music player](https://tech-etc.fr/2026/11/un-umpc-de-2006-devient-le-lecteur-du-salon-en).

## Features

- 800 × 480 touch-friendly interface with two folding panels;
- playlist with search and sorting, drawing only the visible rows;
- cover art, title, artist, album and next track;
- shuffle, repeat, volume, seeking;
- resumes at the saved track and position;
- driven by the buttons of a Bluetooth headset or stereo (AVRCP, through MPRIS and `mpris-proxy`);
- reconnects to the chosen Bluetooth device.

There is **no Android remote**. On the test machine, playback skipped while it was open, probably because it kept requesting the whole playlist over Wi-Fi and got in the way of Bluetooth. The matching server was removed.

## Tested on

| Item | Version |
|---|---|
| Machine | Asus R2H: Celeron M 900 MHz, 1.2 GB of memory, Bluetooth 2.0 |
| System | antiX 26.1 "full" 32-bit (based on Debian 13) |
| Python | 3.13.5 |
| Kivy | 2.3.1 |
| pygame | 2.6.1 (SDL 2.32.4) |
| Music | about 2,800 MP3 files on a USB stick |

## Limitations

- **Provided as is**, with no promise of support.
- The interface is in French.
- Titles, artists and covers are read from the ID3 tags of MP3 files. Other formats have not been tested; M4A and AAC files, offered by the file chooser, are probably not played by pygame.
- The layout is designed for 800 × 480.
- The steps below follow the settings of the test machine, but an installation from scratch on another machine has not been tested.

## Installation

On the test machine, only this first set of packages had to be installed:

```sh
sudo apt install python3-kivy python3-pygame python3-mutagen python3-pil
```

The others came with antiX "full". On a leaner system:

```sh
sudo apt install git python3-dbus python3-gi dbus-x11 pipewire pipewire-pulse wireplumber libspa-0.2-bluetooth bluez rfkill x11-xserver-utils
```

Then, as your usual user:

```sh
git clone https://github.com/old-dov/Melophily-Legacy.git ~/melophily
cd ~/melophily
cp config.example.sh config.sh
```

`config.sh` can name the USB stick that holds the music and fix the display with `xrandr`. Both settings are optional.

Start it from a terminal of the desktop:

```sh
~/melophily/start.sh
```

Then add your music with the **+DOSSIER** (add folder) button.

## Bluetooth device

Put the amplifier or headset in pairing mode, then:

```sh
bluetoothctl
```

At the prompt, replacing `AA:BB:CC:DD:EE:FF` with the address shown by the scan:

```text
power on
agent on
default-agent
scan on
pair AA:BB:CC:DD:EE:FF
trust AA:BB:CC:DD:EE:FF
connect AA:BB:CC:DD:EE:FF
quit
```

Save the address for automatic reconnection:

```sh
echo "AA:BB:CC:DD:EE:FF" > ~/melophily/bluetooth.txt
```

If sound still comes out of the machine, or is too quiet, pick the output (`wpctl status` lists the numbers) and raise its volume:

```sh
export XDG_RUNTIME_DIR=/run/user/$(id -u)
wpctl status
wpctl set-default NUMBER
wpctl set-volume @DEFAULT_AUDIO_SINK@ 1.0
```

## Turning the machine into a dedicated player (antiX)

**Start Melophily with the session.** Add this line to `~/.desktop-session/startup`:

```sh
"$HOME/melophily/start.sh" > /dev/null 2>&1 &
```

**Log in automatically.** In `/etc/slimski.local.conf` (with `sudo`):

```text
autologin_enabled true
default_user your_user
```

**Stop file manager windows from opening when the stick is mounted.** In `~/.desktop-session/automount.conf`, set `fm_usb=FALSE` and `fm_optical=FALSE`. The zzzfm file manager also mounts sticks on its own: to keep a single automatic mounter, stop it, edit its settings, then restart the session.

```sh
pkill -x zzzfm
sed -i 's/^dev_auto_open-b=.*/dev_auto_open-b=2/; s/^dev_automount_removable-b=.*/dev_automount_removable-b=2/; s/^dev_automount_optical-b=.*/dev_automount_optical-b=2/' ~/.config/zzzfm/session
```

## Troubleshooting

- Player log: `~/melophily/run.log`.
- Audio logs: `/tmp/pipewire.log`, `/tmp/wireplumber.log`, `/tmp/mpris-proxy.log`.
- Saved playlist and settings: `~/.config/melophily/state.json`. A playlist saved by an earlier version (`~/.config/onlyaudioplayer/`) is copied over on first start.

## License

[MIT](LICENSE) © 2026 AudioFeel.
