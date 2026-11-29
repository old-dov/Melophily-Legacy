# Melophily Legacy

[English version](README.en.md)

Un lecteur de musique léger pour les vieux PC Linux, y compris 32 bits, à poser près d'un ampli ou d'une enceinte Bluetooth. C'est la version Python/Kivy de [Melophily](https://github.com/old-dov/Melophily-by-AudioFeel), dont la version actuelle (Flutter) ne produit pas d'applications Linux 32 bits.

![Melophily Legacy sur un écran de 800 × 480](docs/capture.png)

L'histoire de la machine pour laquelle il a été adapté : [Un UMPC de 2006 devient le lecteur de musique du salon](https://tech-etc.fr/2026/11/un-umpc-de-2006-devient-le-lecteur-du-salon).

## Ce qu'il fait

- interface en 800 × 480, utilisable au doigt, avec deux volets repliables ;
- liste de lecture avec recherche et tri, qui n'affiche que les lignes visibles ;
- pochette, titre, artiste, album et morceau suivant ;
- aléatoire, boucle, volume, avance dans le morceau ;
- reprise au morceau et à la position enregistrés ;
- commandes d'un casque ou d'une chaîne Bluetooth (AVRCP, via MPRIS et `mpris-proxy`) ;
- reconnexion automatique à l'appareil Bluetooth choisi.

Il n'y a **pas de télécommande Android**. Sur la machine d'essai, la lecture sautait quand elle était ouverte, sans doute parce qu'elle redemandait sans cesse toute la liste de lecture en Wi-Fi et gênait le Bluetooth. Le serveur correspondant a été retiré.

## Testé sur

| Élément | Version |
|---|---|
| Machine | Asus R2H : Celeron M 900 MHz, 1,2 Go de mémoire, Bluetooth 2.0 |
| Système | antiX 26.1 « full » 32 bits (base Debian 13) |
| Python | 3.13.5 |
| Kivy | 2.3.1 |
| pygame | 2.6.1 (SDL 2.32.4) |
| Musique | environ 2 800 MP3 sur clé USB |

## Limites

- **Fourni tel quel**, sans promesse de support.
- L'interface est en français.
- Titres, artistes et pochettes sont lus dans les étiquettes ID3 des MP3. Les autres formats n'ont pas été testés ; les fichiers M4A et AAC, proposés par le sélecteur, ne sont probablement pas lus par pygame.
- La mise en page est prévue pour 800 × 480.
- Les instructions ci-dessous reprennent les réglages de la machine d'essai, mais une installation à partir de zéro sur une autre machine n'a pas été testée.

## Installation

Sur la machine d'essai, seule la première liste de paquets a dû être installée :

```sh
sudo apt install python3-kivy python3-pygame python3-mutagen python3-pil
```

Les autres étaient déjà présents avec antiX « full ». Sur un système plus dépouillé :

```sh
sudo apt install git python3-dbus python3-gi dbus-x11 pipewire pipewire-pulse wireplumber libspa-0.2-bluetooth bluez rfkill x11-xserver-utils
```

Puis, avec votre utilisateur habituel :

```sh
git clone https://github.com/old-dov/Melophily-Legacy.git ~/melophily
cd ~/melophily
cp config.example.sh config.sh
```

`config.sh` permet d'indiquer la clé USB qui contient la musique et de corriger l'affichage avec `xrandr`. Les deux réglages sont facultatifs.

Lancement, depuis un terminal du bureau :

```sh
~/melophily/start.sh
```

Ajoutez ensuite la musique avec le bouton **+DOSSIER**.

## Appareil Bluetooth

Mettez l'ampli ou le casque en mode appairage, puis :

```sh
bluetoothctl
```

Dans l'invite qui s'ouvre, en remplaçant `AA:BB:CC:DD:EE:FF` par l'adresse affichée par la recherche :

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

Enregistrez l'adresse pour la reconnexion automatique :

```sh
echo "AA:BB:CC:DD:EE:FF" > ~/melophily/bluetooth.txt
```

Si le son sort toujours sur la machine, ou trop bas, choisissez la sortie (`wpctl status` donne les numéros) et montez son volume :

```sh
export XDG_RUNTIME_DIR=/run/user/$(id -u)
wpctl status
wpctl set-default NUMERO
wpctl set-volume @DEFAULT_AUDIO_SINK@ 1.0
```

## Faire de la machine un lecteur dédié (antiX)

**Lancer Melophily à l'ouverture de session.** Ajoutez cette ligne à `~/.desktop-session/startup` :

```sh
"$HOME/melophily/start.sh" > /dev/null 2>&1 &
```

**Se connecter automatiquement.** Dans `/etc/slimski.local.conf` (avec `sudo`) :

```text
autologin_enabled true
default_user votre_utilisateur
```

**Empêcher les fenêtres du gestionnaire de fichiers au montage de la clé.** Dans `~/.desktop-session/automount.conf`, mettez `fm_usb=FALSE` et `fm_optical=FALSE`. Le gestionnaire zzzfm monte aussi les clés de son côté : pour ne garder qu'un seul montage automatique, arrêtez-le, modifiez ses réglages, puis redémarrez la session.

```sh
pkill -x zzzfm
sed -i 's/^dev_auto_open-b=.*/dev_auto_open-b=2/; s/^dev_automount_removable-b=.*/dev_automount_removable-b=2/; s/^dev_automount_optical-b=.*/dev_automount_optical-b=2/' ~/.config/zzzfm/session
```

## En cas de souci

- Journal du lecteur : `~/melophily/run.log`.
- Journaux audio : `/tmp/pipewire.log`, `/tmp/wireplumber.log`, `/tmp/mpris-proxy.log`.
- Liste de lecture et réglages enregistrés : `~/.config/melophily/state.json`. Une liste enregistrée par une version antérieure (`~/.config/onlyaudioplayer/`) est recopiée au premier lancement.

## Licence

[MIT](LICENSE) © 2026 AudioFeel.
