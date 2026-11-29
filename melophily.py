import os
import string
import time
import random
import math
import io
import json
import shutil
from datetime import datetime
from PIL import Image as PilImage

# --- CONFIGURATION FENÊTRE ---
from kivy.config import Config
Config.set('graphics', 'fullscreen', 'auto')
Config.set('graphics', 'width', '800')
Config.set('graphics', 'height', '480')
Config.set('graphics', 'maxfps', '15')
Config.set('graphics', 'multisamples', '0')
Config.set('input', 'mouse', 'mouse,disable_multitouch')

from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.image import Image
from kivy.uix.textinput import TextInput
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.recycleview import RecycleView
from kivy.uix.recycleboxlayout import RecycleBoxLayout
from kivy.uix.popup import Popup
from kivy.uix.stencilview import StencilView
from kivy.uix.widget import Widget
from kivy.animation import Animation
from kivy.graphics import Color, Rectangle
from kivy.core.image import Image as CoreImage
from kivy.properties import StringProperty, NumericProperty

# Audio
import pygame
from mutagen import File
from mutagen.id3 import ID3, APIC

# --- TRADUCTIONS ---
TR = {
    'fr': {
        'playlist': "LISTE",
        'add_file': "+FICHIER",
        'add_folder': "+DOSSIER",
        'save_pl': "SAUVER PL",
        'open_pl': "OUVRIR PL",
        'artist': "Artiste Inconnu",
        'album': "Album Inconnu",
        'shuffle': "ALEA",
        'repeat': "BOUCLE",
        'eq': "EQ",
        'vol': "VOL",
        'load': "Charger",
        'cancel': "Annuler",
        'popup_file': "Ajouter Fichiers",
        'popup_folder': "Ajouter un Dossier",
        'search_hint': "Rechercher dans la liste...",
        'sort_label': "TRI: AJOUT",
        'sort_added': "TRI: AJOUT",
        'sort_title': "TRI: TITRE",
        'sort_folder': "TRI: DOSSIER",
        'no_results': "Aucun resultat",
        'clear': "VIDER",
        'remove': "-TITRE",
        'jump_current': "EN COURS",
        'focus_search': "RECHERCHE"
    },
    'en': {
        'playlist': "PLAYLIST",
        'add_file': "+FILE",
        'add_folder': "+FOLDER",
        'save_pl': "SAVE PL",
        'open_pl': "OPEN PL",
        'artist': "Unknown Artist",
        'album': "Unknown Album",
        'shuffle': "SHUFFLE",
        'repeat': "REPEAT",
        'eq': "EQ",
        'vol': "VOL",
        'load': "Load",
        'cancel': "Cancel",
        'popup_file': "Add Files",
        'popup_folder': "Add Folder",
        'search_hint': "Search in playlist...",
        'sort_label': "SORT: ADDED",
        'sort_added': "SORT: ADDED",
        'sort_title': "SORT: TITLE",
        'sort_folder': "SORT: FOLDER",
        'no_results': "No results",
        'clear': "CLEAR",
        'remove': "-TITLE",
        'jump_current': "NOW PLAYING",
        'focus_search': "SEARCH"
    }
}

# --- WIDGETS ---
class ScrollingLabel(StencilView):
    text = StringProperty("")
    scroll_x = NumericProperty(0)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.label = Label(
            text=self.text, font_size='32sp', bold=True, 
            color=(1, 1, 1, 1), size_hint=(None, None),
            halign='left', valign='middle', markup=True
        )
        self.add_widget(self.label)
        self.bind(text=self.update_text)
        self.bind(pos=self.update_layout, size=self.update_layout)
        self.bind(scroll_x=self.update_layout)
        self.anim = None

    def update_layout(self, *args):
        self.label.height = self.height
        self.label.center_y = self.center_y
        base_x = self.x 
        if self.label.width > self.width:
            self.label.x = base_x - self.scroll_x
        else:
            self.label.x = base_x 

    def update_text(self, *args):
        self.label.text = self.text
        self.label.texture_update()
        self.label.width = self.label.texture_size[0] + 50
        if self.anim: self.anim.cancel(self)
        self.scroll_x = 0
        self.trigger_anim()

    def trigger_anim(self, *args):
        Clock.schedule_once(self._start_anim, 0.2)

    def _start_anim(self, dt):
        if self.anim: self.anim.cancel(self)
        self.scroll_x = 0
        self.update_layout()
        if self.label.width > self.width:
            distance = self.label.width - self.width + 50
            duration = distance / 40.0
            self.anim = Animation(scroll_x=distance, duration=duration, t='linear') + \
                        Animation(duration=2.0) + \
                        Animation(scroll_x=0, duration=0) + \
                        Animation(duration=1.0)
            self.anim.repeat = True
            self.anim.start(self)

CYAN = (0, 0.74, 0.92, 1)
DARK = (0.12, 0.12, 0.12, 1)
GREEN = (0, 0.6, 0.05, 1)
BROWN = (0.42, 0.23, 0, 1)
ORANGE = (0.55, 0.28, 0, 1)
RED = (0.45, 0.06, 0.08, 1)


def paint(widget, rgba):
    with widget.canvas.before:
        Color(*rgba)
        rect = Rectangle(pos=widget.pos, size=widget.size)
    widget.bind(pos=lambda w, v: setattr(rect, 'pos', v), size=lambda w, v: setattr(rect, 'size', v))


def flat(text, callback=None, color=DARK, size='12sp', **kwargs):
    b = Button(text=text, background_normal='', background_down='', background_color=color,
               font_size=size, bold=True, **kwargs)
    if callback:
        b.bind(on_release=callback)
    return b


def line(text='', size='13sp', color=(1, 1, 1, 1), height=22, **kwargs):
    lbl = Label(text=text, font_size=size, color=color, halign='left', valign='middle',
                shorten=True, shorten_from='right', size_hint_y=None, height=height, **kwargs)
    lbl.bind(size=lbl.setter('text_size'))
    return lbl


class TrackButton(Button):
    index = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.font_size = '13sp'
        self.background_normal = ''
        self.background_down = ''
        self.halign = 'left'
        self.valign = 'middle'
        self.shorten = True
        self.shorten_from = 'right'
        self.padding = [6, 0]
        self.bind(size=self.setter('text_size'))

    def on_release(self):
        App.get_running_app().play_track_by_index(int(self.index))

class SpectrumAnalyzer(Widget):
    def __init__(self, num_bars=40, **kwargs):
        super().__init__(**kwargs)
        self.num_bars = num_bars
        self.bars = [0.0] * num_bars
        self.peaks = [0.0] * num_bars
        self.phase = [random.uniform(0, math.pi * 2) for _ in range(num_bars)]
        self.speed = [random.uniform(2.0, 6.0) for _ in range(num_bars)]
        self.bind(pos=self._redraw, size=self._redraw)

    def update(self, is_playing, position_sec=0.0):
        if is_playing:
            t = position_sec
            for i in range(self.num_bars):
                base = 0.4 + 0.3 * math.sin(t * self.speed[i] + self.phase[i])
                base += 0.2 * math.sin(t * self.speed[i] * 1.7 + self.phase[i] * 0.6)
                jitter = random.uniform(-0.1, 0.1)
                target = max(0.0, min(1.0, base + jitter))
                self.bars[i] += (target - self.bars[i]) * 0.45
        else:
            for i in range(self.num_bars):
                self.bars[i] *= 0.88
                if self.bars[i] < 0.01:
                    self.bars[i] = 0
        self._redraw()

    def _redraw(self, *args):
        self.canvas.after.clear()
        if self.width <= 0 or self.height <= 0:
            return
        gap = 2
        bar_w = max(2, (self.width - (self.num_bars - 1) * gap) / self.num_bars)
        max_h = self.height - 2
        with self.canvas.after:
            for i in range(self.num_bars):
                x = self.x + i * (bar_w + gap)
                ratio = i / max(1, self.num_bars - 1)
                if ratio < 0.65:
                    Color(0, 0.75, 0, 1)
                elif ratio < 0.85:
                    Color(0.85, 0.85, 0, 1)
                else:
                    Color(0.9, 0.5, 0, 1)
                h = self.bars[i] * max_h
                Rectangle(pos=(x, self.y), size=(bar_w, h))

# --- APP ---
class MelophilyApp(App):
    playlist = []
    current_index = 0
    is_paused = False
    is_shuffled = False
    is_repeat = False
    vol_level = 0.5
    current_duration = 0
    lang = 'fr'
    saved_time = 0
    search_query = ""
    sort_mode = "added"
    track_buttons = None
    next_index = None
    next_title = ''
    next_artist = ''
    current_year = ''
    seeking = None

    def build(self):
        
        pygame.mixer.init()
        
        self.title = "Melophily"
        Window.clearcolor = (0.05, 0.05, 0.05, 1)

        self.root = BoxLayout(orientation='vertical')

        # HEADER
        header = BoxLayout(size_hint_y=None, height=44, padding=[8, 4], spacing=8)
        paint(header, (0.07, 0.07, 0.07, 1))
        header.add_widget(Image(source='logo.png', size_hint_x=None, width=48, fit_mode='contain'))
        names = BoxLayout(orientation='vertical')
        names.add_widget(line("Melophily", '16sp', height=20, bold=True))
        names.add_widget(line("Your sound. Your way.", '10sp', (0.55, 0.55, 0.55, 1), height=14))
        header.add_widget(names)
        self.lbl_clock = Label(text="--:--", font_size='12sp', halign='right', valign='middle',
                               color=(0.75, 0.75, 0.75, 1), size_hint_x=None, width=110)
        self.lbl_clock.bind(size=self.lbl_clock.setter('text_size'))
        header.add_widget(self.lbl_clock)
        self.btn_full = flat("[ ]", self.toggle_fullscreen, (0.07, 0.07, 0.07, 1), '14sp',
                             size_hint_x=None, width=44)
        header.add_widget(self.btn_full)
        header.add_widget(flat("X", lambda x: self.stop(), (0.07, 0.07, 0.07, 1), '16sp',
                               size_hint_x=None, width=44))
        self.root.add_widget(header)

        # BACKGROUND: the current cover, dimmed
        self.bg_image = Image(source='bg_default.png', fit_mode='cover', color=(0.45, 0.45, 0.45, 1))
        art = StencilView()
        art.bind(pos=lambda w, v: setattr(self.bg_image, 'pos', v),
                 size=lambda w, v: setattr(self.bg_image, 'size', v))
        art.add_widget(self.bg_image)
        self.root.add_widget(art)

        # BOTTOM PANEL: playlist | track | controls
        self.panel = BoxLayout(size_hint_y=None, height=232)
        paint(self.panel, (0.03, 0.03, 0.03, 1))

        # playlist
        self.left_panel = BoxLayout(orientation='vertical', size_hint_x=None, width=238,
                                    spacing=3, padding=[4, 4])
        tools = GridLayout(cols=3, size_hint_y=None, height=63, spacing=3)
        self.btn_add_file = flat(TR[self.lang]['add_file'], self.open_file_chooser, size='11sp')
        self.btn_add_folder = flat(TR[self.lang]['add_folder'], self.open_folder_chooser, size='11sp')
        self.btn_add_file.color = self.btn_add_folder.color = CYAN
        self.btn_remove = flat(TR[self.lang]['remove'], self.remove_current_track, RED, '11sp')
        self.btn_open_pl = flat(TR[self.lang]['open_pl'], self.open_playlist_file, size='11sp')
        self.btn_save = flat(TR[self.lang]['save_pl'], self.save_playlist, size='11sp')
        self.btn_clear = flat(TR[self.lang]['clear'], self.clear_playlist, size='11sp')
        for b in (self.btn_add_file, self.btn_add_folder, self.btn_remove,
                  self.btn_open_pl, self.btn_save, self.btn_clear):
            tools.add_widget(b)
        self.left_panel.add_widget(tools)
        search_row = BoxLayout(size_hint_y=None, height=30, spacing=3)
        self.search_input = TextInput(multiline=False, hint_text='Rechercher...', font_size='12sp',
                                      background_normal='', background_active='',
                                      background_color=(0.1, 0.1, 0.1, 1),
                                      foreground_color=(1, 1, 1, 1), cursor_color=CYAN,
                                      padding=[8, 6])
        self.search_input.bind(text=self.on_search_text)
        search_row.add_widget(self.search_input)
        self.btn_sort = flat(TR[self.lang]['sort_added'], self.cycle_sort_mode, size='10sp',
                             size_hint_x=None, width=84)
        search_row.add_widget(self.btn_sort)
        self.left_panel.add_widget(search_row)
        self.btn_jump_current = Button()
        self.playlist_view = RecycleView(scroll_type=['bars', 'content'], bar_width=12)
        rows = RecycleBoxLayout(orientation='vertical', size_hint_y=None,
                                default_size=(None, 32), default_size_hint=(1, None))
        rows.bind(minimum_height=rows.setter('height'))
        self.playlist_view.add_widget(rows)
        self.playlist_view.viewclass = TrackButton
        self.track_buttons = {}
        self.left_panel.add_widget(self.playlist_view)

        # current track
        self.center_panel = BoxLayout(orientation='vertical', padding=[10, 8], spacing=6)
        info = BoxLayout(spacing=10)
        self.footer_cover = Image(source='bg_default.png', size_hint=(None, None), size=(96, 96),
                                  fit_mode='cover', pos_hint={'center_y': 0.5})
        info.add_widget(self.footer_cover)
        texts = BoxLayout(orientation='vertical')
        texts.add_widget(Label())
        self.lbl_track = Label(font_size='17sp', bold=True, halign='left', valign='bottom',
                               max_lines=2, size_hint_y=None, height=48)
        self.lbl_track.bind(size=self.lbl_track.setter('text_size'))
        texts.add_widget(self.lbl_track)
        self.lbl_artist = line(TR[self.lang]['artist'], '14sp', CYAN, bold=True)
        self.lbl_album = line(TR[self.lang]['album'], '12sp', (0.65, 0.65, 0.65, 1), 18)
        self.lbl_meta = line('', '11sp', (0.45, 0.45, 0.45, 1), 17)
        self.lbl_next = line('', '11sp', (0.95, 0.55, 0.2, 1), 18, italic=True)
        for lbl in (self.lbl_artist, self.lbl_album, self.lbl_meta, self.lbl_next):
            texts.add_widget(lbl)
        texts.add_widget(Label())
        info.add_widget(texts)
        self.center_panel.add_widget(info)
        times = BoxLayout(size_hint_y=None, height=40)
        self.lbl_cur = Label(text="0:00", font_size='12sp', size_hint_x=None, width=44)
        self.progress_bar = Slider(min=0, max=100, value=0, cursor_size=(24, 24),
                                   value_track=True, value_track_color=(0.8, 0.8, 0.8, 1))
        self.progress_bar.bind(on_touch_down=self.on_seek_start, on_touch_up=self.on_seek_end)
        self.lbl_tot = Label(text="0:00", font_size='12sp', size_hint_x=None, width=44)
        for w in (self.lbl_cur, self.progress_bar, self.lbl_tot):
            times.add_widget(w)
        self.center_panel.add_widget(times)

        # controls
        self.right_panel = BoxLayout(orientation='vertical', size_hint_x=None, width=190,
                                     spacing=20, padding=[8, 20])
        nav = BoxLayout(spacing=4)
        nav.add_widget(flat("|<", lambda x: self.play_prev(), size='18sp', size_hint_x=None, width=52))
        self.btn_play = flat("PLAY", lambda x: self.play_pause(), BROWN, '16sp')
        nav.add_widget(self.btn_play)
        nav.add_widget(flat(">|", lambda x: self.play_next(), size='18sp', size_hint_x=None, width=52))
        self.right_panel.add_widget(nav)
        options = BoxLayout(spacing=4)
        self.btn_shuffle = flat(TR[self.lang]['shuffle'], lambda x: self.toggle_shuffle())
        self.btn_repeat = flat(TR[self.lang]['repeat'], lambda x: self.toggle_repeat())
        self.btn_eq = flat(TR[self.lang]['eq'], color=(0.16, 0.13, 0, 1), disabled=True,
                           background_disabled_normal='')
        for w in (self.btn_shuffle, self.btn_repeat, self.btn_eq):
            options.add_widget(w)
        self.right_panel.add_widget(options)
        volume = BoxLayout(spacing=4)
        volume.add_widget(flat("-", lambda x: self.volume_down(), size='22sp', size_hint_x=None, width=44))
        self.vol_slider = Slider(min=0, max=1, value=self.vol_level, cursor_size=(22, 22),
                                 padding=12, value_track=True, value_track_color=CYAN)
        self.vol_slider.bind(value=self.on_volume_slider)
        volume.add_widget(self.vol_slider)
        volume.add_widget(flat("+", lambda x: self.volume_up(), ORANGE, '22sp', size_hint_x=None, width=44))
        self.right_panel.add_widget(volume)
        self.lbl_v = Label()
        self.btn_lang = Button()

        def handle(callback):
            return flat("", callback, (0.07, 0.07, 0.07, 1), '13sp', size_hint_x=None, width=22)
        self.handle_left = handle(lambda x: self.toggle_panel('show_playlist'))
        self.handle_right = handle(lambda x: self.toggle_panel('show_controls'))
        self.show_playlist = self.show_controls = True
        self.layout_panel()
        self.root.add_widget(self.panel)

        try:
            import mpris
            mpris.start(self)
        except ImportError as e:
            print(f"Session media indisponible: {e}")
        Clock.schedule_interval(self.update_progress, 1)
        Clock.schedule_interval(self.update_clock, 1)
        Clock.schedule_interval(lambda dt: self.save_state(), 120)
        Window.bind(on_key_down=self.on_key_down)

        self.load_state_on_start()
        return self.root

    # --- ARRÊT ET SAUVEGARDE SECURISEE ---
    def on_stop(self):
        self.save_state()

    # --- GESTION FICHIERS UTILISATEUR ---
    def get_state_file(self):
        # ~/.config/melophily/state.json
        data_dir = self.user_data_dir
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        state_file = os.path.join(data_dir, 'state.json')
        # Reprend une liste enregistrée sous l'ancien nom (OnlyAudio) ; l'original reste en place.
        old_file = os.path.join(os.path.dirname(data_dir), 'onlyaudioplayer', 'state.json')
        if not os.path.exists(state_file) and os.path.exists(old_file):
            try:
                shutil.copy2(old_file, state_file)
            except OSError as e:
                print(f"Ancienne liste non reprise: {e}")
        return state_file

    def save_state(self):
        try:
            pos = self.position()
            data = {
                'playlist': self.playlist,
                'index': self.current_index,
                'volume': self.vol_level,
                'position': pos,
                'is_shuffled': self.is_shuffled,
                'is_repeat': self.is_repeat,
                'search_query': self.search_query,
                'sort_mode': self.sort_mode,
                'show_playlist': self.show_playlist,
                'show_controls': self.show_controls
            }
            with open(self.get_state_file(), 'w') as f:
                json.dump(data, f)
            print(f"État sauvegardé dans {self.get_state_file()}")
        except Exception as e:
            print(f"Erreur save: {e}")

    def load_state_on_start(self):
        state_file = self.get_state_file()
        if os.path.exists(state_file):
            try:
                with open(state_file, 'r') as f:
                    data = json.load(f)
                
                self.playlist = data.get('playlist', [])
                self.current_index = data.get('index', 0)
                self.vol_level = data.get('volume', 0.5)
                self.saved_time = data.get('position', 0)
                self.is_shuffled = data.get('is_shuffled', False)
                self.is_repeat = data.get('is_repeat', False)
                self.search_query = data.get('search_query', "")
                self.sort_mode = data.get('sort_mode', 'added')
                if self.sort_mode not in ('added', 'title', 'folder'):
                    self.sort_mode = 'added'
                
                pygame.mixer.music.set_volume(self.vol_level)
                self.vol_slider.value = self.vol_level
                self.show_playlist = data.get('show_playlist', True)
                self.show_controls = data.get('show_controls', True)
                self.layout_panel()
                self.btn_shuffle.background_color = GREEN if self.is_shuffled else DARK
                self.btn_repeat.background_color = GREEN if self.is_repeat else DARK
                self.search_input.text = self.search_query
                self.update_sort_button_text()
                
                self.refresh_playlist_ui()
                
                if self.playlist and 0 <= self.current_index < len(self.playlist):
                    track = self.playlist[self.current_index]
                    try:
                        pygame.mixer.music.load(track)
                        pygame.mixer.music.play(start=self.saved_time)
                        pygame.mixer.music.pause()
                        self.is_paused = True
                        self.btn_play.text = "PLAY" 
                        self.update_metadata(track)
                        self.plan_next()
                        Clock.schedule_once(lambda dt: self.jump_to_current_track(), 1)
                        
                        self.progress_bar.value = self.saved_time
                        m = int(self.saved_time // 60)
                        s = int(self.saved_time % 60)
                        self.lbl_cur.text = f"{m}:{s:02d}"
                    except Exception as e: pass
            except Exception as e: print(f"Erreur load: {e}")

    @mainthread
    def toggle_language(self, instance):
        self.lang = 'en' if self.lang == 'fr' else 'fr'
        instance.text = self.lang.upper()
        self.btn_add_file.text = TR[self.lang]['add_file']
        self.btn_add_folder.text = TR[self.lang]['add_folder']
        self.btn_save.text = TR[self.lang]['save_pl']
        self.btn_open_pl.text = TR[self.lang]['open_pl']
        self.btn_clear.text = TR[self.lang]['clear']
        self.btn_remove.text = TR[self.lang]['remove']
        self.btn_shuffle.text = TR[self.lang]['shuffle']
        self.btn_repeat.text = TR[self.lang]['repeat']
        self.btn_eq.text = TR[self.lang]['eq']
        self.lbl_v.text = TR[self.lang]['vol']
        if not self.playlist or not pygame.mixer.music.get_busy():
            self.lbl_artist.text = TR[self.lang]['artist']
            self.lbl_album.text = TR[self.lang]['album']

    @mainthread
    def toggle_fullscreen(self, instance):
        if Window.fullscreen:
            Window.fullscreen = False
            Window.borderless = False
            instance.text = "[ ]"
        else:
            Window.fullscreen = 'auto'
            instance.text = "[ ]"

    def update_clock(self, dt):
        now = datetime.now()
        self.lbl_clock.text = now.strftime("%H:%M\n%d/%m/%Y")

    def update_vu(self, dt):
        is_playing = pygame.mixer.music.get_busy()
        pos = 0.0
        if is_playing or self.is_paused:
            pos = (pygame.mixer.music.get_pos() / 1000.0) + self.saved_time
        self.vu_meter.update(is_playing, pos)

    def open_file_chooser(self, instance):
        self._show_chooser(dirselect=False)

    def open_folder_chooser(self, instance):
        self._show_chooser(dirselect=True)

    def _get_drives(self):
        if os.name == 'nt':
            return [f'{d}:\\' for d in string.ascii_uppercase if os.path.exists(f'{d}:\\')]
        return ['/']

    def open_playlist_file(self, instance):
        self._show_browser(filters=['*.json'], callback=self._load_pl_callback)

    def _load_pl_callback(self, selected):
        for path in selected:
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                tracks = data if isinstance(data, list) else data.get('playlist', [])
                for t in map(self._stable_path, tracks):
                    if t not in self.playlist and os.path.exists(t):
                        self.playlist.append(t)
                self.refresh_playlist_ui()
            except Exception as e:
                print(f"Erreur open PL: {e}")

    def _stable_path(self, path):
        # La clé peut changer de point de montage ; ~/Music/cle la suit (voir start.sh).
        link = os.path.expanduser('~/Music/cle')
        if os.path.islink(link):
            mount = os.path.realpath(link)
            if path.startswith(mount + os.sep):
                return link + path[len(mount):]
        return path

    def _show_chooser(self, dirselect):
        filters = ['*.mp3', '*.wav', '*.flac', '*.ogg', '*.m4a', '*.aac'] if not dirselect else []
        def on_select(selected):
            new_tracks = []
            for path in selected:
                if os.path.isdir(path):
                    for root, dirs, files in os.walk(path):
                        dirs.sort()
                        for file in sorted(files):
                            if file.lower().endswith(('.mp3', '.wav', '.flac', '.ogg', '.m4a', '.aac')):
                                new_tracks.append(os.path.join(root, file))
                else:
                    new_tracks.append(path)
            new_tracks = [self._stable_path(t) for t in new_tracks]
            known = set(self.playlist)
            for t in new_tracks:
                if t not in known:
                    known.add(t)
                    self.playlist.append(t)
            self.refresh_playlist_ui()
            if not pygame.mixer.music.get_busy() and not self.is_paused and new_tracks:
                self.play_music()
        self._show_browser(filters=filters, dirselect=dirselect, callback=on_select)

    def _show_browser(self, filters=None, dirselect=False, callback=None):
        content = BoxLayout(orientation='vertical', spacing=5)
        nav_bar = BoxLayout(size_hint_y=None, height=44, spacing=5)
        usb = os.path.join('/media', os.environ.get('USER', ''))
        music = os.path.expanduser("~/Music")
        places = [(name, path) for name, path in (('USB', usb), ('Music', music), ('/', '/'))
                  if os.path.isdir(path)]
        start_path = places[0][1]
        if dirselect:
            filters = [lambda folder, name: False]
        filechooser = FileChooserListView(path=start_path, filters=filters or [], dirselect=dirselect)
        # Barre saisissable au stylet ou à la souris (celle de Kivy fait 2 px).
        scroll = filechooser.layout.ids.scrollview
        scroll.scroll_type = ['bars', 'content']
        scroll.bar_width = 18
        scroll.bar_inactive_color = [0.7, 0.7, 0.7, 0.6]
        path_input = TextInput(
            text=start_path, multiline=False, size_hint_x=1,
            background_color=(0.12, 0.12, 0.12, 1),
            foreground_color=(1, 1, 1, 1),
            cursor_color=(0, 0.7, 0.7, 1)
        )
        for name, place in places:
            btn_d = Button(text=name, size_hint_x=None, width=70,
                           font_size='13sp', bold=True, background_color=(0.2, 0.35, 0.5, 1))
            btn_d.bind(on_press=lambda inst, p=place: self._nav_to(filechooser, path_input, p))
            nav_bar.add_widget(btn_d)
        nav_bar.add_widget(path_input)
        btn_go = Button(text=">", size_hint_x=None, width=40, font_size='14sp',
                        bold=True, background_color=(0.2, 0.5, 0.3, 1))
        btn_go.bind(on_press=lambda inst: self._nav_to(filechooser, path_input, path_input.text))
        nav_bar.add_widget(btn_go)
        content.add_widget(nav_bar)
        filechooser.bind(path=lambda inst, val: setattr(path_input, 'text', val))
        content.add_widget(filechooser)
        btn_box = BoxLayout(size_hint_y=None, height=56)
        btn_load = Button(text=TR[self.lang]['load'])
        btn_cancel = Button(text=TR[self.lang]['cancel'])
        btn_box.add_widget(btn_load)
        btn_box.add_widget(btn_cancel)
        content.add_widget(btn_box)
        title = TR[self.lang]['popup_folder'] if dirselect else TR[self.lang]['popup_file']
        popup = Popup(title=title, content=content, size_hint=(0.98, 0.98))
        def on_load(inst):
            selected = filechooser.selection or ([filechooser.path] if dirselect else [])
            if selected and callback:
                callback(selected)
            popup.dismiss()
        btn_load.bind(on_press=on_load)
        btn_cancel.bind(on_press=popup.dismiss)
        popup.open()

    def _nav_to(self, filechooser, path_input, path):
        path = path.strip()
        if os.path.isdir(path):
            filechooser.path = path
            path_input.text = path

    @mainthread
    def save_playlist(self, instance):
        # Sauvegarde manuelle (déjà couverte par l'auto-save mais rassurant pour l'utilisateur)
        self.save_state()
        orig_text = instance.text
        instance.text = "OK !"
        Clock.schedule_once(lambda dt: setattr(instance, 'text', orig_text), 1)

    @mainthread
    def refresh_playlist_ui(self):
        data = []
        for i in self.get_visible_indices():
            name = f"{i + 1}   " + os.path.splitext(os.path.basename(self.playlist[i]))[0]
            current = i == self.current_index
            data.append({'index': i, 'text': name,
                         'color': CYAN if current else (0.75, 0.75, 0.75, 1),
                         'background_color': (0, 0.13, 0.2, 1) if current else (0.025, 0.025, 0.025, 1)})
        self.playlist_view.data = data

    def on_search_text(self, instance, value):
        self.search_query = value.strip().lower()
        self.refresh_playlist_ui()

    def cycle_sort_mode(self, instance):
        order = ['added', 'title', 'folder']
        current_pos = order.index(self.sort_mode)
        self.sort_mode = order[(current_pos + 1) % len(order)]
        self.update_sort_button_text()
        self.refresh_playlist_ui()

    def update_sort_button_text(self):
        key = f"sort_{self.sort_mode}"
        self.btn_sort.text = TR[self.lang][key]

    def get_visible_indices(self):
        indices = list(range(len(self.playlist)))

        if self.sort_mode == 'title':
            indices.sort(key=lambda i: os.path.basename(self.playlist[i]).lower())
        elif self.sort_mode == 'folder':
            indices.sort(key=lambda i: os.path.dirname(self.playlist[i]).lower())

        if self.search_query:
            query = self.search_query
            indices = [
                i for i in indices
                if query in os.path.basename(self.playlist[i]).lower()
                or query in os.path.dirname(self.playlist[i]).lower()
            ]
        return indices

    def remove_current_track(self, instance):
        if not self.playlist:
            return

        removed_index = self.current_index
        was_playing = pygame.mixer.music.get_busy() or self.is_paused
        del self.playlist[removed_index]

        if not self.playlist:
            pygame.mixer.music.stop()
            self.is_paused = False
            self.current_index = 0
            self.btn_play.text = "PLAY"
            self.btn_play.background_color = BROWN
            self.lbl_track.text = ""
            self.lbl_artist.text = TR[self.lang]['artist']
            self.lbl_album.text = TR[self.lang]['album']
            self.progress_bar.value = 0
            self.lbl_cur.text = "0:00"
            self.lbl_tot.text = "0:00"
            self.saved_time = 0
            self.refresh_playlist_ui()
            return

        if removed_index >= len(self.playlist):
            self.current_index = len(self.playlist) - 1

        if was_playing:
            self.play_music()
        else:
            self.refresh_playlist_ui()

    def clear_playlist(self, instance):
        self.playlist = []
        self.current_index = 0
        self.is_paused = False
        self.saved_time = 0
        pygame.mixer.music.stop()
        self.btn_play.text = "PLAY"
        self.btn_play.background_color = BROWN
        self.lbl_track.text = ""
        self.lbl_artist.text = TR[self.lang]['artist']
        self.lbl_album.text = TR[self.lang]['album']
        self.progress_bar.value = 0
        self.progress_bar.max = 100
        self.lbl_cur.text = "0:00"
        self.lbl_tot.text = "0:00"
        self.refresh_playlist_ui()

    def jump_to_current_track(self, instance=None):
        visible = self.get_visible_indices()
        if self.current_index in visible and len(visible) > 1:
            self.playlist_view.scroll_y = 1 - visible.index(self.current_index) / (len(visible) - 1)

    def on_key_down(self, window, key, scancode, codepoint, modifiers):
        if 'ctrl' in modifiers and codepoint and codepoint.lower() == 'f':
            self.search_input.focus = True
            return True
        return False

    def play_track_by_index(self, index):
        self.current_index = index
        self.play_music()

    def _analyze_audio(self, file_path):
        pass

    @mainthread
    def play_music(self):
        if not self.playlist: return
        track = self.playlist[self.current_index]
        try:
            pygame.mixer.music.load(track)
            pygame.mixer.music.play()
            self.saved_time = 0
            self.is_paused = False
            self.btn_play.text = "PAUSE"
            self.btn_play.background_color = BROWN
            self.update_metadata(track)
            self.plan_next()
            self.refresh_playlist_ui()
            self.jump_to_current_track()
        except Exception as e: print(e)

    @mainthread
    def play_pause(self):
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            self.is_paused = True
            self.btn_play.text = "PLAY"
            self.btn_play.background_color = BROWN
        elif self.is_paused:
            pygame.mixer.music.unpause()
            self.is_paused = False
            self.btn_play.text = "PAUSE"
            self.btn_play.background_color = BROWN
        else:
            self.play_music()

    def plan_next(self):
        """Choose the following track in advance so that "up next" is what really plays."""
        n = len(self.playlist)
        if not n:
            self.next_index = None
        elif self.is_shuffled and n > 1:
            pick = random.randrange(n - 1)
            self.next_index = pick + 1 if pick >= self.current_index else pick
        else:
            self.next_index = (self.current_index + 1) % n
        upcoming = self.current_index if self.is_repeat else self.next_index
        self.next_title, self.next_artist = '', ''
        if upcoming is not None and upcoming < n:
            path = self.playlist[upcoming]
            self.next_title = os.path.splitext(os.path.basename(path))[0]
            try:
                tags = File(path)
                if tags and 'TIT2' in tags:
                    self.next_title = str(tags['TIT2'])
                    self.next_artist = str(tags.get('TPE1', ''))
            except Exception:
                pass
        text = ' - '.join(x for x in (self.next_title, self.next_artist) if x)
        self.lbl_next.text = f"À suivre : {text}" if text else ''

    def play_next(self):
        if not self.playlist: return
        planned = self.next_index
        if self.is_shuffled and planned is not None and planned < len(self.playlist):
            self.current_index = planned
        else:
            self.current_index = (self.current_index + 1) % len(self.playlist)
        self.play_music()

    def play_prev(self):
        if not self.playlist: return
        self.current_index = (self.current_index - 1) % len(self.playlist)
        self.play_music()

    def toggle_shuffle(self):
        self.is_shuffled = not self.is_shuffled
        self.btn_shuffle.background_color = GREEN if self.is_shuffled else DARK
        self.plan_next()

    def toggle_repeat(self):
        self.is_repeat = not self.is_repeat
        self.btn_repeat.background_color = GREEN if self.is_repeat else DARK
        self.plan_next()

    def toggle_eq(self):
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        bands = ['60Hz', '230Hz', '910Hz', '3.6kHz', '14kHz']
        for band in bands:
            row = BoxLayout(spacing=10, size_hint_y=None, height=40)
            row.add_widget(Label(text=band, size_hint_x=None, width=80, font_size='12sp'))
            sl = Slider(min=-12, max=12, value=0, value_track_color=(0, 0.7, 0.7, 1))
            row.add_widget(sl)
            content.add_widget(row)
        btn_close = Button(text="OK", size_hint_y=None, height=40, background_color=(0.2, 0.4, 0.6, 1))
        content.add_widget(btn_close)
        popup = Popup(title="Equalizer", content=content, size_hint=(0.5, 0.6))
        btn_close.bind(on_press=popup.dismiss)
        popup.open()

    def volume_up(self):
        self.vol_slider.value = min(1.0, self.vol_level + 0.05)

    def volume_down(self):
        self.vol_slider.value = max(0.0, self.vol_level - 0.05)

    def on_volume_slider(self, slider, value):
        self.vol_level = value
        pygame.mixer.music.set_volume(value)

    def position(self):
        if not (pygame.mixer.music.get_busy() or self.is_paused):
            return 0
        return self.saved_time + max(pygame.mixer.music.get_pos(), 0) / 1000

    @mainthread
    def seek(self, seconds):
        if not self.playlist:
            return
        seconds = max(0, min(seconds, max(self.current_duration - 1, 0)))
        try:
            pygame.mixer.music.play(start=seconds)
        except Exception as e:
            print(f"Erreur seek: {e}")
            return
        if self.is_paused:
            pygame.mixer.music.pause()
        self.saved_time = seconds
        self.show_position(seconds)

    def on_seek_start(self, slider, touch):
        if slider.collide_point(*touch.pos):
            self.seeking = touch.uid

    def on_seek_end(self, slider, touch):
        if self.seeking == touch.uid:
            self.seeking = None
            self.seek(slider.value)

    def show_position(self, seconds):
        self.progress_bar.value = seconds
        self.lbl_cur.text = f"{int(seconds // 60)}:{int(seconds % 60):02d}"

    def toggle_panel(self, name):
        setattr(self, name, not getattr(self, name))
        self.layout_panel()

    def layout_panel(self):
        self.panel.clear_widgets()
        self.handle_left.text = "<" if self.show_playlist else ">"
        self.handle_right.text = ">" if self.show_controls else "<"
        for widget, shown in ((self.left_panel, self.show_playlist), (self.handle_left, True),
                              (self.center_panel, True), (self.handle_right, True),
                              (self.right_panel, self.show_controls)):
            if shown:
                self.panel.add_widget(widget)

    @mainthread
    def update_metadata(self, file_path):
        try:
            audio = File(file_path)
            title = os.path.basename(file_path)
            artist = TR[self.lang]['artist']
            album = TR[self.lang]['album']
            year = ""
            if audio and audio.info:
                self.current_duration = int(audio.info.length)
                self.lbl_tot.text = f"{self.current_duration//60}:{self.current_duration%60:02d}"
                self.progress_bar.max = self.current_duration
            else:
                self.current_duration = 0
                self.lbl_tot.text = "0:00"
            if audio:
                if 'TIT2' in audio: title = str(audio['TIT2'])
                if 'TPE1' in audio: artist = str(audio['TPE1'])
                if 'TALB' in audio: album = str(audio['TALB'])
                if 'TDRC' in audio: year = str(audio['TDRC'])
                has_cover = False
                for tag in audio.tags.values():
                    if isinstance(tag, APIC):
                        img_data = tag.data
                        try:
                            pil_img = PilImage.open(io.BytesIO(img_data))
                            pil_img.draft('RGB', (600, 600))
                            pil_img = pil_img.convert('RGB')
                            pil_img.thumbnail((600, 600))
                            buf = io.BytesIO()
                            pil_img.save(buf, format='png')
                            buf.seek(0)
                            im = CoreImage(buf, ext='png').texture
                            self.bg_image.texture = im
                            self.footer_cover.texture = im
                            has_cover = True
                        except Exception as ex: print(f"Erreur image: {ex}")
                        break
                if not has_cover:
                    blank = CoreImage('bg_default.png').texture
                    self.bg_image.texture = blank
                    self.footer_cover.texture = blank
            self.lbl_track.text = title
            self.lbl_artist.text = artist
            self.current_year = year
            self.lbl_album.text = album
            self.lbl_meta.text = ' · '.join(x for x in (year, self.lbl_tot.text) if x)
        except Exception as e:
            print(f"Erreur meta: {e}")
            self.lbl_track.text = os.path.basename(file_path)

    def update_progress(self, dt):
        if pygame.mixer.music.get_busy():
            if self.seeking is None:
                self.show_position(self.position())
        elif not self.is_paused and self.playlist:
            if self.is_repeat: self.play_music()
            else: self.play_next()

    def get_info(self):
        # read every second by the media session (mpris.py)
        return {
            'title': self.lbl_track.text,
            'artist': self.lbl_artist.text,
            'album': self.lbl_album.text,
            'year': int(self.current_year[:4]) if self.current_year[:4].isdigit() else None,
            'pos': int(self.position() * 1000),
            'dur': self.current_duration * 1000,
            'is_playing': bool(pygame.mixer.music.get_busy()),
            'index': self.current_index,
            'next_title': self.next_title,
            'next_artist': self.next_artist,
        }

if __name__ == '__main__':
    MelophilyApp().run()