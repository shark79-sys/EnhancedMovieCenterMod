# EMC Mod Standalone for Enigma2

A modified version of the [Enhanced Movie Center](https://github.com/oe-mirrors/EnhancedMovieCenter)
(EMC), the movie list and player for Enigma2 receivers. Mod by shark79.

It is a plugin of its own: it does not replace the original EMC, both can be installed at the same
time.

This is not the original EMC. Please report problems with this version here and not to the
original authors.

## Preview

Two lines per movie (default):

![Movie list with two lines per movie](docs/movie-list-two-lines.png)

One line per movie:

![Movie list with one line per movie](docs/movie-list-one-line.png)

Player:

![Info bar of the player](docs/player.png)

<details>
<summary>Front displays</summary>

![Front display screens in six sizes](docs/front-displays.png)

</details>

The pictures are drawn from the skins with invented movies. Fonts look a little different on each
receiver.

## What is different

* New look for all EMC screens, with own icons: movie list with **two lines** per movie (default)
  or **one line** per movie. The original EMC styles can still be selected.
* Skins for HD, Full HD, WQHD and 4K menus.
* **Automatic cover download** (off by default): for the selected movie or for all movies in the
  folder. Only covers with a fitting title are taken, existing covers are never overwritten.
* **Front display** screens for 800x480, 480x320, 400x240, 220x176, 132x64 and 96x64, chosen by
  the size of the display, with the channel logo or the icon of the list next to the title.
* Times and bars in the player and on the front display are refreshed every second.

The full list is in [CHANGELOG.md](CHANGELOG.md). Based on EMC commit
[df74a39](https://github.com/oe-mirrors/EnhancedMovieCenter/commit/df74a396277a9b60d01dcce4dc3cb0b0828f713d).

## Install

Download the .ipk from [Releases](https://github.com/shark79-sys/EnhancedMovieCenterMod/releases), copy it to `/tmp` on the receiver and run

```
opkg install /tmp/enigma2-plugin-extensions-emcmod_<version>_all.ipk
```

Then restart the GUI and open *EMC Mod Standalone* from the plugin menu. The settings of an installed
EMC are copied at the first start, after that both have their own.

The video button: if the original EMC is installed, it keeps the button. To use it for the mod, choose
*Start EMC with: Video-button* in the setup of the mod.

### Update from version 4.x

Versions 4.x replaced the original EMC. Install the current version, and then either remove the old version

```
opkg remove enigma2-plugin-extensions-enhancedmoviecenter
```

or install the original again from the feed of your image

```
opkg update
opkg install --force-reinstall --force-downgrade enigma2-plugin-extensions-enhancedmoviecenter
```

## Languages

EMC uses the language of the receiver. 21 languages are included. The texts that are new in this
mod were translated with Claude, corrections from native speakers are welcome.

## Settings

In the EMC setup:

* *Style for original EMC-skin*: two lines, one line or one of the original styles. "Use original
  EMC-skin" must be on.
* *Show Cover* and *Download covers*: manually or automatically.

## Build the .ipk

```
pip install polib
./build-ipk.sh
```

The result is in `dist/`. The package has the architecture `all`, it is pure Python.

## Status

Tested on a receiver with Full HD skin and with 480x320 and 400x240 front displays. The other resolutions,
including the 4K and WQHD skins, and the other display sizes were only checked in a simulation.
Reports from receivers with 4K menus are welcome.

## Licence

GNU GPL v3 or later, without any warranty, see [LICENSE](LICENSE). The copyrights and the list of
changes are in [NOTICE](NOTICE).

This product uses the TMDB API but is not endorsed or certified by TMDB.
