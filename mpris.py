"""MPRIS media session for Melophily on Linux.

Equivalent of the desktop player's system media session: BlueZ's mpris-proxy forwards the
buttons of a Bluetooth headset or amplifier to these methods, and sends title, artist,
album and duration back to the device.
"""
import threading

import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib
from kivy.clock import Clock

ROOT = 'org.mpris.MediaPlayer2'
PLAYER = 'org.mpris.MediaPlayer2.Player'
PROPERTIES = 'org.freedesktop.DBus.Properties'


class MediaSession(dbus.service.Object):
    def __init__(self, bus, app):
        self.app = app
        self.name = dbus.service.BusName(ROOT + '.melophily', bus)
        super().__init__(bus, '/org/mpris/MediaPlayer2')
        self.last = {}

    # --- actions, always run on the Kivy thread ---------------------------
    def _run(self, action):
        Clock.schedule_once(lambda dt: action(), 0)

    def _playing(self):
        return self.app.get_info()['is_playing']

    @dbus.service.method(ROOT)
    def Raise(self):
        pass

    @dbus.service.method(ROOT)
    def Quit(self):
        self._run(self.app.stop)

    @dbus.service.method(PLAYER)
    def Next(self):
        self._run(self.app.play_next)

    @dbus.service.method(PLAYER)
    def Previous(self):
        self._run(self.app.play_prev)

    @dbus.service.method(PLAYER)
    def PlayPause(self):
        self._run(self.app.play_pause)

    @dbus.service.method(PLAYER)
    def Play(self):
        self._run(lambda: None if self._playing() else self.app.play_pause())

    @dbus.service.method(PLAYER)
    def Pause(self):
        self._run(lambda: self.app.play_pause() if self._playing() else None)

    @dbus.service.method(PLAYER)
    def Stop(self):
        self.Pause()

    @dbus.service.method(PLAYER, in_signature='x')
    def Seek(self, offset):
        self._run(lambda: self.app.seek(self.app.position() + offset / 1e6))

    @dbus.service.method(PLAYER, in_signature='ox')
    def SetPosition(self, track, position):
        self._run(lambda: self.app.seek(position / 1e6))

    @dbus.service.method(PLAYER, in_signature='s')
    def OpenUri(self, uri):
        pass

    # --- properties --------------------------------------------------------
    def _root_properties(self):
        return {
            'Identity': 'Melophily', 'CanQuit': True, 'CanRaise': False, 'HasTrackList': False,
            'SupportedUriSchemes': dbus.Array([], signature='s'),
            'SupportedMimeTypes': dbus.Array([], signature='s'),
        }

    def _state(self):
        """The properties that change, announced to listeners when they do."""
        info = self.app.get_info()
        loaded = bool(self.app.playlist)
        status = 'Playing' if info['is_playing'] else 'Paused' if self.app.is_paused else 'Stopped'
        metadata = {}
        if loaded and info['title']:
            metadata = {
                'mpris:trackid': dbus.ObjectPath(f"/fr/audiofeel/melophily/track/{info['index']}"),
                'mpris:length': dbus.Int64(info['dur'] * 1000),
                'xesam:title': str(info['title']),
                'xesam:artist': dbus.Array([str(info['artist'])], signature='s'),
                'xesam:album': str(info['album']),
                'xesam:trackNumber': dbus.Int32(info['index'] + 1),
            }
        return {
            'PlaybackStatus': status,
            'Metadata': dbus.Dictionary(metadata, signature='sv'),
            'Shuffle': dbus.Boolean(self.app.is_shuffled),
            'LoopStatus': 'Track' if self.app.is_repeat else 'None',
            'Volume': dbus.Double(self.app.vol_level),
        }

    def _player_properties(self):
        properties = self._state()
        properties.update({
            'Position': dbus.Int64(self.app.position() * 1e6),
            'Rate': dbus.Double(1.0), 'MinimumRate': dbus.Double(1.0), 'MaximumRate': dbus.Double(1.0),
            'CanGoNext': True, 'CanGoPrevious': True, 'CanPlay': True, 'CanPause': True,
            'CanSeek': True, 'CanControl': True,
        })
        return properties

    @dbus.service.method(PROPERTIES, in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        if interface == ROOT:
            return self._root_properties()
        return self._player_properties() if interface == PLAYER else {}

    @dbus.service.method(PROPERTIES, in_signature='ss', out_signature='v')
    def Get(self, interface, name):
        return self.GetAll(interface)[name]

    @dbus.service.method(PROPERTIES, in_signature='ssv')
    def Set(self, interface, name, value):
        if name == 'Shuffle' and bool(value) != self.app.is_shuffled:
            self._run(self.app.toggle_shuffle)
        elif name == 'LoopStatus' and (value != 'None') != self.app.is_repeat:
            self._run(self.app.toggle_repeat)
        elif name == 'Volume':
            self._run(lambda: setattr(self.app.vol_slider, 'value', max(0.0, min(1.0, float(value)))))

    @dbus.service.signal(PROPERTIES, signature='sa{sv}as')
    def PropertiesChanged(self, interface, changed, invalidated):
        pass

    def publish(self):
        try:
            state = self._state()
            changed = {k: v for k, v in state.items() if self.last.get(k) != v}
            if changed:
                self.last = state
                self.PropertiesChanged(PLAYER, changed, [])
        except Exception as error:
            print(f"Erreur MPRIS: {error}")
        return True


def start(app):
    def serve():
        try:
            dbus.mainloop.glib.threads_init()
            loop = dbus.mainloop.glib.DBusGMainLoop()
            session = MediaSession(dbus.SessionBus(mainloop=loop), app)
            GLib.timeout_add(1000, session.publish)
            GLib.MainLoop().run()
        except Exception as error:
            print(f"Erreur MPRIS: {error}")

    threading.Thread(target=serve, daemon=True).start()
