# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'bismuth_gui_running_v2.ui'
#
# Created by: PyQt5 UI code generator 5.14.1
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1731, 1078)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(MainWindow.sizePolicy().hasHeightForWidth())
        MainWindow.setSizePolicy(sizePolicy)
        MainWindow.setMinimumSize(QtCore.QSize(40, 40))
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        self.gridLayout = QtWidgets.QGridLayout(self.centralwidget)
        self.gridLayout.setObjectName("gridLayout")
        self.spincoat_progress = MplCanvas(self.centralwidget)
        self.spincoat_progress.setMinimumSize(QtCore.QSize(800, 400))
        self.spincoat_progress.setObjectName("spincoat_progress")
        self.gridLayout.addWidget(self.spincoat_progress, 2, 0, 1, 1)
        self.formLayout = QtWidgets.QFormLayout()
        self.formLayout.setObjectName("formLayout")
        self.campaign_name_label = QtWidgets.QLabel(self.centralwidget)
        self.campaign_name_label.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.campaign_name_label.setObjectName("campaign_name_label")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.LabelRole, self.campaign_name_label)
        self.campaign_name = QtWidgets.QLabel(self.centralwidget)
        self.campaign_name.setText("")
        self.campaign_name.setObjectName("campaign_name")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.FieldRole, self.campaign_name)
        self.description_label = QtWidgets.QLabel(self.centralwidget)
        self.description_label.setObjectName("description_label")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.LabelRole, self.description_label)
        self.description = QtWidgets.QLabel(self.centralwidget)
        self.description.setText("")
        self.description.setObjectName("description")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.FieldRole, self.description)
        self.owner_label = QtWidgets.QLabel(self.centralwidget)
        self.owner_label.setObjectName("owner_label")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.LabelRole, self.owner_label)
        self.owner = QtWidgets.QLabel(self.centralwidget)
        self.owner.setText("")
        self.owner.setObjectName("owner")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.FieldRole, self.owner)
        self.horizontalLayout = QtWidgets.QHBoxLayout()
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.sample_results = QtWidgets.QTableWidget(self.centralwidget)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.sample_results.sizePolicy().hasHeightForWidth())
        self.sample_results.setSizePolicy(sizePolicy)
        self.sample_results.setMinimumSize(QtCore.QSize(1000, 550))
        self.sample_results.setObjectName("sample_results")
        self.sample_results.setColumnCount(0)
        self.sample_results.setRowCount(0)
        self.horizontalLayout.addWidget(self.sample_results)
        self.config_tree = ViewTree(self.centralwidget)
        self.config_tree.setObjectName("config_tree")
        self.config_tree.header().setVisible(True)
        self.horizontalLayout.addWidget(self.config_tree)
        self.formLayout.setLayout(3, QtWidgets.QFormLayout.SpanningRole, self.horizontalLayout)
        self.gridLayout.addLayout(self.formLayout, 0, 0, 1, 1)
        self.verticalLayout = QtWidgets.QVBoxLayout()
        self.verticalLayout.setObjectName("verticalLayout")
        self.ada_logo = QtWidgets.QLabel(self.centralwidget)
        self.ada_logo.setText("")
        self.ada_logo.setObjectName("ada_logo")
        self.verticalLayout.addWidget(self.ada_logo, 0, QtCore.Qt.AlignTop)
        self.actions_groupbox = QtWidgets.QGroupBox(self.centralwidget)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.actions_groupbox.sizePolicy().hasHeightForWidth())
        self.actions_groupbox.setSizePolicy(sizePolicy)
        self.actions_groupbox.setObjectName("actions_groupbox")
        self.verticalLayout_2 = QtWidgets.QVBoxLayout(self.actions_groupbox)
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        self.verticalLayout.addWidget(self.actions_groupbox, 0, QtCore.Qt.AlignTop)
        self.pause_button = QtWidgets.QPushButton(self.centralwidget)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.pause_button.sizePolicy().hasHeightForWidth())
        self.pause_button.setSizePolicy(sizePolicy)
        self.pause_button.setMinimumSize(QtCore.QSize(200, 200))
        font = QtGui.QFont()
        font.setPointSize(24)
        font.setBold(False)
        font.setWeight(50)
        self.pause_button.setFont(font)
        self.pause_button.setStyleSheet("QPushButton {\n"
"    color: #fff;\n"
"    border: 2px solid #555;\n"
"    border-radius: 100px;\n"
"    border-style: outset;\n"
"    background: qradialgradient(\n"
"        cx: 0.3, cy: -0.4, fx: 0.3, fy: -0.4,\n"
"        radius: 1.35, stop: 0 #fff, stop: 1 #800\n"
"        );\n"
"    padding: 5px;\n"
"    }\n"
"\n"
"QPushButton:hover {\n"
"    background: qradialgradient(\n"
"        cx: 0.3, cy: -0.4, fx: 0.3, fy: -0.4,\n"
"        radius: 1.35, stop: 0 #fff, stop: 1 #b00\n"
"        );\n"
"    }\n"
"\n"
"QPushButton:pressed {\n"
"    border-style: inset;\n"
"    background: qradialgradient(\n"
"        cx: 0.4, cy: -0.1, fx: 0.4, fy: -0.1,\n"
"        radius: 1.35, stop: 0 #fff, stop: 1 #d00\n"
"        );\n"
"    }")
        self.pause_button.setAutoExclusive(False)
        self.pause_button.setFlat(False)
        self.pause_button.setObjectName("pause_button")
        self.verticalLayout.addWidget(self.pause_button, 0, QtCore.Qt.AlignHCenter)
        self.gridLayout.addLayout(self.verticalLayout, 0, 1, 3, 1)
        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QtWidgets.QMenuBar(MainWindow)
        self.menubar.setGeometry(QtCore.QRect(0, 0, 1731, 21))
        self.menubar.setObjectName("menubar")
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QtWidgets.QStatusBar(MainWindow)
        self.statusbar.setObjectName("statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.retranslateUi(MainWindow)
        QtCore.QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self, MainWindow):
        _translate = QtCore.QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "MainWindow"))
        self.campaign_name_label.setText(_translate("MainWindow", "Campaign Name:"))
        self.description_label.setText(_translate("MainWindow", "Description:"))
        self.owner_label.setText(_translate("MainWindow", "Owner:"))
        self.config_tree.headerItem().setText(0, _translate("MainWindow", "Configuration"))
        self.actions_groupbox.setTitle(_translate("MainWindow", "Current action"))
        self.pause_button.setText(_translate("MainWindow", "PAUSE"))
from ada_tools.ada_gui.promotions.bismuth_running_promotions import MplCanvas
from ada_tools.ada_gui.promotions.user_config_promotions import ViewTree


if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    MainWindow = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(MainWindow)
    MainWindow.show()
    sys.exit(app.exec_())
