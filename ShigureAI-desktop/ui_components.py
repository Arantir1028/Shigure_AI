#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from PyQt5.QtWidgets import (QFrame, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QGridLayout, QScrollArea, QGroupBox, QTextEdit, QComboBox, QSpinBox, 
                             QCheckBox, QMenuBar, QMenu, QAction, QDialog, QWidget, QProgressDialog, QListWidget, QMessageBox, QApplication, QCompleter)
from PyQt5.QtGui import QPixmap, QIcon, QFont
from PyQt5.QtCore import Qt
from utils import resource_path, get_gift_icon
from data_models import notna

class UIComponents:
    def __init__(self, parent):
        self.parent = parent

    def create_menu_bar(self):
        menubar = self.parent.menuBar()

        # 预设学生菜单移除

        about_action = QAction('关于', self.parent)
        about_action.triggered.connect(self.parent.show_about)
        menubar.addAction(about_action)

        version_action = QAction('版本信息', self.parent)
        version_action.triggered.connect(self.parent.show_version)
        menubar.addAction(version_action)

        help_action = QAction('帮助', self.parent)
        help_action.triggered.connect(self.parent.show_help)
        menubar.addAction(help_action)

    def create_left_panel(self):
        """创建左侧学生面板"""
        panel = QFrame()
        panel.setFrameStyle(QFrame.Box)
        layout = QVBoxLayout(panel)

        config_group = QGroupBox()
        config_layout = QVBoxLayout(config_group)

        title_bar = QHBoxLayout()
        title_bar.setContentsMargins(10, 5, 10, 5)

        title_label = QLabel("学生特殊喜好")
        title_label.setFont(QFont("Arial", 10))
        title_bar.addWidget(title_label)

        title_bar.addStretch()

        author_label = QLabel('学识 @ <a href="https://space.bilibili.com/127207268?spm_id_from=333.1007.0.0">Arantir_</a>')
        author_label.setOpenExternalLinks(True)
        author_label.setTextFormat(Qt.RichText)
        author_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        author_label.setStyleSheet("color: gray; font-size: 12px;")
        title_bar.addWidget(author_label, alignment=Qt.AlignRight)

        config_layout.addLayout(title_bar)

        config_select_layout = QHBoxLayout()
        config_select_layout.addWidget(QLabel("学生:"))
        self.parent.config_combo = QComboBox()
        self.parent.config_combo.setMinimumWidth(220)
        self.parent.config_combo.setMaxVisibleItems(20)
        self.parent.config_combo.setEditable(True)
        try:
            self.parent.config_combo.lineEdit().setPlaceholderText("输入以搜索学生…")
        except Exception:
            pass

        completer = QCompleter(self.parent.config_combo.model(), self.parent)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        try:
            completer.setFilterMode(Qt.MatchContains)
        except Exception:
            pass
        completer.setCompletionMode(QCompleter.PopupCompletion)
        self.parent.config_combo.setCompleter(completer)
        self.parent.config_combo.currentTextChanged.connect(self.parent.load_config)
        config_select_layout.addWidget(self.parent.config_combo)

        new_config_btn = QPushButton("新建")
        new_config_btn.clicked.connect(self.parent.create_new_config)
        config_select_layout.addWidget(new_config_btn)

        edit_config_btn = QPushButton("编辑")
        edit_config_btn.clicked.connect(self.parent.edit_config)
        config_select_layout.addWidget(edit_config_btn)

        check_update_btn = QPushButton("检查更新")
        check_update_btn.clicked.connect(lambda: self.parent.check_preset_updates(silent=False))
        config_select_layout.addWidget(check_update_btn)
        
        self.parent.update_status_label = QLabel("")
        self.parent.update_status_label.setStyleSheet("color: #666; font-size: 11px;")
        config_select_layout.addWidget(self.parent.update_status_label)

        config_layout.addLayout(config_select_layout)

        start_group = QGroupBox("起始状态")
        start_layout = QVBoxLayout(start_group)

        level_layout = QHBoxLayout()
        level_layout.addWidget(QLabel("当前等级:"))
        self.parent.level_input = QSpinBox()
        self.parent.level_input.setRange(1, 100)
        self.parent.level_input.setValue(1)
        self.parent.level_input.valueChanged.connect(self.parent.update_level)
        level_layout.addWidget(self.parent.level_input)

        level_layout.addWidget(QLabel("当前经验:"))
        self.parent.exp_input = QSpinBox()
        self.parent.exp_input.setRange(0, 999999)
        self.parent.exp_input.setValue(0)
        self.parent.exp_input.valueChanged.connect(self.parent.update_exp)
        level_layout.addWidget(self.parent.exp_input)

        # 目标等级输入
        level_layout.addWidget(QLabel("目标等级:"))
        self.parent.target_level_input = QSpinBox()
        self.parent.target_level_input.setRange(1, 100)
        self.parent.target_level_input.setValue(1)
        self.parent.target_level_input.valueChanged.connect(self.parent.update_target_level)
        level_layout.addWidget(self.parent.target_level_input)

        start_layout.addLayout(level_layout)

        config_layout.addWidget(start_group)

        special_group = QGroupBox("特殊喜好礼物")
        special_layout = QVBoxLayout(special_group)

        self.parent.config_gifts_btn = QPushButton("配置特殊喜好礼物")
        self.parent.config_gifts_btn.clicked.connect(self.parent.configure_special_gifts)
        special_layout.addWidget(self.parent.config_gifts_btn)

        self.parent.special_gifts_layout = QVBoxLayout()
        special_layout.addLayout(self.parent.special_gifts_layout)

        special_layout.addStretch()
        config_layout.addWidget(special_group)

        layout.addWidget(config_group)

        button_group = QGroupBox("操作")
        button_layout = QVBoxLayout(button_group)

        save_btn = QPushButton("保存学生")
        save_btn.clicked.connect(self.parent.save_config)
        button_layout.addWidget(save_btn)

        save_inventory_btn = QPushButton("保存库存")
        save_inventory_btn.clicked.connect(self.parent.save_inventory)
        button_layout.addWidget(save_inventory_btn)

        load_btn = QPushButton("导入学生")
        load_btn.clicked.connect(self.parent.load_config_from_file)
        button_layout.addWidget(load_btn)

        import_group = QGroupBox("导入bacv文本（from Alice）")
        import_layout = QVBoxLayout(import_group)

        paste_btn = QPushButton("粘贴字符串")
        paste_btn.clicked.connect(self.parent.paste_from_clipboard)
        import_layout.addWidget(paste_btn)

        import_file_btn = QPushButton("导入文件")
        import_file_btn.clicked.connect(self.parent.import_from_file)
        import_layout.addWidget(import_file_btn)

        button_layout.addWidget(import_group)
        layout.addWidget(button_group)

        result_group = QGroupBox("计算结果")
        result_layout = QVBoxLayout(result_group)

        self.parent.result_text = QTextEdit()
        self.parent.result_text.setReadOnly(True)
        self.parent.result_text.setMinimumHeight(120)  # 设置最小高度，让输出栏更高
        result_layout.addWidget(self.parent.result_text)

        layout.addWidget(result_group)

        return panel

    def create_right_panel(self):
        """创建右侧礼物面板"""
        panel = QFrame()
        panel.setFrameStyle(QFrame.Box)

        # 顶部批量操作
        bulk_layout = QHBoxLayout()
        self.parent.select_all_checkbox = QCheckBox("勾选全部")
        self.parent.select_all_checkbox.stateChanged.connect(self.parent.on_toggle_select_all)
        bulk_layout.addWidget(self.parent.select_all_checkbox)

        self.parent.select_preferred_checkbox = QCheckBox("勾选喜好礼物")
        self.parent.select_preferred_checkbox.stateChanged.connect(self.parent.on_toggle_select_preferred)
        bulk_layout.addWidget(self.parent.select_preferred_checkbox)

        # 滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        # 礼物网格
        gifts_widget = QWidget()
        self.parent.gifts_layout = QGridLayout(gifts_widget)
        self.parent.gifts_layout.setSpacing(10)

        # 加载礼物
        self.parent.load_gifts()

        scroll_area.setWidget(gifts_widget)

        layout = QVBoxLayout(panel)
        layout.addLayout(bulk_layout)
        layout.addWidget(scroll_area)

        # 计算按钮
        calculate_btn = QPushButton("计算好感度")
        calculate_btn.clicked.connect(self.parent.calculate_favor)
        layout.addWidget(calculate_btn)

        return panel

    def create_gift_image_label(self, gift_id):
        """创建礼物图片标签"""
        image_path = resource_path(os.path.join("pic", f"{gift_id}.jpg"))
        label = QLabel()
        if os.path.exists(image_path):
            pixmap = QPixmap(image_path).scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            label.setPixmap(pixmap)
        else:
            label.setText(str(gift_id))
            label.setStyleSheet("color: gray;")
        label.setAlignment(Qt.AlignCenter)
        label.setFixedSize(56, 56)
        return label

    def load_gifts(self):
        """加载礼物显示"""
        if self.parent.gifts_data is None:
            return

        # 清除现有布局
        while self.parent.gifts_layout.count():
            item = self.parent.gifts_layout.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()

        self.parent.gift_inputs = {}
        row = 0
        col = 0

        for idx, gift in self.parent.gifts_data.iterrows():
            gift_frame = self.create_gift_item(gift)
            self.parent.gifts_layout.addWidget(gift_frame, row, col)

            col += 1
            if col >= 5:
                col = 0
                row += 1

    def create_gift_item(self, gift):
        """创建单个礼物项"""
        frame = QFrame()
        frame.setFrameStyle(QFrame.Box)
        frame.setFixedSize(200, 150)

        layout = QVBoxLayout(frame)

        try:
            gift_id = int(gift['ID']) if notna(gift['ID']) else 0
            image_path = resource_path(os.path.join("pic", f"{gift_id}.jpg"))
            print(f"主界面加载图片: {gift_id}, 路径: {image_path}, 存在: {os.path.exists(image_path)}")
            if os.path.exists(image_path):
                pixmap = QPixmap(image_path)
                print(f"主界面Pixmap创建成功: {not pixmap.isNull()}, 大小: {pixmap.size()}")
                pixmap = pixmap.scaled(120, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                image_label = QLabel()
                image_label.setPixmap(pixmap)
                image_label.setAlignment(Qt.AlignCenter)
                layout.addWidget(image_label)
            else:
                placeholder_label = QLabel("无图片")
                placeholder_label.setAlignment(Qt.AlignCenter)
                placeholder_label.setStyleSheet("color: gray; font-size: 12px;")
                layout.addWidget(placeholder_label)
        except (ValueError, TypeError) as e:
            print(f"主界面加载图片错误 {gift_id}: {e}")
            placeholder_label = QLabel("无效ID")
            placeholder_label.setAlignment(Qt.AlignCenter)
            placeholder_label.setStyleSheet("color: gray; font-size: 12px;")
            layout.addWidget(placeholder_label)

        gift_name = str(gift['礼物名']) if notna(gift['礼物名']) else "未知礼物"
        name_label = QLabel(gift_name)
        name_label.setWordWrap(True)
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setMaximumHeight(30)
        layout.addWidget(name_label)

        input_layout = QHBoxLayout()
        # 参与计算复选框
        enabled_checkbox = QCheckBox("参与")
        enabled_checkbox.setChecked(True)
        enabled_checkbox.stateChanged.connect(self.parent.on_gift_quantity_changed)
        input_layout.addWidget(enabled_checkbox)

        input_layout.addWidget(QLabel("数量:"))

        spin_box = QSpinBox()
        spin_box.setRange(0, 999999)
        spin_box.setValue(0)
        spin_box.setFocusPolicy(Qt.StrongFocus)  # 禁用鼠标滚轮
        spin_box.wheelEvent = lambda event: None  # 禁用滚轮事件
        spin_box.valueChanged.connect(self.parent.on_gift_quantity_changed)

        input_layout.addWidget(spin_box)

        layout.addLayout(input_layout)

        try:
            gift_id = int(gift['ID']) if notna(gift['ID']) else None
            if gift_id is not None:
                self.parent.gift_inputs[gift_id] = {
                    'spinbox': spin_box,
                    'checkbox': enabled_checkbox,
                    'base_favor': int(gift.get('基础经验值', 0)) if notna(gift.get('基础经验值')) else 0,
                    'name': str(gift.get('礼物名', '')) if notna(gift.get('礼物名')) else '未知礼物'
                }
        except (ValueError, TypeError):
            pass

        return frame

    def update_special_gifts_display(self):
        """更新特殊礼物显示"""
        # 清除动态内容
        for i in reversed(range(self.parent.special_gifts_layout.count())):
            widget = self.parent.special_gifts_layout.itemAt(i).widget()
            if widget and isinstance(widget, (QGroupBox, QLabel)):
                widget.deleteLater()

        if not self.parent.current_config or self.parent.current_config not in self.parent.student_configs:
            return

        config = self.parent.student_configs[self.parent.current_config]

        # 获取特殊礼物的基础好感度（复用主类预构建映射）
        def get_base_favor(gift_id):
            return self.parent.get_base_favor(gift_id)

        # 计算特殊礼物的实际好感度
        special_gifts = {
            5996: 240,  # 清新的花束，固定240
            5997: 240,  # 美丽花束，固定240
            5999: 60,   # 闪烁的花束，固定60
        }
        
        # 计算100008（礼物选择盒）的实际好感度
        if hasattr(self.parent, 'get_actual_favor'):
            base_favor_100008 = get_base_favor(100008)
            special_gifts[100008] = self.parent.get_actual_favor(100008, base_favor_100008)
        else:
            special_gifts[100008] = 20  # 默认值

        # 按好感度分类礼物
        gifts_by_favor = {
            40: set(),
            60: set(),
            80: set(),
            180: set(),
            240: set()
        }

        # 添加配置中的礼物（排除特殊礼物，它们会单独处理）
        for gift_id in config.get('level40_gifts', []):
            if gift_id not in special_gifts:
                gifts_by_favor[40].add(gift_id)
        for gift_id in config.get('level60_gifts', []):
            if gift_id not in special_gifts:
                gifts_by_favor[60].add(gift_id)
        for gift_id in config.get('level80_gifts', []):
            if gift_id not in special_gifts:
                gifts_by_favor[80].add(gift_id)
        for gift_id in config.get('level180_gifts', []):
            if gift_id not in special_gifts:
                gifts_by_favor[180].add(gift_id)
        for gift_id in config.get('level240_gifts', []):
            if gift_id not in special_gifts:
                gifts_by_favor[240].add(gift_id)

        # 添加特殊礼物到对应的好感度分类
        for gift_id, favor in special_gifts.items():
            if favor in gifts_by_favor:
                gifts_by_favor[favor].add(gift_id)

        # 金礼物
        level20_group = QGroupBox("金礼物")
        level20_layout = QVBoxLayout(level20_group)

        # 40经验（始终显示100008如果它是40）
        if gifts_by_favor[40]:
            level40_hbox = QHBoxLayout()
            level40_hbox.addWidget(QLabel("40经验:"))
            for gift_id in sorted(gifts_by_favor[40]):
                level40_hbox.addWidget(self.create_gift_image_label(gift_id))
            level40_hbox.addStretch()
            level20_layout.addLayout(level40_hbox)

        # 60经验（始终显示5999和100008如果它们是60）
        if gifts_by_favor[60]:
            level60_hbox = QHBoxLayout()
            level60_hbox.addWidget(QLabel("60经验:"))
            for gift_id in sorted(gifts_by_favor[60]):
                level60_hbox.addWidget(self.create_gift_image_label(gift_id))
            level60_hbox.addStretch()
            level20_layout.addLayout(level60_hbox)

        # 80经验（始终显示100008如果它是80）
        if gifts_by_favor[80]:
            level80_hbox = QHBoxLayout()
            level80_hbox.addWidget(QLabel("80经验:"))
            for gift_id in sorted(gifts_by_favor[80]):
                level80_hbox.addWidget(self.create_gift_image_label(gift_id))
            level80_hbox.addStretch()
            level20_layout.addLayout(level80_hbox)

        # 仅当有任一子项时再添加到布局
        if level20_layout.count() > 0:
            self.parent.special_gifts_layout.addWidget(level20_group)

        # 紫礼物
        if gifts_by_favor[180] or gifts_by_favor[240]:
            level120_group = QGroupBox("紫礼物")
            level120_layout = QVBoxLayout(level120_group)

            # 180经验
            if gifts_by_favor[180]:
                level180_hbox = QHBoxLayout()
                level180_hbox.addWidget(QLabel("180经验:"))
                for gift_id in sorted(gifts_by_favor[180]):
                    level180_hbox.addWidget(self.create_gift_image_label(gift_id))
                level180_hbox.addStretch()
                level120_layout.addLayout(level180_hbox)

            # 240经验（始终显示5996和5997）
            if gifts_by_favor[240]:
                level240_hbox = QHBoxLayout()
                level240_hbox.addWidget(QLabel("240经验:"))
                for gift_id in sorted(gifts_by_favor[240]):
                    level240_hbox.addWidget(self.create_gift_image_label(gift_id))
                level240_hbox.addStretch()
                level120_layout.addLayout(level240_hbox)

            self.parent.special_gifts_layout.addWidget(level120_group)

    def show_help(self):
        dialog = QDialog(self.parent)
        dialog.setWindowTitle("帮助")
        dialog.setModal(True)
        dialog.resize(600, 400)

        layout = QVBoxLayout(dialog)

        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setHtml("""
        <h2>功能</h2>
        <ul>
        <li>配置学生特殊喜好礼物</li>
        <li>输入礼物数量并计算好感度升级</li>
        <li>支持联动学生模式</li>
        <li>支持通过bacv格式字符串导入库存，Alice用户可粘贴"ba导出bacv"得到的字符串一键导入库存</li>
        <li>保存/加载配置</li>
        </ul>
        
        <h2>使用</h2>
        <ul>
        <li>创建或加载配置</li>
        <li>配置特殊喜好（金/紫礼物）</li>
        <li>输入礼物数量</li>
        <li>点击计算查看结果</li>
        </ul>
        """)
        
        layout.addWidget(help_text)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)

        dialog.exec_()

    def show_preset_config_dialog(self):
        from schale_data import SchaleDataManager
        
        dialog = QDialog(self.parent)
        dialog.setWindowTitle("导入预设学生")
        dialog.setModal(True)
        dialog.resize(500, 600)

        layout = QVBoxLayout(dialog)

        info_label = QLabel("此功能将从 SchaleDB 下载学生和礼物数据，并自动生成学生预设。\n请等待数据加载完成，然后选择要导入的学生:")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        student_list = QListWidget()
        student_list.setSelectionMode(QListWidget.MultiSelection)
        layout.addWidget(student_list)

        status_label = QLabel("状态: 正在初始化...")
        status_label.setStyleSheet("color: blue;")
        layout.addWidget(status_label)

        button_layout = QHBoxLayout()
        
        import_btn = QPushButton("导入选中学生")
        import_btn.setEnabled(False)
        button_layout.addWidget(import_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)

        manager = SchaleDataManager()
        
        try:
            status_label.setText("状态: 正在下载数据...")
            status_label.setStyleSheet("color: blue;")
            QApplication.processEvents()
            
            manager.load_all_data()
            students = manager.get_all_students_list()
            
            if not students:
                status_label.setText("状态: 未找到学生数据")
                status_label.setStyleSheet("color: red;")
                return
            
            for student in students:
                if student['is_released']:
                    display_text = f"{student['name']} (ID: {student['id']})"
                    from PyQt5.QtWidgets import QListWidgetItem
                    item = QListWidgetItem(display_text)
                    item.setData(Qt.UserRole, int(student['id']))
                    student_list.addItem(item)
            
            status_label.setText(f"状态: 已加载 {len(students)} 个学生")
            status_label.setStyleSheet("color: green;")
            import_btn.setEnabled(True)
            
            def import_selected():
                selected_items = student_list.selectedItems()
                if not selected_items:
                    QMessageBox.warning(dialog, "警告", "请至少选择一个学生!")
                    return
                
                imported_count = 0
                for item in selected_items:
                    sid = item.data(Qt.UserRole)
                    prefs = manager.get_student_gift_preferences(int(sid))
                    student_name = next((s['name'] for s in students if s['id'] == int(sid)), str(sid))
                    
                    level20_gifts = []
                    level40_gifts = []
                    level60_gifts = []
                    level120_gifts = []
                    level180_gifts = []
                    level240_gifts = []
                    
                    for gift in prefs["matching_gifts"]:
                        item_id = gift["item_id"]
                        rarity = gift["rarity"]
                        
                        if rarity == 0:
                            level20_gifts.append(item_id)
                        elif rarity == 1:
                            level40_gifts.append(item_id)
                        elif rarity == 2:
                            level60_gifts.append(item_id)
                        elif rarity == 3:
                            level120_gifts.append(item_id)
                        elif rarity == 4:
                            level180_gifts.append(item_id)
                        elif rarity >= 5:
                            level240_gifts.append(item_id)
                    
                    if student_name in self.parent.student_configs:
                        reply = QMessageBox.question(
                            dialog,
                            "学生已存在",
                            f"学生 '{student_name}' 已存在。是否覆盖？",
                            QMessageBox.Yes | QMessageBox.No,
                            QMessageBox.No
                        )
                        if reply == QMessageBox.No:
                            continue
                    
                    # 需要根据prefs计算level80_gifts，但这里暂时使用空集，因为导入预设时应该使用build_full_configs
                    # 为了简化，这里使用空集，用户可以通过"检查更新"来更新预设配置
                    self.parent.student_configs[student_name] = {
                        'level20_gifts': set(level20_gifts),
                        'level40_gifts': set(level40_gifts),
                        'level60_gifts': set(level60_gifts),
                        'level80_gifts': set(),
                        'level120_gifts': set(level120_gifts),
                        'level180_gifts': set(level180_gifts),
                        'level240_gifts': set(level240_gifts),
                        'is_crossover_student': False
                    }
                    imported_count += 1
                
                if imported_count > 0:
                    self.parent.update_config_combo()
                    QMessageBox.information(dialog, "成功", f"成功导入 {imported_count} 个学生!")
                    dialog.accept()
                else:
                    QMessageBox.warning(dialog, "警告", "没有导入任何学生!")
            
            import_btn.clicked.connect(import_selected)
            
        except Exception as e:
            status_label.setText(f"状态: 错误 - {str(e)}")
            status_label.setStyleSheet("color: red;")

        dialog.exec_()
