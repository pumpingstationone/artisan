#
# ABOUT
# Label pdf generation for Artisan
#
# COPYRIGHT (C) 2026 Natalie Moore
#
# LICENSE
# This program or module is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# MAINTAINER
# Natalie Moore, 2026
#
# AUTHOR
# Natalie Moore, 2026

import logging
import os
import platform
from pathlib import Path
from typing import Final

from blabel import LabelWriter

from typing import override, TYPE_CHECKING
if TYPE_CHECKING:
    from artisanlib.main import ApplicationWindow # noqa: F401 # pylint: disable=unused-import
    from PyQt6.QtWidgets import QWidget # pylint: disable=unused-import
    from PyQt6.QtGui import QCloseEvent # pylint: disable=unused-import

from PyQt6.QtCore import Qt
from PyQt6.QtCore import pyqtSlot, QSettings
from PyQt6.QtGui import QPalette, QColor
from PyQt6.QtWidgets import (QLabel, QGridLayout, QComboBox, QHBoxLayout, QVBoxLayout, QDialogButtonBox)

from artisanlib.util import getResourcePath
from artisanlib.dialogs import ArtisanDialog
from artisanlib.styles import artisan_dialog_button_style

_log: Final[logging.Logger] = logging.getLogger(__name__)

URLBASEPATH = "http://roast.pumpingstationone.org/api/roasts/"

class printDlg(ArtisanDialog):
    def __init__(self, parent:'QWidget', aw:'ApplicationWindow') -> None:
        super().__init__(parent, aw)
        self.aw = aw
        self.setModal(True)
        self.setWindowTitle("Print Label")

        # Get all available labels
        label_path = Path(os.path.join(getResourcePath(),'Labels'))
        self.label_names = files = [f.name for f in label_path.iterdir() if f.is_dir()]

        settings = QSettings()

        palette = self.palette()
        accent_color = palette.color(QPalette.ColorRole.Accent)
        if not accent_color.isValid() or platform.system() != 'darwin':
            accent_color = QColor('#3979ae')  # Fallback artisan button blue if OS provides none (and on Windows/Linux)
        # Generate math-driven lighting variants for the accent button
        accent_name = accent_color.name()
        accent_hover = accent_color.lighter(115).name() if self.aw.app.darkmode else accent_color.darker(115).name()
        accent_pressed = accent_color.darker(110).name() if self.aw.app.darkmode else accent_color.darker(125).name()

        self.dialogbuttons = QDialogButtonBox(Qt.Orientation.Horizontal)
        self.dialogbuttons.setStyleSheet(artisan_dialog_button_style(
                self.aw.app.darkmode,
                accent_name,
                accent_hover,
                accent_pressed))

        self.selectLabel = QLabel("Label Template")

        self.labelTypesComboBox = QComboBox()
        for label in self.label_names:
            self.labelTypesComboBox.addItems([label])
        
        topLayout = QGridLayout()
        topLayout.addWidget(self.selectLabel,0,0)
        topLayout.addWidget(self.labelTypesComboBox,0,1)

        self.printButton = self.dialogbuttons.addButton(
            "Print",
            QDialogButtonBox.ButtonRole.ActionRole
        )

        self.pdfButton = self.dialogbuttons.addButton(
            "Save PDF",
            QDialogButtonBox.ButtonRole.ActionRole
        )

        if (self.printButton is not None):
            self.printButton.clicked.connect(self.onPrintButtonClicked)

        if (self.pdfButton is not None):
            self.pdfButton.clicked.connect(self.onPdfButtonClicked)

        buttonLayout = QHBoxLayout()
        buttonLayout.addStretch()
        buttonLayout.addWidget(self.dialogbuttons)

        #main
        mainlayout = QVBoxLayout()
        mainlayout.addLayout(topLayout)
        mainlayout.addLayout(buttonLayout)
        self.setLayout(mainlayout)
        self.setFixedHeight(self.sizeHint().height())

    def writeLabels(self) -> None:
        sel_idx = self.labelTypesComboBox.currentIndex()
        selectedLabel = self.label_names[sel_idx]
        writer = ArtisanLabelWriter(self.aw, selectedLabel)
        writer.generate_label(self)

    @pyqtSlot()
    def onPrintButtonClicked(self) -> None:
        self.writeLabels()
        raise Exception("Printing doesn't work yet doofus")
        self.accept()

    @pyqtSlot()
    def onPdfButtonClicked(self) -> None:
        self.writeLabels()
        self.accept()


class ArtisanLabelWriter():
    def __init__(self, aw:'ApplicationWindow', template_name: str):
        self.basedir = os.path.join(getResourcePath(), "Labels", template_name)
        self.aw = aw

    def generate_label(self, propertiesDialog):
        label_writer = LabelWriter(
            os.path.join(self.basedir, "item_template.html"),
            default_stylesheets=(os.path.join(self.basedir, "style.css"),)
        )
        # Get weight, compute loss, and make a string
        in_wt, out_wt, units = self.aw.qmc.weight
        diff_pct = ((out_wt - in_wt) / in_wt) * 100.0
        weight_str = f"{out_wt}{units} ({diff_pct:.1f}%)"

        roast_uuid = self.aw.qmc.roastUUID        

        theDict = dict(
            url=f"{URLBASEPATH}{roast_uuid}",
            name=self.aw.qmc.title,
            beans=self.aw.qmc.beans,
            weight=weight_str,
            roastDate=self.aw.qmc.roastdate.date().toString(),
        )
        records = []
        # Make two pages because I'm nice
        records.append(theDict)
        records.append(theDict)

        outFile = os.path.join(self.aw.qmc.autosavepath, "roast_label.pdf")
        label_writer.write_labels(records, target=outFile)
