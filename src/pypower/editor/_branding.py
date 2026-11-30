"""@private Name of the editor shown in the browser page

`APP_NAME` is shown wherever eudoxys/ppedit shows `ppedit`: the window
title, the top-bar title, tooltips, server status dialogs and messages,
and the About dialog heading. `APP_MARK` is the leading part of the name
drawn in the accent color in the top bar (`""` for none; it is ignored
when the name does not start with it).

The name only changes what the page shows. The About dialog keeps
ppedit's copyright, license and funding acknowledgment, and says that the
editor is based on ppedit (`pypower.editor.server.about`).
"""

APP_NAME = "Arras PyPower"
"""@private Name of the editor shown in the browser page"""

APP_MARK = "Arras"
"""Leading part of `APP_NAME` drawn in the accent color in the top bar"""
