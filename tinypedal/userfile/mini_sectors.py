#  TinyPedal is an open-source overlay application for racing simulation.
#  Copyright (C) 2022-2026 TinyPedal developers, see contributors.md file
#
#  This file is part of TinyPedal.
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program.  If not, see <https://www.gnu.org/licenses/>.

"""Per-combination mini-sector records, separated by timing line positions."""

from __future__ import annotations

import json
import logging
import os
from tempfile import NamedTemporaryFile

from ..process.mini_sectors import MiniSectors
from ..validator import invalid_save_name, is_same_session

logger = logging.getLogger(__name__)


class MiniSectorFile:
    """Keep different split layouts in the same file without mixing their records."""

    def __init__(self, folder: str, combo: str, enabled: bool):
        self.combo = combo
        self.filename = ""
        self.layouts = {}
        self.boundaries = ()
        if not enabled or invalid_save_name(combo):
            return
        self.filename = os.path.join(folder, f"{combo}.microsectors.json")
        try:
            with open(self.filename, encoding="utf-8") as source:
                data = json.load(source)
            self.boundaries = tuple(data["boundaries"])
            if isinstance(data["layouts"], dict):
                self.layouts = data["layouts"]
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError):
            logger.warning("USERDATA: unable to load %s", self.filename)

    def sector_lines(self, length: float) -> tuple:
        """Reuse learned sector positions so a few meters of sampling jitter do not move splits."""
        if len(self.boundaries) != 3 or not all(isinstance(x, (int, float)) for x in self.boundaries):
            return ()
        first, second, finish = self.boundaries
        if 0 < first < second < length and abs(finish - length) < 0.1:
            return first, second, length
        return ()

    def restore(self, timing: MiniSectors, session_id: tuple):
        record = self.layouts.get(layout_key(timing))
        if not isinstance(record, dict):
            return
        count = len(timing.endpoints)
        for key in ("personal", "session"):
            values = record.get(key)
            if not isinstance(values, list) or len(values) != count:
                return
            if not all(type(value) is int and value > 0 for value in values):
                return
        timing.personal[:] = record["personal"]
        previous = record.get("session_id")
        if (isinstance(previous, list) and len(previous) == 3
                and all(type(value) is int for value in previous)
                and is_same_session(self.combo, session_id, (self.combo, *previous))):
            timing.session[:] = record["session"]

    def save(self, timing: MiniSectors, session_id: tuple):
        if not self.filename:
            return
        self.boundaries = tuple(group[-1] for group in timing.groups)
        self.layouts[layout_key(timing)] = {
            "personal": timing.personal.copy(),
            "session": timing.session.copy(),
            "session_id": session_id,
        }
        # 同目录临时文件写完再替换，避免退出或写入失败破坏原有纪录。
        temporary = None
        try:
            with NamedTemporaryFile(
                mode="w", dir=os.path.dirname(self.filename), encoding="utf-8", delete=False,
            ) as target:
                temporary = target.name
                json.dump({"boundaries": self.boundaries, "layouts": self.layouts}, target)
            os.replace(temporary, self.filename)
        except OSError:
            logger.warning("USERDATA: unable to save %s", self.filename, exc_info=True)
            if temporary:
                try:
                    os.remove(temporary)
                except OSError:
                    pass


def layout_key(timing: MiniSectors) -> str:
    return "|".join(",".join(f"{distance:.3f}" for distance in group) for group in timing.groups)
