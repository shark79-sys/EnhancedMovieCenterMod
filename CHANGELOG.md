# What's new

Changes compared to the original
[Enhanced Movie Center](https://github.com/oe-mirrors/EnhancedMovieCenter). Mod by shark79.

## 5.0.2 (2026-12-31)

* **Front displays:** new layout for all six sizes. The title is bold, on the left, and has room
  above and below it. Clock and remaining time are bold and white. A title that is too long ends with "...", it is no longer cut off.
* The channel logo of the recording is shown next to the title, or the icon of the movie, folder or
  recording from the list (not on 132x64 and 96x64).
* The progress bar is twice as high, and the background has the colour of the movie list.

## 5.0.0, EMC Mod Standalone

* **Own plugin:** the mod is installed in its own folder `EMCMod` and no longer replaces the
  original EMC or the version of the image. Both can be installed at the same time.
* It has its own settings, key maps, translations, helper files and lists. At the first start the
  settings and lists of an installed EMC are copied once.
* If the original EMC is installed, it keeps the video button. The mod is started from the plugin
  menu, or with a button that can be chosen in its setup.
* New package name `enigma2-plugin-extensions-emcmod`, new name and icon in the plugin menu.

## 4.2.3 (2026-12-30)

* The new texts are translated into all 21 languages of EMC.

## 4.2.2 (2026-12-30)

* Rename: the blue key opens the on-screen keyboard. The number keys still work.

## 4.2.1 (2026-12-30)

* The setup pages of cover search, playlist and movie information, and the rename window have the
  look of EMC as well. Long lines have more room there.
* Cover search: title and result are on one line.

## 4.2.0 (2026-12-30)

* The new skins also work with menus in **4K (3840x2160)** and WQHD (2560x1440), with sharp icons
  for these sizes. Cover search and playlist use bigger text there.
* The original EMC styles exist for HD and Full HD only. With a higher resolution the new look is
  always used.

## 4.1.3 (2026-12-30), first public release

### New look

* Movie list with **two lines per movie** (default): title on top, date below, progress bar on
  the right. Or **one line per movie**, with more movies on a page.
* Details on the right: cover or mini TV, title, date, length, size, channel and description.
* Same look for the player, setup, menu, movie information, playlist, file browser and cover
  search.
* New icons: unwatched, started, watched, recording, folders, trashcan and more.
* The original EMC styles can still be selected in the setup.

### Automatic cover download

* New setting *Download covers*: manually (default), automatically for the selected movie, or
  automatically for all movies in the folder.
* A cover is only taken if the title fits. The year is used if the title or the description of
  the recording has one.
* Existing covers are never overwritten. A wrong cover that is deleted in the cover search is not
  downloaded again.
* Movies without a result are searched again after 14 days.

### Player

* Position, remaining time and progress bar are refreshed every second, also after resuming or
  jumping.
* The total length has a caption.
* HD, UHD, 16:9 and the picture size are refreshed as well. They could be missing before.

### Front display

* Screens for 800x480, 480x320, 400x240, 220x176, 132x64 and 96x64.
* The screen is chosen by the real size of the display. Before, the display screens of EMC were
  skipped by current images.
* Position and remaining time follow the player.

### Other

* Channel logos (picons), long titles and long key names fit into the new lists. Long text ends
  with "…".
* German texts for the new settings.
* Licence and copyright information in the About box and in NOTICE.
* `build-ipk.sh` builds the package without a full image build.

### Known limits

* Question dialogs and messages use the skin of the image.
* Shows and news often have no cover on themoviedb.org. Movies with the same title can be mixed up.
* Tested on one receiver with a Full HD skin and a 480x320 display. Other sizes were only checked
  in a simulation.
