# Clipforge updates

Versions of Clipforge for friends. The app downloads them itself: open **Tools > Updates…** in Clipforge to install a newer version or go back to an older one. Your settings, clips and edits stay as they are.

Every version is listed in `versions.json` and stored as `versions/clipforge-app-<version>.zip`: the app's own files plus `update-manifest.json` (a SHA-256 checksum for every file, checked before anything is installed). Python and FFmpeg are not in it; they come with the first full download.

New to Clipforge? Ask Kian for the full download first.

## Install button does nothing (2.18 and 2.18.2)
Those versions have a bug in the Updates window. Fix it once by hand: download [fix/updatewin.py](https://raw.githubusercontent.com/kianerbest/clipforge-updates/main/fix/updatewin.py) (right-click > Save link as), put it in your Clipforge **app** folder (replace the old file), quit Clipforge from the tray, open it again, then use Tools > Updates as normal.
