#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox, QCheckBox, QFileDialog
from PyQt5.QtCore import Qt
from utils import resource_path

class ConfigManager:
    def __init__(self, parent):
        self.parent = parent

    # 内部工具：统一读取/写入 config.json，避免重复代码
    def _config_path(self):
        config_dir = resource_path("configs", use_exe_dir_for_config=True)
        os.makedirs(config_dir, exist_ok=True)
        return os.path.join(config_dir, "config.json")

    def _read_configs_dict(self):
        path = self._config_path()
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def _write_configs_dict(self, data: dict, indent: int = 2):
        path = self._config_path()
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)

    def create_new_config(self):
        """创建新学生"""
        # 如果有当前学生且有未保存的更改，询问是否保存
        if self.parent.current_config and self.parent.config_modified:
            reply = QMessageBox.question(
                self.parent,
                "确认新建学生",
                f"当前学生 '{self.parent.current_config}' 有未保存的更改。\n\n是否在新建学生前保存当前学生？",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
                QMessageBox.Yes
            )

            if reply == QMessageBox.Cancel:
                return
            elif reply == QMessageBox.Yes:
                self.save_config()

        # 创建自定义对话框以支持占位符文本
        dialog = QDialog(self.parent)
        dialog.setWindowTitle("新建学生")
        dialog.setModal(True)

        layout = QVBoxLayout(dialog)

        label = QLabel("请输入学生名称:")
        layout.addWidget(label)

        line_edit = QLineEdit()
        line_edit.setPlaceholderText("学生名称")
        layout.addWidget(line_edit)

        linked_checkbox = QCheckBox("联动学生")
        layout.addWidget(linked_checkbox)

        button_layout = QHBoxLayout()

        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(dialog.accept)
        button_layout.addWidget(ok_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)

        if dialog.exec_() == QDialog.Accepted:
            name = line_edit.text()
            ok = True
        else:
            name = ""
            ok = False
        if ok and name:
            if hasattr(self.parent, 'preset_names') and name in getattr(self.parent, 'preset_names', set()):
                QMessageBox.warning(self.parent, "警告", "该名称为预设，不能使用该名称创建学生！")
                return
            if name in self.parent.student_configs:
                QMessageBox.warning(self.parent, "警告", "学生名称已存在!")
                return

            is_crossover = linked_checkbox.isChecked()
            self.parent.current_config = name
            self.parent.student_configs[name] = {
                'level20_gifts': set(),
                'level40_gifts': set(),
                'level60_gifts': set(),
                'level80_gifts': set(),
                'level120_gifts': set(),
                'level180_gifts': set(),
                'level240_gifts': set(),
                'is_crossover_student': is_crossover
            }

            # 保存当前礼物数量到全局库存（所有学生共用）
            gift_quantities = {
                str(gift_id): self.parent.gift_inputs[gift_id]['spinbox'].value()
                for gift_id in self.parent.gift_inputs
                if self.parent.gift_inputs[gift_id]['spinbox'].value() > 0
            }
            try:
                data = self._read_configs_dict()
                data['_gift_inventory'] = gift_quantities
                self._write_configs_dict(data, indent=2)
            except Exception:
                pass
            
            # 重置等级和经验为1级0经验
            self.parent.current_level = 1
            self.parent.current_exp = 0
            self.parent.level_input.blockSignals(True)
            self.parent.exp_input.blockSignals(True)
            self.parent.level_input.setValue(1)
            self.parent.exp_input.setValue(0)
            self.parent.level_input.blockSignals(False)
            self.parent.exp_input.blockSignals(False)

            self.parent.update_config_combo()
            # 确保下拉框显示新创建的学生
            self.parent.config_combo.setCurrentText(name)
            # 设置联动学生状态
            if is_crossover:
                self.parent.on_crossover_student_toggled(Qt.Checked)
            else:
                self.parent.on_crossover_student_toggled(Qt.Unchecked)
            self.parent.update_special_gifts_display()
        self.parent.config_modified = False  # 新学生创建完成，标记为未修改

    def edit_config(self):
        """编辑学生"""
        if not self.parent.current_config:
            QMessageBox.warning(self.parent, "警告", "请先选择一个学生!")
            return

        if hasattr(self.parent, 'preset_names') and self.parent.current_config in getattr(self.parent, 'preset_names', set()):
            QMessageBox.warning(self.parent, "警告", "预设学生不可编辑！")
            return

        dialog = QDialog(self.parent)
        dialog.setWindowTitle("编辑学生")
        dialog.setModal(True)
        dialog.resize(300, 200)

        layout = QVBoxLayout(dialog)

        name_label = QLabel("学生名称:")
        layout.addWidget(name_label)

        name_edit = QLineEdit()
        name_edit.setText(self.parent.current_config)
        layout.addWidget(name_edit)

        linked_checkbox = QCheckBox("联动学生")
        linked_checkbox.setChecked(self.parent.student_configs[self.parent.current_config].get('is_crossover_student', False))
        layout.addWidget(linked_checkbox)

        button_layout = QHBoxLayout()

        save_btn = QPushButton("保存")
        save_btn.clicked.connect(dialog.accept)
        button_layout.addWidget(save_btn)

        delete_btn = QPushButton("删除")
        delete_btn.setStyleSheet("background-color: #dc3545; color: white;")
        button_layout.addWidget(delete_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)

        def on_delete():
            reply = QMessageBox.question(
                dialog,
                "确认删除",
                f"确定要删除学生 '{self.parent.current_config}' 吗?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                old_name = self.parent.current_config
                del self.parent.student_configs[old_name]
                self.parent.current_config = None
                self.parent.update_config_combo()
                self.parent.update_special_gifts_display()
                self.save_all_configs()
                dialog.accept()

        delete_btn.clicked.connect(on_delete)

        if dialog.exec_() == QDialog.Accepted:
            new_name = name_edit.text().strip()
            if not new_name:
                QMessageBox.warning(self.parent, "警告", "学生名称不能为空!")
                return

            old_name = self.parent.current_config
            is_crossover = linked_checkbox.isChecked()

            if new_name != old_name:
                if hasattr(self.parent, 'preset_names') and new_name in getattr(self.parent, 'preset_names', set()):
                    QMessageBox.warning(self.parent, "警告", "该名称为预设，不能使用该名称!")
                    return
                if new_name in self.parent.student_configs:
                    QMessageBox.warning(self.parent, "警告", "学生名称已存在!")
                    return

                config = self.parent.student_configs.pop(old_name)
                self.parent.student_configs[new_name] = config
                self.parent.current_config = new_name

            self.parent.student_configs[self.parent.current_config]['is_crossover_student'] = is_crossover
            if is_crossover:
                self.parent.on_crossover_student_toggled(Qt.Checked)
            else:
                self.parent.on_crossover_student_toggled(Qt.Unchecked)

            self.parent.update_config_combo()
            self.parent.config_combo.setCurrentText(self.parent.current_config)
            self.parent.update_special_gifts_display()
            self.parent.config_modified = True

    def delete_config(self):
        if not self.parent.current_config:
            return

        if hasattr(self.parent, 'preset_names') and self.parent.current_config in getattr(self.parent, 'preset_names', set()):
            QMessageBox.warning(self.parent, "警告", "预设学生不可删除！")
            return

        reply = QMessageBox.question(self.parent, "确认删除",
                                   f"确定要删除学生 '{self.parent.current_config}' 吗?",
                                   QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            del self.parent.student_configs[self.parent.current_config]
            self.parent.current_config = None
            self.parent.update_config_combo()
            self.parent.update_special_gifts_display()
            self.save_all_configs()

    def update_config_combo(self):
        """更新学生下拉框"""
        # 记录当前下拉框文本，优先保持当前学生不变
        current_text = self.parent.config_combo.currentText() if hasattr(self.parent, 'config_combo') else None

        self.parent.config_combo.blockSignals(True)
        self.parent.config_combo.clear()
        for name in self.parent.student_configs.keys():
            self.parent.config_combo.addItem(name)

        # 优先恢复 self.parent.current_config，其次恢复之前下拉框选中项
        target = None
        if getattr(self.parent, 'current_config', None) in self.parent.student_configs:
            target = self.parent.current_config
        elif current_text in self.parent.student_configs:
            target = current_text

        if target:
            self.parent.config_combo.setCurrentText(target)
        self.parent.config_combo.blockSignals(False)

    def load_config(self, config_name):
        """加载学生"""
        if not config_name or config_name not in self.parent.student_configs:
            return

        self.parent.current_config = config_name
        config = self.parent.student_configs[config_name]

        # 从_gift_inventory加载全局礼物库存（所有学生共用）
        self._load_gift_inventory()

        if 'start_level' in config:
            self.parent.level_input.setValue(config['start_level'])
        if 'start_exp' in config:
            self.parent.exp_input.setValue(config['start_exp'])

        is_crossover = config.get('is_crossover_student', False)
        self.parent.on_crossover_student_toggled(Qt.Checked if is_crossover else Qt.Unchecked)

        self.parent.update_special_gifts_display()
        self.parent.config_modified = False  # 学生已加载，标记为未修改

    def _load_gift_inventory(self, config_name=None):
        """从_gift_inventory加载全局礼物库存（所有学生共用）"""
        # 确保礼物输入框已初始化
        if not hasattr(self.parent, 'gift_inputs') or not self.parent.gift_inputs:
            return
        config_dir = resource_path("configs", use_exe_dir_for_config=True)
        config_file = os.path.join(config_dir, "config.json")
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                gift_quantities = data.get('_gift_inventory', {})
                for gift_id_str, qty in gift_quantities.items():
                    gift_id = int(gift_id_str)
                    if gift_id in self.parent.gift_inputs:
                        self.parent.gift_inputs[gift_id]['spinbox'].blockSignals(True)
                        self.parent.gift_inputs[gift_id]['spinbox'].setValue(qty)
                        self.parent.gift_inputs[gift_id]['spinbox'].blockSignals(False)
        except Exception:
            pass

    def save_config(self):
        """保存当前学生"""
        if not self.parent.current_config:
            QMessageBox.warning(self.parent, "警告", "请先创建或选择一个学生!")
            return

        if hasattr(self.parent, 'preset_names') and self.parent.current_config in getattr(self.parent, 'preset_names', set()):
            QMessageBox.warning(self.parent, "警告", "预设学生不可修改！")
            return

        config_name = self.parent.current_config.strip()
        if not config_name:
            QMessageBox.warning(self.parent, "警告", "学生名称不能为空!")
            return

        config = self.parent.student_configs[self.parent.current_config]
        # 不再保存gift_quantities到学生配置中，库存单独保存
        config['start_level'] = self.parent.level_input.value()
        config['start_exp'] = self.parent.exp_input.value()
        config['is_crossover_student'] = config.get('is_crossover_student', False)

        def convert_sets(d):
            return {k: list(v) if isinstance(v, set) else v for k, v in d.items() if not k.startswith('_')}

        try:
            all_configs = self._read_configs_dict()
            all_configs[self.parent.current_config] = convert_sets(config)

            all_configs['_last_config'] = self.parent.current_config
            self._write_configs_dict(all_configs, indent=2)

            QMessageBox.information(self.parent, "成功", f"学生 '{self.parent.current_config}' 已保存！")
            # 保存后确保下拉框仍停留在当前学生
            if hasattr(self.parent, 'update_config_combo'):
                self.parent.update_config_combo()
                self.parent.config_combo.setCurrentText(self.parent.current_config)
            self.parent.config_modified = False  # 配置已保存，标记为未修改
        except Exception as e:
            QMessageBox.critical(self.parent, "错误", f"保存学生失败:\n{e}")

    def save_inventory(self):
        """保存全局礼物库存（所有学生共用）"""
        try:
            data = self._read_configs_dict()

            # 保存全局礼物库存
            gift_quantities = {
                str(gift_id): self.parent.gift_inputs[gift_id]['spinbox'].value()
                for gift_id in self.parent.gift_inputs
                if self.parent.gift_inputs[gift_id]['spinbox'].value() > 0
            }
            data['_gift_inventory'] = gift_quantities
            self._write_configs_dict(data, indent=2)

            QMessageBox.information(self.parent, "成功", "礼物库存已保存！")
        except Exception as e:
            QMessageBox.critical(self.parent, "错误", f"保存库存失败:\n{e}")

    def save_all_configs(self):
        def convert_sets(d):
            return {k: list(v) if isinstance(v, set) else v for k, v in d.items() if not k.startswith('_')}

        try:
            all_configs = {}
            for config_name, config in self.parent.student_configs.items():
                all_configs[config_name] = convert_sets(config)
            
            if self.parent.current_config:
                all_configs['_last_config'] = self.parent.current_config
            self._write_configs_dict(all_configs, indent=2)
        except Exception as e:
            QMessageBox.critical(self.parent, "错误", f"保存学生失败:\n{e}")

    def load_config_from_file(self):
        """从文件导入学生"""
        # 默认打开路径是exe所在目录的configs文件夹
        file_path, _ = QFileDialog.getOpenFileName(
            self.parent,
            "选择学生文件",
            resource_path("configs", use_exe_dir_for_config=True),
            "JSON Files (*.json);;All Files (*)"
        )

        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    file_data = json.load(f)

                # 检查文件是否包含多个学生（键值对形式）
                if isinstance(file_data, dict) and len(file_data) > 0:
                    # 批量收集，避免在循环中频繁刷新 UI 导致卡顿
                    added_names = []
                    for config_name, config_data in file_data.items():
                        if str(config_name).startswith('_'):
                            continue
                        if not isinstance(config_data, dict):
                            continue
                        if config_name in self.parent.student_configs:
                            continue
                            # 转换集合格式（列表转回集合）
                            converted_config = {
                                'level20_gifts': set(config_data.get('level20_gifts', [])),
                                'level40_gifts': set(config_data.get('level40_gifts', [])),
                                'level60_gifts': set(config_data.get('level60_gifts', [])),
                            'level80_gifts': set(config_data.get('level80_gifts', [])),
                                'level120_gifts': set(config_data.get('level120_gifts', [])),
                                'level180_gifts': set(config_data.get('level180_gifts', [])),
                                'level240_gifts': set(config_data.get('level240_gifts', [])),
                            'is_crossover_student': config_data.get('is_crossover_student', False)
                        }
                        # 如果旧配置中有gift_quantities，迁移到全局_gift_inventory（只保留第一个非空的）
                        if 'gift_quantities' in config_data and config_data['gift_quantities']:
                            try:
                                data = self._read_configs_dict()
                                # 如果全局库存不存在，则使用第一个非空的库存
                                if '_gift_inventory' not in data or not data.get('_gift_inventory'):
                                    data['_gift_inventory'] = config_data['gift_quantities']
                                    self._write_configs_dict(data, indent=2)
                            except Exception:
                                pass
                            self.parent.student_configs[config_name] = converted_config
                        added_names.append(config_name)

                    # 一次性刷新 UI，避免卡死
                    if added_names:
                        self.parent.update_config_combo()
                        first_new_config = added_names[0]
                        self.parent.current_config = first_new_config
                        self.parent.config_combo.setCurrentText(self.parent.current_config)
                        self.load_config(self.parent.current_config)

                        # 更新上次使用的配置记录
                        last_config_path = resource_path(os.path.join("configs", "last_config.json"), use_exe_dir_for_config=True)
                        with open(last_config_path, "w", encoding="utf-8") as f:
                            json.dump({'last_config': self.parent.current_config}, f, ensure_ascii=False, indent=2)

                    QMessageBox.information(self.parent, "成功", f"已加载 {len(added_names)} 个新学生！")

                else:
                    QMessageBox.warning(self.parent, "警告", "学生文件格式错误或为空！")

            except Exception as e:
                QMessageBox.critical(self.parent, "错误", f"加载学生文件失败:\n{str(e)}")

    def load_last_config(self):
        """启动时加载已有学生"""
        try:
            config_file = self._config_path()
            if os.path.exists(config_file):
                with open(config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)

                # 检查是否有last_config信息
                last_config = data.get('_last_config')
                if last_config and last_config in data:
                    # 排除内部键，只加载学生
                    student_configs_data = {k: v for k, v in data.items() if not str(k).startswith('_')}

                    # 把 list 转回 set
                    self.parent.student_configs = {
                        name: {
                            k: set(v) if isinstance(v, list) else v
                            for k, v in conf.items()
                        }
                        for name, conf in student_configs_data.items()
                    }

                    if self.parent.student_configs:
                        self.parent.current_config = last_config
                        self.parent.update_config_combo()
                        # 加载全局礼物库存
                        self._load_gift_inventory()
                        self.parent.update_special_gifts_display()
                        print(f"加载上次学生: {last_config}，共 {len(self.parent.student_configs)} 个学生")
                else:
                    # 如果没有last_config信息，加载所有学生
                    self.parent.student_configs = {
                        name: {
                            k: set(v) if isinstance(v, list) else v
                            for k, v in conf.items()
                        }
                        for name, conf in data.items() if not str(name).startswith('_')
                    }
                    if self.parent.student_configs:
                        self.parent.current_config = list(self.parent.student_configs.keys())[0]
                        self.parent.update_config_combo()
                        # 加载全局礼物库存
                        self._load_gift_inventory()
                        self.parent.update_special_gifts_display()
                        print(f"加载学生文件，共 {len(self.parent.student_configs)} 个学生")
        except Exception as e:
            QMessageBox.warning(self.parent, "警告", f"加载学生失败：{e}")
