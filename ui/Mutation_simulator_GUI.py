

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QProgressBar, QPushButton, QSizePolicy, QSlider,
    QSpinBox, QTextEdit, QVBoxLayout, QWidget)

class Ui_CovSimulatorGUI(object):
    def setupUi(self, CovSimulatorGUI):
        if not CovSimulatorGUI.objectName():
            CovSimulatorGUI.setObjectName(u"CovSimulatorGUI")
        CovSimulatorGUI.resize(1148, 744)
        CovSimulatorGUI.setStyleSheet(u"QWidget{background-color: #E9F0F4; color: black;}\n"
"     QPushButton {\n"
"                background-color: #1D83D5;\n"
"                color: white;\n"
"                font-weight: bold;\n"
"                border: 1px solid #4183BC;\n"
"                border-radius: 1px;\n"
"            }\n"
"            QPushButton:hover {\n"
"                background-color: #306999;\n"
"            }")
        self.simulationModeLabel = QLabel(CovSimulatorGUI)
        self.simulationModeLabel.setObjectName(u"simulationModeLabel")
        self.simulationModeLabel.setGeometry(QRect(10, 9, 120, 28))
        self.simulationModeCombo = QComboBox(CovSimulatorGUI)
        self.simulationModeCombo.addItem("")
        self.simulationModeCombo.addItem("")
        self.simulationModeCombo.setObjectName(u"simulationModeCombo")
        self.simulationModeCombo.setGeometry(QRect(134, 9, 446, 28))
        self.simulationModeCombo.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.simulationModeCombo.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.loadInputBtn = QPushButton(CovSimulatorGUI)
        self.loadInputBtn.setObjectName(u"loadInputBtn")
        self.loadInputBtn.setGeometry(QRect(9, 43, 571, 31))
        self.loadInputBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.loadSingleInputBtn = QPushButton(CovSimulatorGUI)
        self.loadSingleInputBtn.setObjectName(u"loadSingleInputBtn")
        self.loadSingleInputBtn.setGeometry(QRect(9, 43, 281, 31))
        self.loadSingleInputBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.loadSingleTargetBtn = QPushButton(CovSimulatorGUI)
        self.loadSingleTargetBtn.setObjectName(u"loadSingleTargetBtn")
        self.loadSingleTargetBtn.setGeometry(QRect(299, 43, 281, 31))
        self.loadSingleTargetBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.chooseOutputFolderBtn = QPushButton(CovSimulatorGUI)
        self.chooseOutputFolderBtn.setObjectName(u"chooseOutputFolderBtn")
        self.chooseOutputFolderBtn.setGeometry(QRect(10, 570, 571, 31))
        self.chooseOutputFolderBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.startBtn = QPushButton(CovSimulatorGUI)
        self.startBtn.setObjectName(u"startBtn")
        self.startBtn.setGeometry(QRect(10, 650, 571, 71))
        self.startBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.startBtn.setStyleSheet(u" QPushButton {\n"
"                background-color: #0D47A1;\n"
"                color: white;\n"
"                font-weight: bold;\n"
"                border: 1px solid #4183BC;\n"
"                border-radius: 6px;\n"
"            }")
        self.progressBar = QProgressBar(CovSimulatorGUI)
        self.progressBar.setObjectName(u"progressBar")
        self.progressBar.setGeometry(QRect(610, 20, 511, 16))
        self.progressBar.setStyleSheet(u"QProgressBar {\n"
"    border: 1px solid #00CC66;\n"
"    border-radius: 0px;\n"
"    background-color: #E9F0F4;\n"
"    text-align: center;\n"
"    font: bold 12px;\n"
"    color: #006400; /* text: dark green */\n"
"}\n"
"\n"
"QProgressBar::chunk {\n"
"    background: qlineargradient(\n"
"        x1: 0, y1: 0, x2: 1, y2: 0,\n"
"        stop: 0 #00FF7F,\n"
"        stop: 1 #00CC66\n"
"    );\n"
"    border-radius: 0px;\n"
"    margin: 0px;\n"
"}\n"
"")
        self.progressBar.setValue(0)
        self.njTreeView = QLabel(CovSimulatorGUI)
        self.njTreeView.setObjectName(u"njTreeView")
        self.njTreeView.setGeometry(QRect(610, 50, 511, 430))
        self.njTreeView.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.njTreeView.setStyleSheet(u"QLabel{background-color: white; color: #777777; border: 1px solid #CCCCCC;}")
        self.njCycleSlider = QSlider(CovSimulatorGUI)
        self.njCycleSlider.setObjectName(u"njCycleSlider")
        self.njCycleSlider.setGeometry(QRect(610, 488, 391, 24))
        self.njCycleSlider.setOrientation(Qt.Orientation.Horizontal)
        self.njCycleSlider.setMinimum(0)
        self.njCycleSlider.setMaximum(0)
        self.njCycleLabel = QLabel(CovSimulatorGUI)
        self.njCycleLabel.setObjectName(u"njCycleLabel")
        self.njCycleLabel.setGeometry(QRect(1011, 488, 110, 24))
        self.njTreeStyleCombo = QComboBox(CovSimulatorGUI)
        self.njTreeStyleCombo.addItem(u"")
        self.njTreeStyleCombo.addItem(u"")
        self.njTreeStyleCombo.setObjectName(u"njTreeStyleCombo")
        self.njTreeStyleCombo.setGeometry(QRect(610, 518, 200, 26))
        self.openTreeFolderBtn = QPushButton(CovSimulatorGUI)
        self.openTreeFolderBtn.setObjectName(u"openTreeFolderBtn")
        self.openTreeFolderBtn.setGeometry(QRect(610, 518, 511, 26))
        self.logOutput = QTextEdit(CovSimulatorGUI)
        self.logOutput.setObjectName(u"logOutput")
        self.logOutput.setGeometry(QRect(610, 552, 511, 180))
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.logOutput.sizePolicy().hasHeightForWidth())
        self.logOutput.setSizePolicy(sizePolicy)
        self.logOutput.setStyleSheet(u"QWidget{background-color: white; color: black;}\n"
"QScrollBar:vertical {\n"
"        background: transparent;\n"
"        width: 6px;\n"
"        margin: 2px 0 2px 0;\n"
"    }\n"
"\n"
"QScrollBar::handle:vertical {\n"
"        background: #1D83D5;\n"
"        border-radius: 3px;\n"
"        min-height: 20px;\n"
"    }\n"
"\n"
"QScrollBar::add-line:vertical,\n"
"QScrollBar::sub-line:vertical {\n"
"        height: 0px;\n"
"        background: none;\n"
"    }\n"
"\n"
"QScrollBar::add-page:vertical,\n"
"QScrollBar::sub-page:vertical {\n"
"        background: none;\n"
"    }\n"
"\n"
"QScrollBar:horizontal {\n"
"    background: transparent;\n"
"    height: 6px;\n"
"    margin: 0 2px 0 2px;\n"
"}\n"
"\n"
"QScrollBar::handle:horizontal {\n"
"    background: #1D83D5;\n"
"    border-radius: 3px;\n"
"    min-width: 20px;\n"
"}\n"
"\n"
"QScrollBar::add-line:horizontal,\n"
"QScrollBar::sub-line:horizontal {\n"
"    width: 0px;\n"
"    background: none;\n"
"}\n"
"\n"
"QScrollBar::add-page:horizontal,\n"
"QScrollBar::sub-p"
                        "age:horizontal {\n"
"    background: none;\n"
"}")
        self.logOutput.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.logOutput.setReadOnly(True)
        self.outputFolderLabel = QLineEdit(CovSimulatorGUI)
        self.outputFolderLabel.setObjectName(u"outputFolderLabel")
        self.outputFolderLabel.setGeometry(QRect(10, 603, 571, 22))
        self.outputFolderLabel.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.outputFolderLabel.setReadOnly(True)
        self.frame = QFrame(CovSimulatorGUI)
        self.frame.setObjectName(u"frame")
        self.frame.setGeometry(QRect(30, 232, 531, 309))
        self.frame.setStyleSheet(u"QFrame {\n"
"    background-color: white;\n"
"                border: 1px solid #ccc;}\n"
"QLabel {    background-color: white;                border: 0px solid}\n"
"\n"
"")
        self.frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout = QVBoxLayout(self.frame)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.mutationLayout = QHBoxLayout()
        self.mutationLayout.setObjectName(u"mutationLayout")
        self.mutationLabel = QLabel(self.frame)
        self.mutationLabel.setObjectName(u"mutationLabel")
        self.mutationLabel.setStyleSheet(u"QWidget{background-color: white; color: black;}")

        self.mutationLayout.addWidget(self.mutationLabel)

        self.mutationRate = QDoubleSpinBox(self.frame)
        self.mutationRate.setObjectName(u"mutationRate")
        sizePolicy.setHeightForWidth(self.mutationRate.sizePolicy().hasHeightForWidth())
        self.mutationRate.setSizePolicy(sizePolicy)
        self.mutationRate.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.mutationRate.setDecimals(10)
        self.mutationRate.setValue(0.000001000000000)

        self.mutationLayout.addWidget(self.mutationRate)

        self.verticalLayout_2 = QVBoxLayout()
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.mutationLabel_2 = QLabel(self.frame)
        self.mutationLabel_2.setObjectName(u"mutationLabel_2")
        font = QFont()
        font.setPointSize(8)
        self.mutationLabel_2.setFont(font)
        self.mutationLabel_2.setStyleSheet(u"QWidget{background-color: white; color: black;}")

        self.verticalLayout_2.addWidget(self.mutationLabel_2)

        self.label_2 = QLabel(self.frame)
        self.label_2.setObjectName(u"label_2")
        self.label_2.setFont(font)

        self.verticalLayout_2.addWidget(self.label_2)


        self.mutationLayout.addLayout(self.verticalLayout_2)


        self.verticalLayout.addLayout(self.mutationLayout)

        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.subIndelLabel = QLabel(self.frame)
        self.subIndelLabel.setObjectName(u"subIndelLabel")
        self.subIndelLabel.setStyleSheet(u"QWidget{background-color: white; color: black;}")

        self.horizontalLayout_2.addWidget(self.subIndelLabel)

        self.subRatio = QDoubleSpinBox(self.frame)
        self.subRatio.setObjectName(u"subRatio")
        sizePolicy.setHeightForWidth(self.subRatio.sizePolicy().hasHeightForWidth())
        self.subRatio.setSizePolicy(sizePolicy)
        self.subRatio.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.subRatio.setDecimals(2)
        self.subRatio.setMinimum(1.000000000000000)
        self.subRatio.setValue(24.000000000000000)

        self.horizontalLayout_2.addWidget(self.subRatio)

        self.indelRatio = QDoubleSpinBox(self.frame)
        self.indelRatio.setObjectName(u"indelRatio")
        sizePolicy.setHeightForWidth(self.indelRatio.sizePolicy().hasHeightForWidth())
        self.indelRatio.setSizePolicy(sizePolicy)
        self.indelRatio.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.indelRatio.setMinimum(0.000000000000000)
        self.indelRatio.setValue(1.000000000000000)

        self.horizontalLayout_2.addWidget(self.indelRatio)


        self.verticalLayout.addLayout(self.horizontalLayout_2)

        self.horizontalLayout_3 = QHBoxLayout()
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.tranTransvLabel = QLabel(self.frame)
        self.tranTransvLabel.setObjectName(u"tranTransvLabel")
        self.tranTransvLabel.setStyleSheet(u"QWidget{background-color: white; color: black;}")

        self.horizontalLayout_3.addWidget(self.tranTransvLabel)

        self.tranRatio = QDoubleSpinBox(self.frame)
        self.tranRatio.setObjectName(u"tranRatio")
        sizePolicy.setHeightForWidth(self.tranRatio.sizePolicy().hasHeightForWidth())
        self.tranRatio.setSizePolicy(sizePolicy)
        self.tranRatio.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.tranRatio.setValue(2.000000000000000)

        self.horizontalLayout_3.addWidget(self.tranRatio)

        self.transvRatio = QDoubleSpinBox(self.frame)
        self.transvRatio.setObjectName(u"transvRatio")
        sizePolicy.setHeightForWidth(self.transvRatio.sizePolicy().hasHeightForWidth())
        self.transvRatio.setSizePolicy(sizePolicy)
        self.transvRatio.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.transvRatio.setValue(1.000000000000000)

        self.horizontalLayout_3.addWidget(self.transvRatio)


        self.verticalLayout.addLayout(self.horizontalLayout_3)

        self.horizontalLayout_4 = QHBoxLayout()
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.cyclesLabel = QLabel(self.frame)
        self.cyclesLabel.setObjectName(u"cyclesLabel")
        self.cyclesLabel.setStyleSheet(u"QWidget{background-color: white; color: black;}")

        self.horizontalLayout_4.addWidget(self.cyclesLabel)

        self.cyclesSpinBox = QSpinBox(self.frame)
        self.cyclesSpinBox.setObjectName(u"cyclesSpinBox")
        sizePolicy.setHeightForWidth(self.cyclesSpinBox.sizePolicy().hasHeightForWidth())
        self.cyclesSpinBox.setSizePolicy(sizePolicy)
        self.cyclesSpinBox.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.cyclesSpinBox.setMinimum(1)
        self.cyclesSpinBox.setMaximum(99999999)
        self.cyclesSpinBox.setValue(1000)

        self.horizontalLayout_4.addWidget(self.cyclesSpinBox)


        self.verticalLayout.addLayout(self.horizontalLayout_4)

        self.horizontalLayout_5 = QHBoxLayout()
        self.horizontalLayout_5.setObjectName(u"horizontalLayout_5")
        self.replicationsLabel = QLabel(self.frame)
        self.replicationsLabel.setObjectName(u"replicationsLabel")
        self.replicationsLabel.setStyleSheet(u"QWidget{background-color: white; color: black;}")

        self.horizontalLayout_5.addWidget(self.replicationsLabel)

        self.replicationsSpinBox = QSpinBox(self.frame)
        self.replicationsSpinBox.setObjectName(u"replicationsSpinBox")
        sizePolicy.setHeightForWidth(self.replicationsSpinBox.sizePolicy().hasHeightForWidth())
        self.replicationsSpinBox.setSizePolicy(sizePolicy)
        self.replicationsSpinBox.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.replicationsSpinBox.setMinimum(1)
        self.replicationsSpinBox.setMaximum(999999999)
        self.replicationsSpinBox.setValue(10000)

        self.horizontalLayout_5.addWidget(self.replicationsSpinBox)


        self.verticalLayout.addLayout(self.horizontalLayout_5)

        self.horizontalLayout_6 = QHBoxLayout()
        self.horizontalLayout_6.setObjectName(u"horizontalLayout_6")
        self.topKLabel = QLabel(self.frame)
        self.topKLabel.setObjectName(u"topKLabel")
        self.topKLabel.setStyleSheet(u"QWidget{background-color: white; color: black;}")

        self.horizontalLayout_6.addWidget(self.topKLabel)

        self.topKSpinBox = QSpinBox(self.frame)
        self.topKSpinBox.setObjectName(u"topKSpinBox")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Preferred)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.topKSpinBox.sizePolicy().hasHeightForWidth())
        self.topKSpinBox.setSizePolicy(sizePolicy1)
        self.topKSpinBox.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.topKSpinBox.setMinimum(1)
        self.topKSpinBox.setMaximum(999)
        self.topKSpinBox.setValue(10)

        self.horizontalLayout_6.addWidget(self.topKSpinBox)


        self.verticalLayout.addLayout(self.horizontalLayout_6)

        self.horizontalLayout_cases = QHBoxLayout()
        self.horizontalLayout_cases.setObjectName(u"horizontalLayout_cases")
        self.concurrentCasesLabel = QLabel(self.frame)
        self.concurrentCasesLabel.setObjectName(u"concurrentCasesLabel")
        self.concurrentCasesLabel.setStyleSheet(u"QWidget{background-color: white; color: black;}")

        self.horizontalLayout_cases.addWidget(self.concurrentCasesLabel)

        self.concurrentCasesSpinBox = QSpinBox(self.frame)
        self.concurrentCasesSpinBox.setObjectName(u"concurrentCasesSpinBox")
        sizePolicy1.setHeightForWidth(self.concurrentCasesSpinBox.sizePolicy().hasHeightForWidth())
        self.concurrentCasesSpinBox.setSizePolicy(sizePolicy1)
        self.concurrentCasesSpinBox.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.concurrentCasesSpinBox.setMinimum(1)
        self.concurrentCasesSpinBox.setMaximum(16)
        self.concurrentCasesSpinBox.setValue(2)

        self.horizontalLayout_cases.addWidget(self.concurrentCasesSpinBox)


        self.verticalLayout.addLayout(self.horizontalLayout_cases)

        self.buildNjTreeCheckBox = QCheckBox(self.frame)
        self.buildNjTreeCheckBox.setObjectName(u"buildNjTreeCheckBox")
        self.buildNjTreeCheckBox.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.buildNjTreeCheckBox.setStyleSheet(u"QWidget{background-color: white; color: black;}")
        self.buildNjTreeCheckBox.setChecked(True)

        self.verticalLayout.addWidget(self.buildNjTreeCheckBox)

        self.label = QLabel(CovSimulatorGUI)
        self.label.setObjectName(u"label")
        self.label.setGeometry(QRect(30, 200, 531, 31))
        self.label.setStyleSheet(u"QLabel{background-color: #B7BBBC;\n"
"         color: white; font-weight: bold;}")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.CancelBtn = QPushButton(CovSimulatorGUI)
        self.CancelBtn.setObjectName(u"CancelBtn")
        self.CancelBtn.setGeometry(QRect(10, 650, 571, 71))
        self.CancelBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.CancelBtn.setStyleSheet(u"     QPushButton {\n"
"                background-color: red;\n"
"                color: white;\n"
"                font-weight: bold;\n"
"                border: 1px solid red;\n"
"                border-radius: 6px;\n"
"            }\n"
"            QPushButton:hover {\n"
"                background-color: #B71C1C;\n"
"            }")
        self.inputfilesList = QListWidget(CovSimulatorGUI)
        self.inputfilesList.setObjectName(u"inputfilesList")
        self.inputfilesList.setGeometry(QRect(10, 78, 571, 95))
        self.inputfilesList.setStyleSheet(u"QListWidget{background:white; color:black}\n"
"QScrollBar:vertical {\n"
"        background: transparent;\n"
"        width: 6px;\n"
"        margin: 2px 0 2px 0;\n"
"    }\n"
"\n"
"QScrollBar::handle:vertical {\n"
"        background: #1D83D5;\n"
"        border-radius: 3px;\n"
"        min-height: 20px;\n"
"    }\n"
"\n"
"QScrollBar::add-line:vertical,\n"
"QScrollBar::sub-line:vertical {\n"
"        height: 0px;\n"
"        background: none;\n"
"    }\n"
"\n"
"QScrollBar::add-page:vertical,\n"
"QScrollBar::sub-page:vertical {\n"
"        background: none;\n"
"    }\n"
"\n"
"QScrollBar:horizontal {\n"
"    background: transparent;\n"
"    height: 6px;\n"
"    margin: 0 2px 0 2px;\n"
"}\n"
"\n"
"QScrollBar::handle:horizontal {\n"
"    background: #1D83D5;\n"
"    border-radius: 3px;\n"
"    min-width: 20px;\n"
"}\n"
"\n"
"QScrollBar::add-line:horizontal,\n"
"QScrollBar::sub-line:horizontal {\n"
"    width: 0px;\n"
"    background: none;\n"
"}\n"
"\n"
"QScrollBar::add-page:horizontal,\n"
"QScrollBar::sub-page:h"
                        "orizontal {\n"
"    background: none;\n"
"}")
        self.inputfilesLabel = QLabel(CovSimulatorGUI)
        self.inputfilesLabel.setObjectName(u"inputfilesLabel")
        self.inputfilesLabel.setGeometry(QRect(441, 177, 139, 20))
        self.frame.raise_()
        self.loadInputBtn.raise_()
        self.chooseOutputFolderBtn.raise_()
        self.startBtn.raise_()
        self.progressBar.raise_()
        self.logOutput.raise_()
        self.outputFolderLabel.raise_()
        self.label.raise_()
        self.CancelBtn.raise_()
        self.inputfilesList.raise_()
        self.inputfilesLabel.raise_()

        self.retranslateUi(CovSimulatorGUI)

        QMetaObject.connectSlotsByName(CovSimulatorGUI)

    def retranslateUi(self, CovSimulatorGUI):
        CovSimulatorGUI.setWindowTitle(QCoreApplication.translate("CovSimulatorGUI", u"Mutation Simulator", None))
        self.simulationModeLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Simulation Mode:", None))
        self.simulationModeCombo.setItemText(0, QCoreApplication.translate("CovSimulatorGUI", u"Input \u2192 Target (single pair)", None))
        self.simulationModeCombo.setItemText(1, QCoreApplication.translate("CovSimulatorGUI", u"Pairwise - both directions (A\u2192B, B\u2192A)", None))
        self.loadInputBtn.setText(QCoreApplication.translate("CovSimulatorGUI", u"Load FASTA files", None))
        self.loadSingleInputBtn.setText(QCoreApplication.translate("CovSimulatorGUI", u"Load Input FASTA", None))
        self.loadSingleTargetBtn.setText(QCoreApplication.translate("CovSimulatorGUI", u"Load Target FASTA", None))
        self.chooseOutputFolderBtn.setText(QCoreApplication.translate("CovSimulatorGUI", u"Choose Output Folder", None))
        self.startBtn.setText(QCoreApplication.translate("CovSimulatorGUI", u"Run Simulation", None))
        self.outputFolderLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"No output folder selected", None))
        self.njTreeView.setText(QCoreApplication.translate("CovSimulatorGUI", u"The NJ tree appears here when the run finishes.", None))
        self.njCycleLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Cycle -", None))
        self.njTreeStyleCombo.setItemText(0, QCoreApplication.translate("CovSimulatorGUI", u"Unrooted", None))
        self.njTreeStyleCombo.setItemText(1, QCoreApplication.translate("CovSimulatorGUI", u"Rooted (midpoint)", None))
        self.openTreeFolderBtn.setText(QCoreApplication.translate("CovSimulatorGUI", u"Open NJ tree folder", None))
        self.mutationLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Total Mutation Rate =", None))
        self.mutationLabel_2.setText(QCoreApplication.translate("CovSimulatorGUI", u"ex) 0.00000376 or 3.76e-6", None))
        self.label_2.setText(QCoreApplication.translate("CovSimulatorGUI", u"     0.01 = 1%", None))
        self.subIndelLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Substitution : INDEL Ratio =    ", None))
        self.tranTransvLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Transition : Transversion Ratio =", None))
        self.cyclesLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Number of Cycles:                 ", None))
        self.replicationsLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Replications per Cycle:            ", None))
        self.topKLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Top-N Sequences to select each cycle:", None))
        self.concurrentCasesLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Cases running at the same time:", None))
        self.buildNjTreeCheckBox.setText(QCoreApplication.translate("CovSimulatorGUI", u"Build NJ tree after simulation", None))
        self.label.setText(QCoreApplication.translate("CovSimulatorGUI", u"User setting", None))
        self.CancelBtn.setText(QCoreApplication.translate("CovSimulatorGUI", u"Cancel", None))
        self.inputfilesLabel.setText(QCoreApplication.translate("CovSimulatorGUI", u"Input files : 0", None))

