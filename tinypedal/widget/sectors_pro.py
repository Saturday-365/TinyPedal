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

"""Sectors Pro: three official sectors with personal mini-sector comparisons."""

from __future__ import annotations

from PySide2.QtCore import QPoint, Qt
from PySide2.QtGui import QColor, QPainter, QPolygon

from .. import api, minfo, realtime_state
from .. import calculation as calc
from ..constant import DATA
from ..process.mini_sectors import MiniSectors, sector_layout, split_times
from ..userfile.checkpoint import load_checkpoints_file
from ..userfile.mini_sectors import MiniSectorFile
from ..validator import is_same_session
from ._base import Overlay

REFERENCE_LABELS = {"Best": "PB", "Session": "SES", "Stint": "ST", "Last": "PREV"}


class Realtime(Overlay):
    """Horizontal S1 / S2 / S3 timing overlay."""

    def __init__(self, config, widget_name):
        super().__init__(config, widget_name)
        cfg = self.wcfg
        font = self.config_font(cfg["font_name"], cfg["font_size"], cfg["font_weight"])
        self.setFont(font)
        metrics = self.get_font_metrics(font)
        # 直接按矩形居中绘字，自动对齐数字的实际可见高度。
        if cfg["enable_auto_font_offset"]:
            self.offset = (2 * metrics.descent + metrics.capital - metrics.height) // 2
        else:
            self.offset = metrics.voffset
        self.padding = max(1, self.set_padding(font.pixelSize(), cfg["bar_padding"]))
        self.gap = max(0, cfg["bar_gap"])
        self.row_height = metrics.height + self.padding
        self.bar_height = max(1, cfg["mini_sector_bar_height"])
        self.bar_gap = max(0, cfg["mini_sector_bar_gap"])
        self.count = min(max(1, cfg["number_of_mini_sectors"]), 24)
        self.column_width = max(
            metrics.metrics.horizontalAdvance("S3 +99.999") + 2 * self.padding,
            self.count * (self.bar_gap + 3) + 2 * self.padding,
        )
        self.sector_top = self.row_height + self.gap if cfg["show_laptime"] else 0
        self.setFixedSize(
            3 * self.column_width + 2 * self.gap,
            self.sector_top + self.row_height + self.bar_height + 6,
        )
        self.colors = {key: QColor(value) for key, value in cfg.items() if "color" in key}
        self.source = cfg["deltabest_source"]
        self.freeze = min(max(cfg["freeze_duration"], 0), 30)
        self.session = ("", -1, -1, -1)
        self.length = 0.0
        self.records = None
        self.timing = None
        self.post_update()

    def post_update(self):
        self.reset = None
        self.frozen = None
        self.current_time = 0.0
        self.reference_time = 0.0
        self.progress = 0.0
        self.active_index = -1
        self.rows = ((("pending",) * self.count, None),) * 3
        self.update()

    def start_session(self, length):
        self.post_update()
        combo = api.read.session.combo_name()
        session_id = api.read.session.identifier()
        if abs(length - self.length) > 0.1 or not is_same_session(combo, session_id, self.session):
            self.records = MiniSectorFile(
                self.cfg.path.sector_best, combo, self.wcfg["enable_mini_sector_saving"],
            )
            self.timing = None
        self.session = (combo, *session_id)
        self.length = length
        self.reset = realtime_state.resets
        self.lap = api.read.lap.completed()
        self.last_trace = minfo.delta.deltaLastData
        self.previous_sector = -1
        self.learned = [0.0, 0.0]
        self.boundaries = self.records.sector_lines(length)
        self.checkpoints = None
        if self.timing:
            self.timing.reset_lap()
            self.boundaries = tuple(group[-1] for group in self.timing.groups)

    def find_boundaries(self, distance):
        # 地图中的分段线是节点索引，先换算为实际里程。没有地图时学习游戏的分段切换点。
        mapping = minfo.mapping
        indices = mapping.sectors
        nodes = mapping.elevations
        if (len(indices) == 2 and 0 < indices[0] < indices[1] < len(nodes)
                and abs(nodes[-1][0] - self.length) < 100):
            first, second = (nodes[index][0] for index in indices)
            if 0 < first < second < self.length:
                return first, second, self.length

        sector = api.read.lap.sector_index()
        if sector in (1, 2) and sector == self.previous_sector + 1:
            self.learned[sector - 1] = round(distance, 1)
        self.previous_sector = sector
        first, second = self.learned
        if 0 < first < second < self.length:
            return first, second, self.length
        return ()

    def configure_splits(self):
        points = ()
        if self.wcfg["enable_custom_checkpoints"]:
            # 只读取用户自定义的检查点，缺少文件时仍按每个官方赛段等分。
            points, _ = load_checkpoints_file(
                self.cfg.path.checkpoints, api.read.session.track_name(), self.length,
            )
        self.checkpoints = minfo.checkpoint.positions
        groups = sector_layout(self.boundaries, self.count, points)
        if not self.timing or groups != self.timing.groups:
            self.timing = MiniSectors(groups, self.wcfg["slow_threshold_percent"])
            self.records.restore(self.timing, api.read.session.identifier())
            self.frozen = None
        self.best_trace = None
        self.session_trace = None
        self.reference = None

    def load_bests(self):
        # Delta 可能比浮窗晚加载。首次使用时从现有最快圈提取小段基准。
        delta = minfo.delta
        if self.best_trace is not delta.deltaBestData:
            self.best_trace = delta.deltaBestData
            self.timing.update_bests(split_times(self.best_trace, self.timing.endpoints), session=False)
        if self.session_trace is not delta.deltaSessionData:
            self.session_trace = delta.deltaSessionData
            self.timing.update_bests(split_times(self.session_trace, self.timing.endpoints))

    def set_reference(self):
        self.reference = getattr(minfo.delta, f"delta{self.source}Data")
        self.timing.reference = split_times(self.reference, self.timing.endpoints)
        self.reference_time = self.reference[-1][1] if self.timing.reference else 0.0

    def finish_lap(self, trace, seconds):
        # Delta 模块仅发布已验证的完整圈。先用过线前的纪录着色，再写入新的最佳成绩。
        times = split_times(trace, self.timing.endpoints)
        if not times:
            return
        self.frozen = self.timing.compare(times), self.reference_time, trace[-1][1]
        self.freeze_until = seconds + self.freeze
        self.timing.update_bests(times)
        session_id = api.read.session.identifier()
        self.session = (self.records.combo, *session_id)
        self.records.save(self.timing, session_id)

    def timerEvent(self, event):
        if realtime_state.spectating or api.read.vehicle.in_garage():
            if self.reset is not None:
                self.post_update()
            return
        length = api.read.lap.track_length()
        if length <= 0:
            return
        if self.reset != realtime_state.resets or abs(length - self.length) > 0.1:
            self.start_session(length)

        distance = api.read.lap.distance()
        seconds = api.read.timing.current_laptime()
        self.current_time = seconds
        if not self.boundaries:
            self.boundaries = self.find_boundaries(distance)
            if not self.boundaries:
                self.update()
                return
        if (self.checkpoints is None or
                self.wcfg["enable_custom_checkpoints"] and self.checkpoints is not minfo.checkpoint.positions):
            self.configure_splits()

        timing = self.timing
        lap = api.read.lap.completed()
        if lap != self.lap and 0 <= distance < min(200, length / 2):
            # 等待 Delta 确认成绩时短暂保留过线前的色条，后台继续记录新一圈。
            self.frozen = None
            if self.freeze and lap > self.lap and any(timing.times) and api.read.timing.is_last_valid():
                self.frozen = self.rows, self.reference_time, api.read.timing.last_laptime()
                self.freeze_until = min(1.5, self.freeze)
            self.lap = lap
            timing.reset_lap()

        if minfo.delta.dataReset == self.reset:
            trace = minfo.delta.deltaLastData
            if trace is not self.last_trace:
                self.last_trace = trace
                if len(trace) > 1 and api.read.timing.is_last_valid():
                    self.finish_lap(trace, seconds)
            self.load_bests()
            if self.reference is not getattr(minfo.delta, f"delta{self.source}Data"):
                self.set_reference()

        if 0 <= distance < length and seconds > 0:
            timing.advance(distance, seconds)
        if self.frozen and seconds >= self.freeze_until:
            self.frozen = None
        if not self.frozen:
            self.rows = timing.compare(timing.times)
            self.active_index = timing.index
            if self.active_index < len(timing.endpoints):
                start = timing.endpoints[self.active_index - 1] if self.active_index else 0
                end = timing.endpoints[self.active_index]
                self.progress = min(max((distance - start) / (end - start), 0), 1)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.frozen:
            rows, target, current = self.frozen
            active = -1
        else:
            rows, target, current = self.rows, self.reference_time, self.current_time
            active = self.active_index
        if self.wcfg["show_laptime"]:
            width = (self.width() - self.gap) // 2
            self.draw_clock(painter, 0, width, REFERENCE_LABELS[self.source], target, "target")
            self.draw_clock(
                painter, width + self.gap, self.width() - width - self.gap,
                "LAST" if self.frozen else "LAP", current, "current",
            )
        offset = 0
        for index, (colors, gap) in enumerate(rows):
            self.draw_sector(painter, index, colors, gap, active - offset)
            offset += len(colors)
        painter.end()

    def draw_clock(self, painter, x, width, label, seconds, name):
        painter.fillRect(x, 0, width, self.row_height, self.colors[f"background_color_{name}_time"])
        painter.setPen(self.colors[f"font_color_{name}_time"])
        rect = (x + self.padding, self.offset, width - 2 * self.padding, self.row_height)
        painter.drawText(*rect, Qt.AlignLeft | Qt.AlignVCenter, label)
        text = calc.sec2laptime_full(seconds) if seconds > 0 else "-:--.---"
        painter.drawText(*rect, Qt.AlignRight | Qt.AlignVCenter, text)

    def draw_sector(self, painter, index, colors, gap, active):
        left = index * (self.column_width + self.gap)
        current = 0 <= active < len(colors)
        background = "background_color_active_sector" if current else "background_color_sector"
        painter.fillRect(left, self.sector_top, self.column_width,
                         self.height() - self.sector_top, self.colors[background])
        width = self.column_width - self.padding * 2
        left += self.padding
        rect = (left, self.sector_top + self.offset, width, self.row_height)
        painter.setPen(self.colors["font_color_sector"])
        align = Qt.AlignLeft | Qt.AlignVCenter if self.wcfg["show_sector_delta"] else Qt.AlignCenter
        painter.drawText(*rect, align, DATA.SECTOR_ABBR_ID[index])
        if self.wcfg["show_sector_delta"]:
            text = "-.---"
            if gap is not None:
                text = f"{gap / 1000:+.3f}"
                painter.setPen(self.colors["font_color_time_gain" if gap < 0 else "font_color_time_loss"])
            painter.drawText(*rect, Qt.AlignRight | Qt.AlignVCenter, text)

        top = self.sector_top + self.row_height
        count = len(colors)
        spacing = min(self.bar_gap, max(0, width // count - 2))
        for i, status in enumerate(colors):
            x = left + (width + spacing) * i // count
            end = left + (width + spacing) * (i + 1) // count - spacing
            painter.fillRect(x, top, end - x, self.bar_height, self.colors[f"mini_sector_color_{status}"])
            if i == active:
                color = self.colors["mini_sector_color_current"]
                size = round((end - x) * self.progress)
                painter.fillRect(x, top, size, self.bar_height, color)
                y = top + self.bar_height + 1
                painter.setPen(Qt.NoPen)
                painter.setBrush(color)
                painter.drawPolygon(QPolygon([
                    QPoint(x + size, y), QPoint(x + size - 4, y + 4), QPoint(x + size + 4, y + 4),
                ]))
