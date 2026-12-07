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

"""
Track & pace notes editor
"""

from __future__ import annotations

import os

from PySide2.QtCore import QPoint, Qt
from PySide2.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from .. import api, cfg
from ..constant import DATA
from ..userfile.track_notes import (
    COLUMN_DISTANCE,
    COLUMN_TAGS,
    NOTESTYPE_CHECKPOINT,
    NOTESTYPE_PACE,
    NOTESTYPE_TRACK,
    TAG_PITNOTES,
    create_notes_metadata,
    load_notes_file,
    save_notes_file,
    set_notes_extension,
    set_notes_filter,
    set_notes_header,
    set_notes_header_by_filter,
    set_notes_parser,
    set_notes_writer,
)
from ._common import (
    QVAL_FILENAME,
    BaseDialog,
    BaseEditor,
    BatchOffset,
    CompactButton,
    FloatTableItem,
    TableBatchReplace,
    UIScaler,
)
from .i18n import file_filter_label, header_label
from .track_map_viewer import MapView


def set_file_path(notes_type: str, filename: str = "") -> str:
    """Set file path"""
    if notes_type == NOTESTYPE_PACE:
        filepath = cfg.path.pace_notes
    elif notes_type == NOTESTYPE_CHECKPOINT:
        filepath = cfg.path.checkpoints
    else:
        filepath = cfg.path.track_notes
    return f"{filepath}{filename}"


def notes_file_filters(notes_type: str) -> dict[str, str]:
    """Map the selected display filter back to its file format."""
    # Qt 返回显示的筛选项，导入和导出仍按原筛选项判断格式。
    return {file_filter_label(source): source for source in set_notes_filter(notes_type).split(";;")}


class TrackNotesEditor(BaseEditor):
    """Track & pace notes editor, or checkpoints editor

    Args:
        title: editor window title.
        notes_type: set notes type override.
    """

    def __init__(self, parent, title: str, notes_type: str = ""):
        super().__init__(parent)
        self.set_utility_title(title)

        self.decimals = 2
        self.notes_type = notes_type
        self.notes_header = None
        self.notes_metadata = create_notes_metadata()
        self._verify_enabled = True

        # Set status bar
        self.status_bar = QStatusBar(self)

        # Set panels
        self.trackmap_panel = self.set_layout_trackmap()
        self.editor_panel = self.set_layout_editor()
        splitter = QSplitter(Qt.Horizontal, self)
        splitter.setHandleWidth(5)
        splitter.addWidget(self.trackmap_panel)
        splitter.addWidget(self.editor_panel)
        splitter.setCollapsible(0, False)
        splitter.setCollapsible(1, False)
        #splitter.setStretchFactor(0,1)

        # Init setting & table
        if self.notes_type == NOTESTYPE_CHECKPOINT:
            self.create_checkpoints()
        else:
            self.create_pacenotes()

        # Set layout
        layout_main = QVBoxLayout()
        layout_main.setContentsMargins(self.MARGIN, self.MARGIN, self.MARGIN, 0)
        layout_main.addWidget(splitter, stretch=1)
        layout_main.addWidget(self.status_bar)
        self.setLayout(layout_main)

    def toggle_trackmap_panel(self, checked: bool):
        """Toggle trackmap panel"""
        self.trackmap_panel.setHidden(not checked)
        self.button_showmap.setText(self.tr("Hide Map") if checked else self.tr("Show Map"))

    def set_layout_trackmap(self):
        """Set track map panel"""
        self.trackmap = MapView(self)
        self.trackmap.reloaded.connect(self.mark_positions_on_map)

        layout_map_wrap = QVBoxLayout()
        layout_map_wrap.addWidget(self.trackmap)
        layout_map_wrap.setContentsMargins(0, 0, 0, 0)

        frame_trackmap = QFrame(self)
        frame_trackmap.setLayout(layout_map_wrap)
        frame_trackmap.setFrameShape(QFrame.StyledPanel)

        layout_trackmap = QVBoxLayout()
        layout_trackmap.addLayout(self.trackmap.set_button_layout())
        layout_trackmap.addWidget(frame_trackmap)
        layout_trackmap.addLayout(self.trackmap.set_control_layout())
        layout_trackmap.setContentsMargins(0, 0, 0, 0)

        trackmap_panel = QFrame(self)
        trackmap_panel.setMinimumSize(UIScaler.size(38), UIScaler.size(38))
        trackmap_panel.setLayout(layout_trackmap)
        return trackmap_panel

    def set_layout_editor(self):
        """Set editor panel"""
        # Notes table
        self.table_notes = QTableWidget(self)
        self.table_notes.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_notes.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.table_notes.cellChanged.connect(self.verify_input)

        self.table_notes.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table_notes.customContextMenuRequested.connect(self.open_context_menu)

        # Notes filename edit
        self.filename_entry = QLineEdit()
        self.filename_entry.setValidator(QVAL_FILENAME)

        # File menu
        file_menu = QMenu(self)

        if self.notes_type == NOTESTYPE_CHECKPOINT:
            load_checkpoints = file_menu.addAction(self.tr("Load Checkpoints From Session"))
            load_checkpoints.triggered.connect(self.load_checkpoints_session)

            file_menu.addSeparator()

            create_checkpoints = file_menu.addAction(self.tr("New Checkpoints"))
            create_checkpoints.triggered.connect(self.create_checkpoints)

            open_checkpoints = file_menu.addAction(self.tr("Open Checkpoints"))
            open_checkpoints.triggered.connect(self.load_checkpoints_file)
        else:
            load_pacenotes = file_menu.addAction(self.tr("Load Pace Notes From Session"))
            load_pacenotes.triggered.connect(self.load_pacenotes_session)

            load_tracknotes = file_menu.addAction(self.tr("Load Track Notes From Session"))
            load_tracknotes.triggered.connect(self.load_tracknotes_session)

            file_menu.addSeparator()

            create_pacenotes = file_menu.addAction(self.tr("New Pace Notes"))
            create_pacenotes.triggered.connect(self.create_pacenotes)

            create_tracknotes = file_menu.addAction(self.tr("New Track Notes"))
            create_tracknotes.triggered.connect(self.create_tracknotes)

            file_menu.addSeparator()

            open_pacenotes = file_menu.addAction(self.tr("Open Pace Notes"))
            open_pacenotes.triggered.connect(self.load_pacenotes_file)

            open_tracknotes = file_menu.addAction(self.tr("Open Track Notes"))
            open_tracknotes.triggered.connect(self.load_tracknotes_file)

        button_file = CompactButton(self.tr("File"), has_menu=True)
        button_file.setMenu(file_menu)

        # Set position menu
        setpos_menu = QMenu(self)

        setpos_frommap = setpos_menu.addAction(self.tr("From Map"))
        setpos_frommap.triggered.connect(self.set_position_from_map)

        setpos_fromtele = setpos_menu.addAction(self.tr("From Telemetry"))
        setpos_fromtele.triggered.connect(self.set_position_from_tele)

        button_setpos = CompactButton(self.tr("Set Pos"), has_menu=True)
        button_setpos.setMenu(setpos_menu)

        # Button
        self.button_showmap = CompactButton(self.tr("Hide Map"))
        self.button_showmap.setCheckable(True)
        self.button_showmap.setChecked(True)
        self.button_showmap.clicked.connect(self.toggle_trackmap_panel)

        # Add menu
        add_menu = QMenu(self)

        add_empty = add_menu.addAction(self.tr("Empty"))
        add_empty.triggered.connect(self.add_notes)

        add_frommap = add_menu.addAction(self.tr("From Map"))
        add_frommap.triggered.connect(self.add_notes_from_map)

        add_fromtele = add_menu.addAction(self.tr("From Telemetry"))
        add_fromtele.triggered.connect(self.add_notes_from_tele)

        button_add = CompactButton(self.tr("Add"), has_menu=True)
        button_add.setMenu(add_menu)

        button_sort = CompactButton(self.tr("Sort"))
        button_sort.clicked.connect(self.sort_notes)

        button_delete = CompactButton(self.tr("Delete"))
        button_delete.clicked.connect(self.delete_notes)

        button_replace = CompactButton(self.tr("Replace"))
        button_replace.clicked.connect(self.open_replace_dialog)

        button_offset = CompactButton(self.tr("Offset"))
        button_offset.clicked.connect(self.open_offset_dialog)

        button_metadata = CompactButton(self.tr("Info"))
        button_metadata.clicked.connect(self.open_metadata_dialog)

        button_save = CompactButton(self.tr("Save As"))
        button_save.clicked.connect(self.saving)

        button_close = CompactButton(self.tr("Close"))
        button_close.clicked.connect(self.close)

        layout_top = QHBoxLayout()
        layout_top.addWidget(self.button_showmap)
        layout_top.addWidget(button_file)
        layout_top.addWidget(self.filename_entry, stretch=1)
        layout_top.addWidget(button_metadata)
        layout_top.addWidget(button_save)

        layout_button = QHBoxLayout()
        layout_button.addWidget(button_setpos)
        layout_button.addWidget(button_add)
        layout_button.addWidget(button_sort)
        layout_button.addWidget(button_delete)
        layout_button.addWidget(button_replace)
        layout_button.addWidget(button_offset)
        layout_button.addStretch(1)
        layout_button.addWidget(button_close)

        layout_editor = QVBoxLayout()
        layout_editor.addLayout(layout_top)
        layout_editor.addWidget(self.table_notes)
        layout_editor.addLayout(layout_button)
        layout_editor.setContentsMargins(0, 0, 0, 0)

        editor_panel = QFrame(self)
        editor_panel.setMinimumSize(UIScaler.size(34), UIScaler.size(38))
        editor_panel.setLayout(layout_editor)
        return editor_panel

    def set_notes_type(self, notes_type: str):
        """Set notes type"""
        self.notes_type = notes_type
        self.notes_header = set_notes_header(notes_type)
        if notes_type == NOTESTYPE_CHECKPOINT:
            notes_label = self.tr("Checkpoints")
        elif notes_type == NOTESTYPE_PACE:
            notes_label = self.tr("Pace Notes")
        else:
            notes_label = self.tr("Track Notes")
        self.status_bar.showMessage(self.tr("Edit Mode: {notes_type}").format(notes_type=notes_label), 0)
        self.filename_entry.setPlaceholderText(self.tr("{notes_type} Name").format(notes_type=notes_label))

    def create_pacenotes(self):
        """Create pace notes file"""
        self.create_new_file(NOTESTYPE_PACE)

    def create_tracknotes(self):
        """Load track notes file"""
        self.create_new_file(NOTESTYPE_TRACK)

    def create_checkpoints(self):
        """Create checkpoints file"""
        self.create_new_file(NOTESTYPE_CHECKPOINT)

    def create_new_file(self, notes_type: str):
        """Create new file"""
        if not self.confirm_discard():
            return

        track_name = self.get_track_name()
        self.set_notes_type(notes_type)
        self.filename_entry.setText(track_name)
        self.notes_metadata.update(create_notes_metadata())
        self.refresh_table([])
        if self.table_notes.rowCount() == 0:
            self.add_notes()
        self.set_unmodified()
        self.mark_positions_on_map()

    def load_pacenotes_file(self):
        """Load pace notes file"""
        self.load_from_file(NOTESTYPE_PACE)

    def load_tracknotes_file(self):
        """Load track notes file"""
        self.load_from_file(NOTESTYPE_TRACK)

    def load_checkpoints_file(self):
        """Load checkpoints file"""
        self.load_from_file(NOTESTYPE_CHECKPOINT)

    def load_pacenotes_session(self):
        """Load pace notes file from session"""
        self.load_from_session(NOTESTYPE_PACE)

    def load_tracknotes_session(self):
        """Load track notes file from session"""
        self.load_from_session(NOTESTYPE_TRACK)

    def load_checkpoints_session(self):
        """Load checkpoints file from session"""
        self.load_from_session(NOTESTYPE_CHECKPOINT)

    def load_from_file(self, notes_type: str):
        """Load notes from file"""
        if not self.confirm_discard():
            return

        filters = notes_file_filters(notes_type)
        filename_full, file_filter = QFileDialog.getOpenFileName(
            self,
            self.tr("Open Notes"),
            dir=set_file_path(notes_type),
            filter=";;".join(filters),
        )
        if not filename_full:
            return

        filepath = os.path.dirname(filename_full) + "/"
        filename = os.path.basename(filename_full)
        # 文件对话框使用译名，解析器仍使用原始文件类型。
        self.load_notes_data(notes_type, filepath, filename, filters.get(file_filter, file_filter))

    def load_from_session(self, notes_type: str):
        """Load notes from session"""
        track_name = api.read.session.track_name()
        filepath = set_file_path(notes_type)
        extension = set_notes_extension(notes_type)
        filename = f"{track_name}{extension}"
        self.load_notes_data(notes_type, filepath, filename)

    def load_notes_data(self, notes_type: str, filepath: str, filename: str, file_filter: str = ""):
        """Load notes data"""
        notes_header = set_notes_header(notes_type)
        notes_parsed = load_notes_file(
            filepath=filepath,
            filename=filename,
            table_header=notes_header,
            parser=set_notes_parser(file_filter),
            notes_type=notes_type,
        )

        if notes_parsed is None:
            msg_text = self.tr("Cannot open selected file.<br><br>File not found or invalid.")
            QMessageBox.warning(self, self.tr("Error"), msg_text)
            return

        notes_sorted, meta_info = notes_parsed
        self.set_notes_type(notes_type)
        self.notes_metadata.update(meta_info)
        self.filename_entry.setText(filename)
        self.refresh_table(notes_sorted)
        self.set_unmodified()
        self.mark_positions_on_map()

    def refresh_table(self, notes_sorted: list[dict]):
        """Refresh notes table"""
        column_count = len(self.notes_header)
        self.table_notes.setRowCount(0)
        self.table_notes.setColumnCount(column_count)
        self.table_notes.setHorizontalHeaderLabels([header_label(name) for name in self.notes_header])
        if column_count > 1:
            if COLUMN_DISTANCE in self.notes_header:
                column_index = self.notes_header.index(COLUMN_DISTANCE)
                self.table_notes.horizontalHeader().setSectionResizeMode(column_index, QHeaderView.Fixed)
                self.table_notes.setColumnWidth(column_index, UIScaler.size(6))
        if COLUMN_TAGS in self.notes_header:
            column_index = self.notes_header.index(COLUMN_TAGS)
            self.table_notes.horizontalHeader().setSectionResizeMode(column_index, QHeaderView.Fixed)
            self.table_notes.setColumnWidth(column_index, UIScaler.size(3))

        self._verify_enabled = False
        for row_index, note_line in enumerate(notes_sorted):
            self.add_table_row(row_index, note_line)
        self._verify_enabled = True

    def add_table_row(self, row_index: int, note_data: dict = DATA.EMPTY_DICT):
        """Add new table row"""
        self.table_notes.insertRow(row_index)
        for column_index, fieldname in enumerate(self.notes_header):
            if fieldname == COLUMN_DISTANCE:
                value = note_data.get(fieldname, 0)
                item = FloatTableItem(round(value, self.decimals))
            elif fieldname == COLUMN_TAGS:
                value = note_data.get(fieldname, "")
                item = QTableWidgetItem(value)
                item.setFlags(Qt.NoItemFlags)
                item.setForeground(Qt.red)
            else:
                value = note_data.get(fieldname, "")
                item = QTableWidgetItem(value)
            self.table_notes.setItem(row_index, column_index, item)

    def open_replace_dialog(self):
        """Open replace dialog"""
        excludes = (COLUMN_DISTANCE, COLUMN_TAGS)
        selector = {header_label(name): index for index, name in enumerate(self.notes_header) if name not in excludes}
        _dialog = TableBatchReplace(self, selector, self.table_notes)
        _dialog.open()

    def open_metadata_dialog(self):
        """Open metadata dialog"""
        _dialog = MetaDataEditor(self, self.notes_metadata)
        _dialog.open()

    def open_offset_dialog(self):
        """Open offset dialog"""
        if self.column_selection_count(0) == 0:
            msg_text = self.tr("Select <b>one or more values</b> from <b>distance</b> column to apply offset.")
            QMessageBox.warning(self, self.tr("Error"), msg_text)
            return

        _dialog = BatchOffset(self, self.apply_batch_offset)
        _dialog.config(2, 0.1, -99999, 99999)
        _dialog.open()

    def apply_batch_offset(self, offset: float, is_scale_mode: bool):
        """Apply batch offset"""
        self._verify_enabled = False
        for item in self.table_notes.selectedItems():
            value = item.value()
            if is_scale_mode:
                value *= offset
            else:
                value += offset
            item.setValue(round(value, self.decimals))
        self._verify_enabled = True
        self.set_modified()
        self.mark_positions_on_map()

    def set_position_from_map(self):
        """Set position from map"""
        self.set_position(float(self.trackmap.map_seek_dist), self.tr("from map"))

    def set_position_from_tele(self):
        """Set position from telemetry"""
        self.set_position(api.read.lap.distance(), self.tr("from telemetry"))

    def set_position(self, position: float, source: str):
        """Set position to selected cell"""
        if self.column_selection_count(0) != 1:  # limit to one selected cell
            msg_text = self.tr("Select <b>one value</b> from <b>distance</b> column to set position.")
            QMessageBox.warning(self, self.tr("Error"), msg_text)
            return

        if not self.confirm_operation(message=self.tr(
            "Set position at <b>{position}</b> {source}?"
        ).format(position=position, source=source)):
            return

        pos_curr = round(position, self.decimals)
        row_index = self.table_notes.currentRow()
        self.table_notes.item(row_index, 0).setValue(pos_curr)
        self.mark_positions_on_map()
        self.highlight_position_on_map()
        self.table_notes.setCurrentCell(-1, -1)  # deselect to avoid mis-clicking

    def add_notes(self, checked=None, note_data: dict = DATA.EMPTY_DICT):
        """Add new notes entry"""
        row_index = self.table_notes.rowCount()
        if checked is None:
            self.add_table_row(row_index, note_data)
        else:
            self.add_table_row(row_index)
        self.table_notes.setCurrentCell(row_index, 0)

    def add_notes_from_map(self):
        """Add new notes entry at selected map position"""
        data = {COLUMN_DISTANCE: round(float(self.trackmap.map_seek_dist), self.decimals)}
        self.add_notes(note_data=data)
        self.mark_positions_on_map()

    def add_notes_from_tele(self):
        """Add new notes entry at current vehicle position"""
        data = {COLUMN_DISTANCE: round(api.read.lap.distance(), self.decimals)}
        self.add_notes(note_data=data)
        self.mark_positions_on_map()

    def insert_notes(self, row_offset: int = 0):
        """Insert new notes entry"""
        row_index = self.table_notes.currentRow() + row_offset
        self.add_table_row(row_index)
        self.table_notes.setCurrentCell(row_index, 0)

    def sort_notes(self):
        """Sort notes by distance in ascending order"""
        if self.table_notes.rowCount() > 1:
            self.table_notes.sortItems(0)
            self.set_modified()

    def delete_notes(self):
        """Delete notes entry"""
        selected_rows = {data.row() for data in self.table_notes.selectedIndexes()}
        if not selected_rows:
            QMessageBox.warning(self, self.tr("Error"), self.tr("No data selected."))
            return

        if not self.confirm_operation(message=self.tr("<b>Delete selected rows?</b>")):
            return

        for row_index in sorted(selected_rows, reverse=True):
            self.table_notes.removeRow(row_index)
        self.set_modified()
        self.mark_positions_on_map()

    def update_notes_temp(self, table_header: tuple[str, ...]):
        """Update temporary changes to notes temp"""
        temp = (
            {
                fieldname: self.parse_notes(
                    self.table_notes.item(row_index, column_index), column_index
                )
                for column_index, fieldname in enumerate(table_header)
            }
            for row_index in range(self.table_notes.rowCount())
        )
        return list(temp)

    def parse_notes(self, item, index: int):
        """Parse notes"""
        if index == 0:
            return round(item.value(), self.decimals)
        return item.text()

    def saving(self):
        """Save notes"""
        self.save_notes(self.notes_type)

    def save_notes(self, notes_type: str):
        """Save notes"""
        self.sort_notes()

        filename = self.filename_entry.text()
        if not filename:  # try find track name if file name was not set
            filename = self.get_track_name()

        filters = notes_file_filters(notes_type)
        filename_full, file_filter = QFileDialog.getSaveFileName(
            self,
            self.tr("Save Notes"),
            dir=set_file_path(notes_type, filename),
            filter=";;".join(filters),
        )
        if not filename_full:  # save canceled
            return

        file_filter = filters.get(file_filter, file_filter)
        output_header = set_notes_header_by_filter(file_filter)
        if not output_header:  # fallback to current header
            output_header = self.notes_header
        output_notes = self.update_notes_temp(output_header)

        if not output_notes:
            QMessageBox.warning(self, self.tr("Error"), self.tr("Nothing to save."))
            return

        filepath = os.path.dirname(filename_full) + "/"
        filename = os.path.basename(filename_full)
        save_notes_file(
            filepath=filepath,
            filename=filename,
            table_header=output_header,
            dataset=output_notes,
            metadata=self.notes_metadata,
            writer=set_notes_writer(file_filter),
        )
        self.filename_entry.setText(filename)
        self.set_unmodified()
        from .. import mctrl
        if self.notes_type == NOTESTYPE_CHECKPOINT:
            mctrl.reload("module_sectors")
        else:
            mctrl.reload("module_notes")
        msg_text = self.tr("Notes saved at:<br><b>{filename_full}</b>").format(filename_full=filename_full)
        QMessageBox.information(self, self.tr("Saved"), msg_text)

    def column_selection_count(self, column_index: int = 0) -> int:
        """Column selection count"""
        row_count = 0
        for data in self.table_notes.selectedIndexes():
            if data.column() == column_index:
                row_count += 1
            else:
                return 0
        return row_count

    def verify_input(self, row_index: int, column_index: int):
        """Verify input value"""
        if self._verify_enabled:
            self.set_modified()
            if column_index == 0:
                item = self.table_notes.item(row_index, column_index)
                item.validate()
                self.mark_positions_on_map()

    def set_context_menu(self):
        """Set context menu"""
        menu = QMenu()  # temp menu, no parent
        menu.addAction(self.tr("Highlight on Map")).setData("highlight")
        menu.addSeparator()
        if COLUMN_TAGS in self.notes_header:
            tag_menu = menu.addMenu(self.tr("Add Tag"))
            tag_menu.addAction(self.tr("Pit")).setData("pit")
            menu.addAction(self.tr("Clear Tag")).setData("clear_tag")
            menu.addSeparator()
        menu.addAction(self.tr("Set from Map")).setData("from_map")
        menu.addAction(self.tr("Set from Telemetry")).setData("from_telemetry")
        menu.addSeparator()
        menu.addAction(self.tr("Insert Row Above")).setData("insert_above")
        menu.addAction(self.tr("Insert Row Below")).setData("insert_below")
        menu.addAction(self.tr("Delete Rows")).setData("delete_rows")
        return menu

    def open_context_menu(self, position: QPoint):
        """Open context menu"""
        item = self.table_notes.itemAt(position)
        if not item or item.column() == 3:
            return

        position += QPoint(  # position correction from header
            self.table_notes.verticalHeader().width(),
            self.table_notes.horizontalHeader().height(),
        )
        menu = self.set_context_menu()
        selected_action = menu.exec_(
            self.table_notes.mapToGlobal(position))
        if not selected_action:
            return

        action = selected_action.data()
        if action == "highlight":
            self.mark_positions_on_map()
            self.highlight_position_on_map()
        elif action == "pit":
            self.add_tag(TAG_PITNOTES)
        elif action == "clear_tag":
            self.clear_tag()
        elif action == "from_map":
            self.set_position_from_map()
        elif action == "from_telemetry":
            self.set_position_from_tele()
        elif action == "insert_above":
            self.insert_notes(0)
        elif action == "insert_below":
            self.insert_notes(1)
        elif action == "delete_rows":
            self.delete_notes()

    def add_tag(self, tag_name: str):
        """Add tag"""
        column_index = 3
        row_indexes = {data.row() for data in self.table_notes.selectedIndexes()}
        for row_index in row_indexes:
            item = self.table_notes.item(row_index, column_index)
            text = item.text()
            if tag_name not in text:
                item.setText(text + tag_name)

    def clear_tag(self):
        """Remove all tags"""
        if self.confirm_operation(self.tr("Clear Tag"), self.tr("Clear all tags from selected notes?")):
            column_index = 3
            row_indexes = {data.row() for data in self.table_notes.selectedIndexes()}
            for row_index in row_indexes:
                item = self.table_notes.item(row_index, column_index)
                item.setText("")
                #item.setText(item.text().replace(tag_name, ""))

    def highlight_position_on_map(self):
        """Highlight selected position on map"""
        value = self.table_notes.item(self.table_notes.currentRow(), 0).value()
        self.trackmap.spinbox_pos_dist.setValue(value)
        self.trackmap.update_highlighted_coords()

    def mark_positions_on_map(self):
        """Mark all positions on map"""
        temp_coords = {
            self.table_notes.item(row_index, 0).value()
            for row_index in range(self.table_notes.rowCount())
        }
        self.trackmap.update_marked_coords(temp_coords)

    def get_track_name(self) -> str:
        """Get track name"""
        track_name = api.read.session.track_name()
        if not track_name:
            return self.trackmap.map_filename
        return track_name


class MetaDataEditor(BaseDialog):
    """Metadata editor"""

    def __init__(self, parent, metadata: dict):
        super().__init__(parent)
        self.setWindowTitle(self.tr("Metadata Info"))

        self.metadata = metadata
        self.option_metadata = {}

        # Label & Edit
        layout_option = QGridLayout()
        layout_option.setAlignment(Qt.AlignTop)

        for index, fieldname in enumerate(metadata):
            desc_label = QLabel(f"{header_label(fieldname.capitalize())}:")
            edit_entry = QLineEdit()
            edit_entry.setText(metadata[fieldname])
            layout_option.addWidget(desc_label, index, 0)
            layout_option.addWidget(edit_entry, index, 1)
            self.option_metadata[fieldname] = edit_entry

        # Button
        button_save = QPushButton(self.tr("Ok"))
        button_save.clicked.connect(self.saving)

        button_close = QPushButton(self.tr("Close"))
        button_close.clicked.connect(self.reject)

        layout_button = QHBoxLayout()
        layout_button.addStretch(1)
        layout_button.addWidget(button_save)
        layout_button.addWidget(button_close)

        # Set layout
        layout_main = QVBoxLayout()
        layout_main.addLayout(layout_option)
        layout_main.addLayout(layout_button)
        self.setLayout(layout_main)
        self.setMinimumWidth(UIScaler.size(38))
        self.setFixedHeight(self.sizeHint().height())

    def saving(self):
        """Save metadata"""
        self.metadata.update({key:edit.text() for key, edit in self.option_metadata.items()})
        self.accept()
