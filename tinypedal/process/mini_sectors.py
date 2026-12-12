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

"""Personal mini-sector timing for the three official track sectors."""

from __future__ import annotations

from bisect import bisect_right
from math import isfinite

from .. import calculation as calc


def sector_layout(
    boundaries: tuple[float, float, float], count: int, checkpoints: tuple[float, ...] = (),
) -> tuple[tuple[float, ...], ...]:
    """Group split endpoints by sector, always including both timing lines and the finish."""
    start = 0.0
    groups = []
    for end in boundaries:
        if checkpoints:
            inner = sorted({point for point in checkpoints if start < point < end})
        else:
            inner = [start + (end - start) * index / count for index in range(1, count)]
        groups.append((*inner, end))
        start = end
    return tuple(groups)


def split_times(trace: tuple, endpoints: tuple[float, ...]) -> list[int]:
    """Interpolate a completed distance/time trace into mini-sector times in milliseconds."""
    if (len(trace) < 2 or trace[0][:2] != (0.0, 0.0)
            or not isfinite(trace[-1][0]) or abs(trace[-1][0] - endpoints[-1]) > 2):
        return []
    # 先对累计时间取整再相减，保证小段用时之和等于整圈成绩。
    cumulative = [0]
    for distance in endpoints[:-1]:
        idx = calc.binary_search_higher_column(trace, distance, 0, len(trace) - 1)
        if idx == 0:
            return []
        seconds = calc.linear_interp(distance, *trace[idx - 1][:2], *trace[idx][:2])
        if not isfinite(seconds):
            return []
        cumulative.append(round(seconds * 1000))
    if not isfinite(trace[-1][1]):
        return []
    cumulative.append(round(trace[-1][1] * 1000))
    times = [right - left for left, right in zip(cumulative, cumulative[1:])]
    return times if min(times) > 0 else []


def mini_sector_status(time_ms: int, personal: int, session: int, slow_percent: float) -> str:
    """Compare one mini-sector against the player's own pre-lap records."""
    if not time_ms:
        return "pending"
    if not personal:
        return "no_reference"
    if time_ms < personal:
        return "personal_best"
    if time_ms < session:
        return "session_best"
    if time_ms > personal and (time_ms - personal) * 100 >= personal * slow_percent:
        return "slow"
    return "normal"


class MiniSectors:
    """Live splits and the last confirmed records for a single track layout."""

    def __init__(self, groups: tuple[tuple[float, ...], ...], slow_percent: float):
        self.groups = groups
        self.endpoints = tuple(point for group in groups for point in group)
        self.slow_percent = max(0.0, slow_percent)
        self.personal = [0] * len(self.endpoints)
        self.session = [0] * len(self.endpoints)
        self.reference = []
        self.reset_lap()

    def reset_lap(self):
        self.times = [0] * len(self.endpoints)
        self.previous_sample = (0.0, 0.0)
        self.last_crossing = 0
        self.index = 0

    def advance(self, distance: float, seconds: float):
        """Interpolate each crossed line, including several lines in one telemetry update."""
        previous_distance, previous_time = self.previous_sample
        if distance <= previous_distance or seconds < previous_time or not isfinite(distance + seconds):
            return
        # 中途启用或遥测跳变时，跳过缺少起点数据的小段。
        if distance - previous_distance > 100:
            self.index = bisect_right(self.endpoints, distance)
            self.last_crossing = None
        while self.index < len(self.endpoints) and distance >= self.endpoints[self.index]:
            crossing = round(1000 * calc.linear_interp(
                self.endpoints[self.index], previous_distance, previous_time, distance, seconds,
            ))
            if self.last_crossing is not None and crossing > self.last_crossing:
                self.times[self.index] = crossing - self.last_crossing
            self.last_crossing = crossing
            self.index += 1
        self.previous_sample = distance, seconds

    def compare(self, times: list[int]) -> tuple:
        """Return individual colors and each sector's gap at its last completed split."""
        result = []
        start = 0
        for group in self.groups:
            end = start + len(group)
            colors = tuple(
                mini_sector_status(
                    times[i], self.personal[i], self.session[i], self.slow_percent,
                ) for i in range(start, end)
            )
            gap = None
            if self.reference:
                completed = [i for i in range(start, end) if times[i]]
                if completed and len(completed) == completed[-1] - start + 1:
                    gap = sum(times[i] - self.reference[i] for i in completed)
            result.append((colors, gap))
            start = end
        return tuple(result)

    def update_bests(self, times: list[int], *, session: bool = True):
        """Only use confirmed laps, comparing against the previous records before updating."""
        for i, value in enumerate(times):
            if not self.personal[i] or value < self.personal[i]:
                self.personal[i] = value
            if session and (not self.session[i] or value < self.session[i]):
                self.session[i] = value
