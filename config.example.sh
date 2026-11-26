# Copy this file to config.sh and adapt it. config.sh is ignored by git.

# UUID of the USB stick that holds the music (shown by: lsblk -f).
# When set, start.sh waits for the stick and links ~/Music/cle to it. Leave empty otherwise.
MUSIC_UUID=

# Extra xrandr arguments, run before the player starts. Leave empty if the screen is fine.
# Asus R2H: a TV output is reported as connected and widens the desktop beyond the panel:
# XRANDR_ARGS="--output TV1 --off --output LVDS1 --mode 800x480 --fb 800x480"
XRANDR_ARGS=
