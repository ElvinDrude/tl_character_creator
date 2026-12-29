TonyLARP Character Creator
==========================

A character creator for the TonyLARP rules (BathLARP).

Running it
----------
Windows:  run "TonyLARP Character Creator.exe" in the "TonyLARP Character Creator"
          folder.
macOS:    open "TonyLARP Character Creator.app". It isn't signed, so the first time
          right-click (or Control-click) it and choose Open.
Linux:    run "TonyLARP Character Creator" in the "TonyLARP Character Creator" folder.

Keep the folder together: the program needs the files beside it.

The rules data
--------------
The rules the app uses are the files in the "data" folder (beside the program, or on
macOS beside the app). To use newer rules data, replace that folder's contents with a
newer copy (the same layout: "dataset.yaml" and the folders beside it). If the files
can't be read, the app says so when it starts.

Licences
--------
The app is licensed under the Apache License 2.0 (LICENSE.txt). It uses Qt and PySide6
(Qt for Python) under the GNU Lesser General Public License v3: you may replace the Qt
and PySide6 libraries in the folder with your own build of the same version. Their
source is at https://download.qt.io/official_releases/qt/ and
https://download.qt.io/official_releases/QtForPython/. Help > Licences in the app lists
every part of it with its licence's text.
