#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import requests
import os
from typing import Dict, List, Set, Optional
from data_models import load_csv_data
from utils import resource_path

class SchaleDataManager:
    def __init__(self, cache_dir: str = None):
        self.students_url = "https://schaledb.com/data/cn/students.min.json"
        self.items_url = "https://schaledb.com/data/cn/items.min.json"
        self.config_url = "https://schaledb.com/data/config.min.json"
        
        if cache_dir is None:
            cache_dir = os.path.join(os.path.expanduser("~"), ".shigureai", "cache")
        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)
        
        self.students_data = None
        self.items_data = None
        self.config_data = None
        self.common_favor_item_tags = []
    
    def download_file(self, url: str, filename: str) -> bool:
        try:
            response = requests.get(url, timeout=30)
            if response.status_code == 200:
                file_path = os.path.join(self.cache_dir, filename)
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(response.text)
                return True
        except Exception as e:
            print(f"下载 {url} 失败: {e}")
        return False
    
    def load_from_cache(self, filename: str) -> Optional[dict]:
        file_path = os.path.join(self.cache_dir, filename)
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"读取缓存 {file_path} 失败: {e}")
        return None
    
    def load_all_data(self, force_refresh: bool = False):
        students_file = "students.min.json"
        items_file = "items.min.json"
        config_file = "config.min.json"
        
        if force_refresh or self.load_from_cache(students_file) is None:
            print(f"正在下载学生信息...")
            self.download_file(self.students_url, students_file)
        
        if force_refresh or self.load_from_cache(items_file) is None:
            print(f"正在下载物品信息...")
            self.download_file(self.items_url, items_file)
        
        if force_refresh or self.load_from_cache(config_file) is None:
            print(f"正在下载配置信息...")
            self.download_file(self.config_url, config_file)
        
        self.students_data = self.load_from_cache(students_file)
        self.items_data = self.load_from_cache(items_file)
        self.config_data = self.load_from_cache(config_file)
        
        if self.config_data:
            self.common_favor_item_tags = self.config_data.get("CommonFavorItemTags", [])
    
    def get_student_gift_preferences(self, student_id: int) -> Dict[str, any]:
        if not self.students_data or str(student_id) not in self.students_data:
            return {}
        
        student = self.students_data[str(student_id)]
        
        favor_item_tags = student.get("FavorItemTags", [])
        favor_item_unique_tags = student.get("FavorItemUniqueTags", [])
        max_gift_tags_limit = student.get("MaxGiftTags", None)
        base_max = len(favor_item_tags) + len(favor_item_unique_tags)
        max_gift_tags = base_max if not isinstance(max_gift_tags_limit, int) else min(base_max, max_gift_tags_limit)
        all_tags = set(favor_item_tags) | set(favor_item_unique_tags)
        
        matching_gifts = []
        
        if self.items_data:
            for item_id, item in self.items_data.items():
                if not isinstance(item, dict):
                    continue
                
                item_tags = item.get("FavorItemTags", [])
                item_unique_tags_raw = item.get("FavorItemUniqueTags", [])
                if isinstance(item_unique_tags_raw, str):
                    item_unique_tags = {item_unique_tags_raw}
                else:
                    item_unique_tags = set(item_unique_tags_raw or [])
                try:
                    item_rarity = int(item.get("Rarity", 0))
                except Exception:
                    item_rarity = 0

                bonus_threshold = item_rarity - 3

                tag_matches = len(set(item_tags) & set(favor_item_tags))
                unique_matches = len(item_unique_tags & set(favor_item_unique_tags))
                common_matches = len(set(item_tags) & set(self.common_favor_item_tags))
                matches = min(tag_matches + unique_matches + common_matches, max_gift_tags)
                
                if matches > bonus_threshold:
                    matching_gifts.append({
                        "item_id": int(item_id),
                        "name": item.get("Name", ""),
                        "rarity": item_rarity,
                        "matches": matches,
                        "bonus_threshold": bonus_threshold,
                        "has_bonus": matches > bonus_threshold
                    })
        
        return {
            "student_id": student_id,
            "name": student.get("Name", ""),
            "favor_item_tags": favor_item_tags,
            "favor_item_unique_tags": favor_item_unique_tags,
            "matching_gifts": matching_gifts,
            "total_matching": len(matching_gifts)
        }
    
    def get_all_students_list(self) -> List[Dict[str, any]]:
        if not self.students_data:
            return []
        
        students = []
        for student_id, student_data in self.students_data.items():
            if not isinstance(student_data, dict):
                continue
            
            students.append({
                "id": int(student_id),
                "name": student_data.get("Name", ""),
                "name_en": student_data.get("DevName", ""),
                "school": student_data.get("School", ""),
                "path_name": student_data.get("PathName", ""),
                "is_released": student_data.get("IsReleased", [True, True, True])[2] if isinstance(student_data.get("IsReleased"), list) and len(student_data.get("IsReleased")) > 2 else False
            })
        
        return sorted(students, key=lambda x: x["id"])

    def _extract_item_tags(self, item: dict) -> Set[str]:
        tags = set()
        for k, v in item.items():
            if isinstance(k, str) and ("tag" in k.lower() or "category" in k.lower() or "type" in k.lower()):
                if v is None:
                    continue
                if isinstance(v, list):
                    for t in v:
                        t = str(t).strip()
                        if t:
                            tags.add(t)
                else:
                    t = str(v).strip()
                    if t:
                        tags.add(t)
        return tags

    def build_full_configs(self) -> Dict[str, Dict[str, List[int]]]:
        self.load_all_data(False)
        gifts_csv = load_csv_data(resource_path('giftID.csv'))
        gift_ids = set(int(row['ID']) for _, row in gifts_csv.iterrows())

        item_map = {}
        for key, item in (self.items_data or {}).items():
            if not isinstance(item, dict):
                continue
            item_id = item.get('Id', None)
            if item_id is None:
                try:
                    item_id = int(key)
                except Exception:
                    continue
            if item_id in gift_ids:
                item_map[item_id] = item

        all_configs: Dict[str, Dict[str, List[int]]] = {}

        # 直接遍历所有学生数据，不进行 is_released 过滤
        if not self.students_data:
            return all_configs
        
        for student_id_str, student_data in self.students_data.items():
            if not isinstance(student_data, dict):
                continue
            
            try:
                student_id = int(student_id_str)
            except (ValueError, TypeError):
                continue
            prefs = self.get_student_gift_preferences(student_id)
            stu_tags = set((prefs.get('favor_item_tags') or []) + (prefs.get('favor_item_unique_tags') or []))

            level40: Set[int] = set()
            level60: Set[int] = set()
            level80: Set[int] = set()
            level180: Set[int] = set()
            level240: Set[int] = set()

            for gid, item in item_map.items():
                rarity = item.get('Rarity', None)
                tags = self._extract_item_tags(item)
                inter = stu_tags & tags
                score = len(inter)

                if gid == 5996:
                    level240.add(gid)
                    continue
                if gid == 5997:
                    level240.add(gid)
                    continue
                if gid == 5999:
                    continue

                if rarity in ('SR', 2, '2'):
                    if score >= 3:
                        level80.add(gid)
                    elif score == 2:
                        level60.add(gid)
                    elif score == 1:
                        level40.add(gid)
                elif rarity in ('SSR', 3, '3'):
                    if score >= 2:
                        level240.add(gid)
                    elif score == 1:
                        level180.add(gid)

            if 100008 in item_map:
                if level80:
                    # 选择盒取SR最高档（80>60>40）
                    level80.add(100008)
                elif level60:
                    level60.add(100008)
                elif level40:
                    level40.add(100008)

            # 从 prefs 或 student_data 获取学生名称
            student_name = prefs.get('name') or student_data.get('Name', f'学生{student_id}')
            if not student_name:
                continue  # 跳过没有名称的学生
            
            all_configs[student_name] = {
                'level20_gifts': [],
                'level40_gifts': sorted(list(level40)),
                'level60_gifts': sorted(list(level60)),
                'level80_gifts': sorted(list(level80)),
                'level120_gifts': [],
                'level180_gifts': sorted(list(level180)),
                'level240_gifts': sorted(list(level240)),
                'is_crossover_student': False
            }

        return all_configs
    
    def export_student_configs(self, output_file: str = None):
        if not self.students_data:
            print("未加载学生数据")
            return {}
        
        all_configs = {}
        
        for student_id, student_data in self.students_data.items():
            if not isinstance(student_data, dict):
                continue
            
            # 移除 is_released 过滤，包含所有学生
            try:
                student_id_int = int(student_id)
            except (ValueError, TypeError):
                continue
            
            prefs = self.get_student_gift_preferences(student_id_int)
            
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
            
            config_name = student_data.get("Name", f"学生{student_id}")
            all_configs[config_name] = {
                "level20_gifts": level20_gifts,
                "level40_gifts": level40_gifts,
                "level60_gifts": level60_gifts,
                "level120_gifts": level120_gifts,
                "level180_gifts": level180_gifts,
                "level240_gifts": level240_gifts,
                "is_crossover_student": False
            }
        
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(all_configs, f, ensure_ascii=False, indent=2)
            print(f"已导出配置到 {output_file}")
        
        return all_configs

