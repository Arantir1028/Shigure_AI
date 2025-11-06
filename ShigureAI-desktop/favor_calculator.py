#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from version import __version__

import sys
import os
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QMessageBox, QDialog
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt, QTimer

from utils import resource_path
from gift_config_dialog import GiftConfigDialog
from data_models import load_csv_data
from version_manager import VersionManager
from import_manager import ImportManager
from config_manager import ConfigManager
from ui_components import UIComponents
from schale_data import SchaleDataManager

class FavorCalculator(QMainWindow):
    def __init__(self):
        super().__init__()
        self.gifts_data = None
        self.levels_data = None
        self.student_configs = {}
        self.current_config = None
        self.gift_inputs = {}
        self.current_level = 1
        self.current_exp = 0
        self.target_level = 1
        self.config_modified = False  # 跟踪配置是否被修改
        self.is_crossover_student_checkbox = None
        self.previous_special_gifts = {}

        # 初始化各个管理器
        self.version_manager = VersionManager(self)
        self.import_manager = ImportManager(self)
        self.config_manager = ConfigManager(self)
        self.ui_components = UIComponents(self)

        self.init_data()
        self.init_ui()
        self.load_last_config()
        self._init_preset_protection()
        self._auto_check_preset_updates()
        self._setup_version_indicator()
        self._auto_check_app_update()

    def _init_preset_protection(self):
        if not hasattr(self, 'preset_names'):
            self.preset_names = set()
        # 禁用"配置特殊喜好礼物"按钮对于预设
        if hasattr(self, 'config_gifts_btn') and self.current_config:
            is_preset = self.current_config in self.preset_names
            config = self.student_configs.get(self.current_config, {})
            is_crossover = config.get('is_crossover_student', False)
            self.config_gifts_btn.setEnabled(not is_preset and not is_crossover)

    def init_data(self):
        """初始化数据"""
        try:
            self.gifts_data = load_csv_data(resource_path('giftID.csv'))
            print(f"加载了 {len(self.gifts_data)} 个礼物")
            # 预构建礼物基础好感映射，避免多处遍历 DataFrame
            self.gift_base_favor = {}
            try:
                for _, row in self.gifts_data.iterrows():
                    gid = int(row.get('ID'))
                    bf = row.get('基础经验值')
                    if bf is not None and bf != '':
                        self.gift_base_favor[gid] = int(bf)
            except Exception:
                self.gift_base_favor = {}
            # 构建礼物稀有度映射（来自 giftID.csv 的“稀有度”列，若缺失则后续按需构建）
            self.gift_rarity = {}
            try:
                for _, row in self.gifts_data.iterrows():
                    gid = int(row.get('ID'))
                    rarity = row.get('稀有度')
                    if rarity is not None and rarity != '':
                        self.gift_rarity[gid] = str(rarity)
            except Exception:
                self.gift_rarity = {}

            # 若CSV未包含或不完整，回退使用 SchaleDB items 构建稀有度映射（仅填缺）
            try:
                if not self.gift_rarity or len(self.gift_rarity) < len(self.gifts_data):
                    mgr = SchaleDataManager()
                    mgr.load_all_data(False)
                    items = mgr.items_data or {}
                    for key, item in items.items():
                        if not isinstance(item, dict):
                            continue
                        item_id = item.get('Id', None)
                        if item_id is None:
                            try:
                                item_id = int(key)
                            except Exception:
                                continue
                        if item_id not in self.gift_rarity:
                            r = item.get('Rarity')
                            if r is not None and r != '':
                                self.gift_rarity[item_id] = str(r)
            except Exception:
                pass

            self.levels_data = load_csv_data(resource_path('exp.csv'))
            print(f"加载了 {len(self.levels_data)} 个等级")

            # 预计算等级数据以提高性能
            self._precompute_levels()

            os.makedirs(resource_path("configs", use_exe_dir_for_config=True), exist_ok=True)
            config_file = os.path.join(resource_path("configs", use_exe_dir_for_config=True), "config.json")

            if not os.path.exists(config_file):
                try:
                    manager = SchaleDataManager()
                    full_configs = manager.build_full_configs()
                    with open(config_file, 'w', encoding='utf-8') as f:
                        import json
                        all_configs = dict(full_configs)
                        all_configs['_preset_names'] = list(full_configs.keys())
                        json.dump(all_configs, f, ensure_ascii=False, separators=(',', ':'))
                except Exception:
                    with open(config_file, 'w', encoding='utf-8') as f:
                        import json
                        json.dump({}, f, ensure_ascii=False, separators=(',', ':'))
            # 校验配置文件有效性
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    import json
                    data = json.load(f)
                if not isinstance(data, dict) or not data:
                    raise ValueError('invalid config')
                for name, conf in data.items():
                    if name.startswith('_'):
                        continue
                    if not isinstance(conf, dict):
                        raise ValueError('invalid entry')
                    for key in ['level20_gifts','level40_gifts','level60_gifts','level80_gifts','level120_gifts','level180_gifts','level240_gifts','is_crossover_student']:
                        if key not in conf:
                            raise ValueError('missing key')
                preset_names = set(data.get('_preset_names', []))
                if not preset_names:
                    preset_names = {k for k in data.keys() if not k.startswith('_')}
                self.preset_names = preset_names
            except Exception:
                try:
                    manager = SchaleDataManager()
                    full_configs = manager.build_full_configs()
                    with open(config_file, 'w', encoding='utf-8') as f:
                        import json
                        all_configs = dict(full_configs)
                        all_configs['_preset_names'] = list(full_configs.keys())
                        json.dump(all_configs, f, ensure_ascii=False, separators=(',', ':'))
                    self.preset_names = set(all_configs['_preset_names'])
                except Exception:
                    self.preset_names = set()

        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载数据文件失败:\n{str(e)}")
            sys.exit(1)

    def get_base_favor(self, gift_id):
        """获取礼物的基础好感度，优先使用预构建映射。"""
        try:
            if hasattr(self, 'gift_base_favor') and gift_id in self.gift_base_favor:
                return int(self.gift_base_favor[gift_id])
        except Exception:
            pass
        # 回退：从 gift_inputs（已加载到界面）取值
        try:
            if hasattr(self, 'gift_inputs') and gift_id in self.gift_inputs:
                return int(self.gift_inputs[gift_id].get('base_favor', 20))
        except Exception:
            pass
        return 20
    
    def _precompute_levels(self):
        """预计算等级数据以提高性能"""
        self.level_exp_cache = {}  # 等级 -> 所需经验的映射
        self.level_list = []  # 按等级排序的列表
        
        for _, level in self.levels_data.iterrows():
            level_num = int(level['当前等级'])
            exp_required = int(level['达到等级累计经验'])
            self.level_exp_cache[level_num] = exp_required
            self.level_list.append((level_num, exp_required))
        
        # 按等级排序
        self.level_list.sort(key=lambda x: x[0])
        print(f"预计算了 {len(self.level_list)} 个等级数据")

    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"ShigureAI {__version__}")
        self.setWindowIcon(QIcon(resource_path("icon.ico")))
        # 设置窗口大小和位置
        self.setGeometry(100, 100, 1760, 720)
        # 不设置最小尺寸，允许用户自由拖拽调整窗口大小

        self.ui_components.create_menu_bar()

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        left_panel = self.ui_components.create_left_panel()
        main_layout.addWidget(left_panel, 1)

        right_panel = self.ui_components.create_right_panel()
        main_layout.addWidget(right_panel, 3)

    # 版本管理相关方法
    def show_about(self):
        self.version_manager.show_about()

    def show_version(self):
        self.version_manager.show_version()

    def show_help(self):
        self.ui_components.show_help()

    # 配置管理相关方法
    def create_new_config(self):
        self.config_manager.create_new_config()

    def edit_config(self):
        self.config_manager.edit_config()

    def delete_config(self):
        self.config_manager.delete_config()

    def update_config_combo(self):
        self.config_manager.update_config_combo()

    def _setup_version_indicator(self):
        # 在状态栏添加版本状态与更新按钮
        try:
            from PyQt5.QtWidgets import QLabel, QPushButton
            self.version_status_label = QLabel("")
            self.statusBar().addPermanentWidget(self.version_status_label)
            self.version_update_btn = QPushButton("点击更新")
            self.version_update_btn.setVisible(False)
            self.version_update_btn.clicked.connect(self._download_latest_exe)
            self.statusBar().addPermanentWidget(self.version_update_btn)
        except Exception:
            pass

    def _auto_check_app_update(self):
        try:
            vm = self.version_manager
            latest = vm.get_latest_tag()
            if not latest:
                if hasattr(self, 'version_status_label'):
                    self.version_status_label.setText("更新检查失败")
                return
            current = __version__.lstrip('v')
            latest_num = str(latest).lstrip('v')
            needs = vm.compare_versions(latest_num, current) > 0
            if needs:
                if hasattr(self, 'version_status_label'):
                    self.version_status_label.setText(f"发现新版本: {latest}")
                if hasattr(self, 'version_update_btn'):
                    self.version_update_btn.setVisible(True)
                self._latest_tag = latest
            else:
                if hasattr(self, 'version_status_label'):
                    self.version_status_label.setText("当前为最新版本")
                if hasattr(self, 'version_update_btn'):
                    self.version_update_btn.setVisible(False)
        except Exception:
            if hasattr(self, 'version_status_label'):
                self.version_status_label.setText("更新检查失败")

    def _download_latest_exe(self):
        try:
            latest = getattr(self, '_latest_tag', None)
            if not latest:
                return
            dest_path = f"ShigureAI_{latest}.exe"
            ok = self.version_manager.download_latest_to(latest, dest_path)
            if ok:
                self.statusBar().showMessage(f"下载完成: {dest_path}", 5000)
            else:
                self.statusBar().showMessage("下载失败，请稍后重试", 5000)
        except Exception as e:
            self.statusBar().showMessage(f"下载失败: {e}", 5000)

    def load_config(self, config_name):
        self.config_manager.load_config(config_name)
        # 清除配置缓存，强制重新计算
        if hasattr(self, '_cached_config_state'):
            self._cached_config_state = None
        # 预设保护：预设不可编辑
        is_preset = hasattr(self, 'preset_names') and config_name in getattr(self, 'preset_names', set())
        if hasattr(self, 'config_gifts_btn'):
            config = self.student_configs.get(config_name, {})
            is_crossover = config.get('is_crossover_student', False)
            self.config_gifts_btn.setEnabled(not is_preset and not is_crossover)

    def _auto_check_preset_updates(self):
        try:
            self.check_preset_updates(silent=True)
        except Exception:
            pass

    def check_preset_updates(self, silent=False):
        # 显示加载状态
        if not silent and hasattr(self, 'update_status_label'):
            self.update_status_label.setText("正在检查...")
            self.update_status_label.setStyleSheet("color: #2196F3; font-size: 11px;")
        
        try:
            manager = SchaleDataManager()
            new_full = manager.build_full_configs()
            config_dir = resource_path("configs", use_exe_dir_for_config=True)
            os.makedirs(config_dir, exist_ok=True)
            config_file = os.path.join(config_dir, "config.json")
            import json
            with open(config_file, 'r', encoding='utf-8') as f:
                current = json.load(f)

            current_preset = set(current.get('_preset_names', []))
            if not current_preset:
                current_preset = {k for k in current.keys() if not k.startswith('_')}

            new_names = set(new_full.keys())
            added_count = len(new_names - current_preset)

            needs_update = (new_names != current_preset)

            if needs_update:
                merged = {}
                merged.update(new_full)
                for name, conf in current.items():
                    if name.startswith('_'):
                        continue
                    if name not in new_names:
                        merged[name] = conf
                merged['_preset_names'] = list(new_names)
                if self.current_config:
                    merged['_last_config'] = self.current_config
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(merged, f, ensure_ascii=False, separators=(',', ':'))
                self.preset_names = new_names
                self.student_configs = {
                    name: {
                        k: set(v) if isinstance(v, list) else v
                        for k, v in conf.items()
                    }
                    for name, conf in merged.items() if not name.startswith('_')
                }
                self.update_config_combo()
                self.update_special_gifts_display()
                
                # 显示更新结果
                if silent:
                    self.statusBar().showMessage("预设已更新", 3000)
                else:
                    if hasattr(self, 'update_status_label'):
                        self.update_status_label.setText(f"已更新{added_count}条")
                        self.update_status_label.setStyleSheet("color: #4CAF50; font-size: 11px;")
                        # 3秒后自动清除消息
                        QTimer.singleShot(3000, lambda: self.update_status_label.setText(""))
                    self.statusBar().showMessage("预设已更新", 3000)
            else:
                # 显示已是最新
                if silent:
                    self.statusBar().showMessage("预设为最新", 3000)
                else:
                    if hasattr(self, 'update_status_label'):
                        self.update_status_label.setText("已是最新")
                        self.update_status_label.setStyleSheet("color: #4CAF50; font-size: 11px;")
                        # 3秒后自动清除消息
                        QTimer.singleShot(3000, lambda: self.update_status_label.setText(""))
                    self.statusBar().showMessage("预设为最新", 3000)
        except Exception as e:
            if not silent:
                if hasattr(self, 'update_status_label'):
                    self.update_status_label.setText(f"检查失败: {str(e)[:30]}")
                    self.update_status_label.setStyleSheet("color: #F44336; font-size: 11px;")
                    # 5秒后自动清除错误消息
                    QTimer.singleShot(5000, lambda: self.update_status_label.setText(""))
                self.statusBar().showMessage(f"检查更新失败: {e}", 3000)

    def save_config(self):
        self.config_manager.save_config()

    def save_inventory(self):
        self.config_manager.save_inventory()

    def save_all_configs(self):
        self.config_manager.save_all_configs()

    def load_config_from_file(self):
        self.config_manager.load_config_from_file()

    def load_last_config(self):
        self.config_manager.load_last_config()

    # 导入管理相关方法
    def paste_from_clipboard(self):
        self.import_manager.paste_from_clipboard()

    def import_from_file(self):
        self.import_manager.import_from_file()

    def import_preset_config(self):
        self.ui_components.show_preset_config_dialog()

    # UI组件相关方法
    def load_gifts(self):
        self.ui_components.load_gifts()

    def update_special_gifts_display(self):
        self.ui_components.update_special_gifts_display()

    # 核心计算逻辑
    def update_level(self, level):
        """更新等级"""
        self.current_level = level
        self.current_exp = 0
        self.exp_input.setValue(0)
        self.config_modified = True  # 标记配置已修改
        self.calculate_favor()

    def update_exp(self, exp):
        """更新经验"""
        self.current_exp = exp
        self.config_modified = True  # 标记配置已修改
        self.calculate_favor()

    def update_target_level(self, level):
        """更新目标等级"""
        self.target_level = level
        self.calculate_favor()

    def on_gift_quantity_changed(self):
        """礼物数量改变时自动计算"""
        # 礼物数量变化不再标记为学生配置修改，仅重新计算好感度
        # 清除之前的定时器，避免重复计算
        if hasattr(self, '_calculate_timer'):
            self._calculate_timer.stop()
        
        # 延迟计算，避免频繁计算
        self._calculate_timer = QTimer()
        self._calculate_timer.setSingleShot(True)
        self._calculate_timer.timeout.connect(self.calculate_favor)
        self._calculate_timer.start(300)  # 减少延迟时间到300ms

    def calculate_favor(self):
        """计算好感度"""
        if not hasattr(self, 'level_exp_cache') or not self.level_exp_cache:
            return

        # 获取当前等级的累计经验（使用缓存）
        current_cumulative_exp = self.level_exp_cache.get(self.current_level, 0)

        # total_exp = 达到当前等级的总经验 + 当前等级内经验 + 礼物经验
        total_exp = current_cumulative_exp + self.current_exp

        # 计算所有礼物的经验
        for gift_id, gift_info in self.gift_inputs.items():
            spinbox = gift_info['spinbox']
            checkbox = gift_info.get('checkbox')
            if (checkbox is not None and not checkbox.isChecked()) or spinbox is None or spinbox.value() <= 0:
                continue

            base_favor = gift_info['base_favor']
            actual_favor = self.get_actual_favor(gift_id, base_favor)
            total_exp += actual_favor * spinbox.value()

        # 使用二分查找找到目标等级
        target_level = self._find_target_level_binary(total_exp)

        # 计算结果显示
        result_text = f"当前状态: 等级 {self.current_level}, 经验 {self.current_exp}\n"
        result_text += f"使用礼物后获得经验: {total_exp - current_cumulative_exp - self.current_exp}\n"
        result_text += f"预计达到等级: {target_level}\n"

        # 到达目标等级起点所需经验（目标等级的0经验）
        target_start_required = self.level_exp_cache.get(min(max(self.target_level, 1), 100), 0)
        if self.target_level <= self.current_level:
            remaining_to_target_start = 0
            progress_percentage = 100.0
        else:
            remaining_to_target_start = max(0, target_start_required - total_exp)
            if target_start_required > 0:
                progress_percentage = min(100.0, (total_exp / target_start_required) * 100.0)
            else:
                progress_percentage = 100.0
        result_text += f"达到目标等级 {self.target_level} 还需: {remaining_to_target_start} ({progress_percentage:.1f}%)\n"

        # 检查是否还有下一等级
        if target_level < 100:
            next_level_exp = self.level_exp_cache.get(target_level + 1)
            if next_level_exp is not None:
                remaining_exp = next_level_exp - total_exp
                result_text += f"升级到 {target_level + 1} 级还需要经验: {remaining_exp}"
            else:
                result_text += "无下一等级数据"
        else:
            result_text += "已达到最高等级"

        self.result_text.setPlainText(result_text)

    def on_toggle_select_all(self, state):
        """批量：勾选/取消全部礼物"""
        checked = state == Qt.Checked
        # 互斥：勾选“全部”时取消“喜好礼物”
        if checked and hasattr(self, 'select_preferred_checkbox'):
            self.select_preferred_checkbox.blockSignals(True)
            self.select_preferred_checkbox.setChecked(False)
            self.select_preferred_checkbox.blockSignals(False)
        for gift_info in self.gift_inputs.values():
            cb = gift_info.get('checkbox')
            if cb is not None:
                cb.blockSignals(True)
                cb.setChecked(checked)
                cb.blockSignals(False)
        self.calculate_favor()

    def on_toggle_select_preferred(self, state):
        """批量：勾选喜好礼物（SR实际好感!=20；SSR实际好感!=120）"""
        checked = state == Qt.Checked
        # 互斥：勾选“喜好礼物”时取消“全部”
        if checked and hasattr(self, 'select_all_checkbox'):
            self.select_all_checkbox.blockSignals(True)
            self.select_all_checkbox.setChecked(False)
            self.select_all_checkbox.blockSignals(False)
        if not checked:
            # 取消“喜好礼物”时，清空所有礼物的勾选，同时取消“勾选全部”
            if hasattr(self, 'select_all_checkbox'):
                self.select_all_checkbox.blockSignals(True)
                self.select_all_checkbox.setChecked(False)
                self.select_all_checkbox.blockSignals(False)
            for gift_info in self.gift_inputs.values():
                cb = gift_info.get('checkbox')
                if cb is not None:
                    cb.blockSignals(True)
                    cb.setChecked(False)
                    cb.blockSignals(False)
            self.calculate_favor()
            return

        # 勾选：仅勾选喜好礼物
        for gift_id, gift_info in self.gift_inputs.items():
            cb = gift_info.get('checkbox')
            if cb is None:
                continue
            base_favor = gift_info['base_favor']
            # 使用礼物稀有度判断SR/SSR
            rarity = None
            if hasattr(self, 'gift_rarity'):
                rarity = str(self.gift_rarity.get(gift_id, '')).upper()
            actual = self.get_actual_favor(gift_id, base_favor)

            is_preferred = False
            if rarity in ('SR', '2'):
                # SR：实际好感不是20都算喜好（40/60/80）
                is_preferred = actual != 20
            elif rarity in ('SSR', '3'):
                # SSR：实际好感不是120都算喜好（60/180/240等）
                is_preferred = actual != 120

            cb.blockSignals(True)
            cb.setChecked(is_preferred)
            cb.blockSignals(False)

        self.calculate_favor()
    
    def _find_target_level_binary(self, total_exp):
        """使用二分查找找到目标等级"""
        left, right = 0, len(self.level_list) - 1
        target_level = self.current_level
        
        while left <= right:
            mid = (left + right) // 2
            level_num, required_exp = self.level_list[mid]
            
            if required_exp <= total_exp:
                target_level = level_num
                left = mid + 1
            else:
                right = mid - 1
        
        return target_level

    def get_actual_favor(self, gift_id, base_favor):
        """获取礼物的实际好感度"""
        def _is_sr(gid):
            r = None
            if hasattr(self, 'gift_rarity'):
                r = self.gift_rarity.get(gid)
            if r is None:
                return False
            rs = str(r).upper()
            if rs in ('SR',):
                return True
            try:
                return int(rs) == 2
            except Exception:
                return False
        # 缓存当前配置状态，避免重复查找
        if not hasattr(self, '_cached_config_state'):
            self._cached_config_state = None
            self._cached_config = None
            self._cached_is_crossover = False
        
        # 检查配置是否发生变化
        if self._cached_config_state != self.current_config:
            self._cached_config_state = self.current_config
            if self.current_config and self.current_config in self.student_configs:
                self._cached_config = self.student_configs[self.current_config]
                self._cached_is_crossover = self._cached_config.get('is_crossover_student', False)
            else:
                self._cached_config = None
                self._cached_is_crossover = False

        # 联动学生特殊处理
        if self._cached_is_crossover:
            return 20 if gift_id == 100008 else base_favor

        # 选择盒（100008）：仅依据 SR 礼物最高档映射 80>60>40；SSR 不计入该判断
        if gift_id == 100008:
            if self._cached_config:
                level80 = self._cached_config.get('level80_gifts', set())
                level60 = self._cached_config.get('level60_gifts', set())
                level40 = self._cached_config.get('level40_gifts', set())
                has_sr80 = any(_is_sr(gid) for gid in level80)
                has_sr60 = any(_is_sr(gid) for gid in level60)
                has_sr40 = any(_is_sr(gid) for gid in level40)
                if has_sr80:
                    return 80
                if has_sr60:
                    return 60
                if has_sr40:
                    return 40
                return 20
            return base_favor

        # 没有配置时直接返回基础好感度
        if not self._cached_config:
            return base_favor

        # 特殊喜好礼物处理
        if base_favor == 20:
            if gift_id == 5999:
                return 60
            if gift_id in self._cached_config.get('level80_gifts', set()):
                return 80
            elif gift_id in self._cached_config.get('level60_gifts', set()):
                return 60
            elif gift_id in self._cached_config.get('level40_gifts', set()):
                return 40
        elif base_favor == 120:
            if gift_id in self._cached_config.get('level240_gifts', set()):
                return 240
            elif gift_id in self._cached_config.get('level180_gifts', set()):
                return 180

        return base_favor

    def on_crossover_student_toggled(self, state):
        """处理联动学生复选框切换"""
        is_crossover = state == Qt.Checked
        # 启用/禁用配置特殊礼物按钮
        self.config_gifts_btn.setEnabled(not is_crossover)

        # 如果没有当前配置，仍然需要重新计算
        if not self.current_config or self.current_config not in self.student_configs:
            # 重新计算以反映联动状态变化
            self.calculate_favor()
            return

        config = self.student_configs[self.current_config]

        if is_crossover:
            # 保存当前特殊喜好到配置的临时储存，然后清空以实现"全部按基础好感"效果
            config['_previous_special_gifts'] = {
                'level40_gifts': config.get('level40_gifts', set()).copy(),
                'level60_gifts': config.get('level60_gifts', set()).copy(),
                'level180_gifts': config.get('level180_gifts', set()).copy(),
                'level240_gifts': config.get('level240_gifts', set()).copy()
            }
            config['level40_gifts'] = set()
            config['level60_gifts'] = set()
            config['level180_gifts'] = set()
            config['level240_gifts'] = set()
        else:
            # 恢复之前保存的特殊喜好（如果有）
            if '_previous_special_gifts' in config:
                config['level40_gifts'] = config['_previous_special_gifts'].get('level40_gifts', set())
                config['level60_gifts'] = config['_previous_special_gifts'].get('level60_gifts', set())
                config['level180_gifts'] = config['_previous_special_gifts'].get('level180_gifts', set())
                config['level240_gifts'] = config['_previous_special_gifts'].get('level240_gifts', set())
                del config['_previous_special_gifts']  # 删除临时储存

        # **关键**：把 is_crossover 状态写回当前 config，这样保存/加载时能保持状态一致
        config['is_crossover_student'] = is_crossover

        # 更新显示与计算
        self.update_special_gifts_display()
        self.calculate_favor()

        # 标记为修改
        self.config_modified = True

    def configure_special_gifts(self):
        """配置特殊喜好礼物"""
        try:
            if not self.current_config:
                QMessageBox.warning(self, "警告", "请先创建或选择一个学生!")
                return

            config = self.student_configs.get(self.current_config, {})
            if config.get('is_crossover_student', False):
                QMessageBox.information(self, "提示", "联动学生无法配置特殊喜好礼物。")
                return

            print(f"打开特殊喜好配置对话框，当前配置: {self.current_config}")
            dialog = GiftConfigDialog(self.gifts_data, self.current_config, self)
            print("对话框创建成功")
            
            result = dialog.exec_()
            print(f"对话框返回结果: {result}")
            
            if result == QDialog.Accepted:
                selected_40, selected_60, selected_80, selected_180, selected_240 = dialog.get_selected_gifts()
                print(f"获取到选择的礼物: 40={len(selected_40)}, 60={len(selected_60)}, 80={len(selected_80)}, 180={len(selected_180)}, 240={len(selected_240)}")

                config = self.student_configs[self.current_config]
                config['level40_gifts'] = selected_40
                config['level60_gifts'] = selected_60
                config['level80_gifts'] = selected_80
                config['level180_gifts'] = selected_180
                config['level240_gifts'] = selected_240

                self.config_modified = True

                self.update_special_gifts_display()
                self.calculate_favor()
                print("特殊喜好配置完成")
        except Exception as e:
            print(f"配置特殊喜好礼物时发生错误: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "错误", f"配置特殊喜好礼物时发生错误:\n{str(e)}")

def main():
    # 设置高DPI支持
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # 使用Fusion样式

    window = FavorCalculator()
    window.show()

    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
