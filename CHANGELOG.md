# What's new

Changes compared to the original
[Enhanced Movie Center](https://github.com/oe-mirrors/EnhancedMovieCenter). Mod by shark79.

## 5.4.1 (2027-01-02)

### Series and recordings

* **Series:** the episodes of a series in one folder are one row, with the number of episodes and how many
  were watched. OK opens it, sorted by season and episode, with the cursor on the first one that was not
  watched. The files stay where they are. The numbers are read from the title or the description, like
  "S02E05", "2x05" or "Season 2, Episode 5", in many languages.
* **Recordings begin with the programme:** a recording that was not begun yet starts at the mark for the
  beginning of the programme, also if the lead time is longer than the one in the settings of the image.
* **Next episode:** when the programme ends, a small box asks for the next episode for 15 seconds, also from
  other folders. The movie goes on meanwhile. The end is the mark that the receiver sets while recording, without
  such a mark it is the end of the file. It can also start by itself after 15 seconds (setting).
  From the end of the programme on an episode counts as watched, also when it is stopped in the run-out.
* **Series into folders of their own:** for a new series EMC asks once whether the episodes are moved into a
  folder with its name. New recordings then follow by themselves. It can also be automatic or off (setting).
  Nothing is overwritten, and a movie that is being recorded or played is moved later.

![Series in the movie list](docs/5.4/2-serien.png)
![Question for the next episode](docs/5.4/4-naechste.png)
![Question for the folder of a series](docs/5.4/5-frage.png)

### Movie list and player

* **Search field** as the first row of the movie list: finds movies in all folders by a part of the title,
  also without accents. The key 5 and the menu open the search too. From a hit the blue key opens its folder.
* **Continue watching:** a row with all movies from all folders that were started and not watched to the
  end, with the time left. The movies stay in their folders. After 30 days they are no longer shown there
  (setting).
* **Folder preview:** when the cursor is on a folder, its movies are shown on the right as in the movie list,
  the newest first, with the date and the time left or "watched" (setting). "Continue watching" shows its
  movies in the same way. A long list scrolls by itself, and now long descriptions do so in all windows.
* **Quick jumps in the info bar:** the keys 7, 4, 1, 3, 6, 9 and how far they jump, with the widths set in the
  image. The pressed key is marked.
* **The trashcan is at the end of the list.** A setting puts it back above the folders.
* **"Latest Recordings" is off by default.** It disappears for everyone who never changed this setting,
  and can be switched on again in the settings.
* Titles with accents and umlauts are sorted in the right place.
* Folders no longer show the date 01.01.1970.

![Search](docs/5.4/1-suche.png)
![Folder preview](docs/5.4/6-ordner.png)
![Quick jumps](docs/5.4/7-sprungtasten.png)

## 5.2.1 (2027-01-01)

For the glass style and the transparent windows, which have no small TV window:

* Covers are switched on by themselves, in the place of the small TV window. They can be switched off
  again. Back in the normal windows the setting is as before.
* A movie without a cover has no empty place: title and description move up and use it.
* A long description scrolls by itself.
* The movie preview is off, and its settings are not shown, because it needs the small TV window.

## 5.2.0 (2026-12-31)

### New look

* **Five colours** in the setup under Design: dark blue, black, grey, dark red and dark green, for the
  movie list, the menus, the player and the front display, with fitting icons.
* **Glass style:** round corners, light edges and a shining selected row, with the TV picture behind it
  (not with 4K menus).
* **Transparency** from 0 to 40 % for the normal windows, the TV picture shines through the windows.
* **Text size** of the movie list: small, normal or large.
* The short description is no longer shown after the title in the list. It can be switched on again under
  Settings, "Try to load extra title and more from .meta files".
* The date below a long title stays visible while the title moves in the selected row.
* The texts of the settings lists keep a gap to the edge of the row on every image.

### New functions

* **Movie list:** always up to date when EMC opens. New recordings appear by themselves, also when
  the disk has to wake up first or when they are in another folder. The cursor stays on its movie.
* The version is shown at the bottom right of the movie list.
* **New menu** with Functions, Design, Settings, Updates, Error report and Help. The number keys open
  an entry directly. The settings are split into pages.
* **Favourites:** the most used functions are at the top of the functions, the blue key changes them.
* **Cover search:** opens directly with up to 10 covers from themoviedb.org, for movies **and**
  series. The green key changes the search text. TheTVDB and IMDb are gone, they no longer answered.
  An own TMDB key can be entered.
* **Updates:** EMC tells when there is a new version on GitHub, and installs it if you want. The
  check runs at most once a day and can be switched off.
* **Error report:** one file with version, image, settings and the last crash for the forum, without
  names of movies, addresses and keys.
* **Help:** a page of its own with all keys, tips and information.
* **Rename:** the title comes first, it is the name in the list. A new title is now also shown for
  mp4, mkv and other files, and the cursor stays on the movie.
  The preset "Performance" no longer switches off the titles from the .meta files.
* Setup: the values have the same size as the names.
* **Create directory** uses the on-screen keyboard and offers to move the marked movies into it.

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
