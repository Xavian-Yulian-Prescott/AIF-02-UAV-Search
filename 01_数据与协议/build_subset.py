"""AIF-02 M1: RefDrone + VisDrone2019-DET deterministic benchmark builder.

Reads locally downloaded raw archives from `01_数据与协议/raw_downloads/`:
  - RefDrone_train_mdetr.json (corpus statistics & hash verification)
  - RefDrone_val_mdetr.json   (mve_30 source pool)
  - RefDrone_test_mdetr.json  (full_eval & no_target source pool)
  - VisDrone2019-DET-val.zip
  - VisDrone2019-DET-test-dev.zip

Outputs strictly inside `01_数据与协议/`:
  - dataset_manifest.json (contract v2)
  - images/i0001.jpg ...  (exact original VisDrone JPEG bytes, neutral names)
  - thumbs/i0001.jpg ...  (width <= 1280px, JPEG quality 80, neutral names)
  - qa_gt_preview/*.jpg   (annotated GT bounding-box inspection previews)

Usage:
  python 01_数据与协议/build_subset.py --dump-selected   # inspect selected captions
  python 01_数据与协议/build_subset.py                   # build full benchmark & validate
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import re
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
RAW_DIR = HERE / "raw_downloads"
IMAGES_DIR = HERE / "images"
THUMBS_DIR = HERE / "thumbs"
QA_DIR = HERE / "qa_gt_preview"
MANIFEST_PATH = HERE / "dataset_manifest.json"

sys.path.insert(0, str(REPO_ROOT / "02_实验代码与结果"))
from policy import validate_splits  # noqa: E402

SEED = 2026
THUMB_MAX_WIDTH = 1280
THUMB_QUALITY = 80
MULTI_DISTRACTOR_MIN_SAME_CLASS = 5

QUOTAS = {
    "mve_30": {"fine_attribute": 10, "spatial_relation": 10, "multi_distractor": 10},
    "full_eval": {
        "fine_attribute": 50,
        "spatial_relation": 50,
        "composite": 50,
        "multi_distractor": 50,
    },
    "no_target": {"no_target": 33},
}

# Verified 1-indexed VisDrone2019-DET class IDs used in RefDrone annotations.
# Note: RefDrone JSON `categories` header lists 0-indexed IDs (0..10), whereas
# actual `annotations[].category_id` strings match VisDrone raw txt IDs (1..10).
VISDRONE_CLASSES = {
    1: "pedestrian",
    2: "people",
    3: "bicycle",
    4: "car",
    5: "van",
    6: "truck",
    7: "tricycle",
    8: "awning-tricycle",
    9: "bus",
    10: "motor",
}

EXPECTED_FILES = {
    "RefDrone_train_mdetr.json": "cfe7222234b2c9fd95a184102561cb790ca9ab3913bd71bf809d1eb0f7e08000",
    "RefDrone_val_mdetr.json": "7a1563d238500446b0886ddbe541b0401667a978df89f377659c7d7df69d54aa",
    "RefDrone_test_mdetr.json": "b670d85d6b3c44120deaec4e66f481b1a63d2f638411542e865512b57626d4cc",
    "VisDrone2019-DET-val.zip": "abeea063037e5d20398837deb11084e652402a34ddf4f207bdf541a6f2a35ef9",
    "VisDrone2019-DET-test-dev.zip": "b28a94b06dfd9e36ce77ff8155fb82b9d2c030f198a76105933bd56c6ea6a68d",
}

# Pre-registered deterministic text rules (independent of model output or visual appeal).
PLURAL_HEAD_RE = re.compile(
    r"^\s*the\s+(?:[\w-]+\s+){0,2}"
    r"(cars|vans|trucks|buses|bicycles|bikes|motorcycles|motors|scooters|"
    r"tricycles|awning-tricycles|pedestrians|people|persons|vehicles|riders|"
    r"cyclists|taxis|suvs|sedans|motorbikes|bridges)\b",
    re.I,
)
PLURAL_VERB_RE = re.compile(r"^\s*the\s+(?:[\w-]+\s+){1,3}(?:are|were|have)\b", re.I)

LANDMARK_SPLIT_RE = re.compile(
    r"\b(?:near|next\s+to|beside|adjacent\s+to|opposite|across\s+from|"
    r"in\s+front\s+of|behind|under|underneath|alongside|by\s+the\s+building|"
    r"parked\s+near|parks\s+near)\b",
    re.I,
)
COLOR_RE = re.compile(
    r"\b(white|black|red|blue|green|yellow|silver|gray|grey|brown|orange|pink|"
    r"purple|dark|light|bright|beige|gold|golden|tan|maroon|navy|cyan|teal|khaki|"
    r"blue-clad|red-clad|white-clad|black-clad|green-clad|yellow-clad|"
    r"colorful|multicolor)\b",
    re.I,
)
PART_ATTR_RE = re.compile(
    r"\b(backpack|bag|hat|cap|helmet|glasses|clothing|clothes|shirt|t-shirt|pants|"
    r"jeans|shorts|dress|skirt|coat|jacket|vest|hoodie|sweater|scarf|uniform|"
    r"license\s+plate|plate|oval\s+structure|cargo|container|trailer|flatbed|"
    r"covered\s+cargo|headlights?|taillights?|lights?\s+on|banner|logo|stripes?|"
    r"striped|plaid|stroller|wheelchair|umbrella|basket|rack|awning-tricycle|"
    r"carrying\s+\w+|pushing\s+\w+|pulling\s+\w+|loaded|towing|damaged|sunroof|"
    r"long\s+shadow|casting\s+a\s+long\s+shadow|wearing\s+\w+)\b",
    re.I,
)
SPATIAL_RE = re.compile(
    r"\b(left|right|top|bottom|upper|lower|middle|center|centre|central\s+area|"
    r"corner|quadrant|front|behind|ahead|below|near|next\s+to|beside|adjacent|"
    r"between|among|in\s+front\s+of|opposite|across|along|closest|nearest|"
    r"farthest|furthest|intersection|junction|crosswalk|sidewalk|curb|bridge|"
    r"overpass|underpass|under|median|divider|side\s+by\s+side|side\s+of|"
    r"sides\s+of|surrounded|row|line|edge|foreground|background|far\s+right|"
    r"far\s+left|center-left|center-right|further\s+down|trees|building|"
    r"buildings|bus\s+stop|traffic\s+light|bicycle|sign|wall|gate|fence|canopy|"
    r"stalls|entrance|exit|towards|toward|middle\s+section|elevated\s+highway|"
    r"elevated\s+road|elevated\s+roadway|viaduct|off-ramp|ramp|tracks?)\b",
    re.I,
)
ACTION_RE = re.compile(
    r"\b(walking|walks|running|runs|riding|rides|driving|drives|moving|moves|"
    r"turning|turns|crossing|crosses|standing|stands|sitting|sits|parked|parks|"
    r"park|stopped|waiting|waits|carrying|pushing|pulling|holding|traveling|"
    r"travelling|travels|travel|navigating|navigate|heading|entering|exiting|"
    r"passing|making\s+a\s+turn)\b",
    re.I,
)

# Faithful, reviewed Chinese translations keyed by "orig_split:orig_image_id".
# Must stay strictly faithful to `query_en` without adding absent clues.
QUERY_ZH: dict[str, str] = {
    # --- full_eval / composite (50) ---
    "test:2522": "驶入匝道并下高架桥的白色汽车。",
    "test:2114": "停在画面右侧的绿色三轮车。",
    "test:3170": "停在画面顶部边缘附近的白色汽车。",
    "test:1217": "沿街道停在建筑物前方的蓝色卡车。",
    "test:3272": "位于建筑物与立交桥附近的白色汽车。",
    "test:2536": "停在画面左下角附近的蓝色公交车。",
    "test:3295": "沿道路行驶的白色汽车。",
    "test:1051": "行驶在路口附近的绿色公交车。",
    "test:1334": "停在建筑物附近的黄色卡车。",
    "test:1174": "停在建筑物附近的白色厢式货车。",
    "test:1838": "停在墙边的白色卡车。",
    "test:3431": "位于有轨电车轨道上的蓝黑公交车。",
    "test:1613": "在弯曲匝道上行驶的绿色公交车。",
    "test:1640": "在路口附近行走的黑衣行人。",
    "test:267": "位于画面右上角的白色厢式货车。",
    "test:1652": "停在房屋附近的黄色汽车。",
    "test:1402": "行驶在高架公路桥上的红色卡车。",
    "test:303": "位于道路中央的白色汽车。",
    "test:1940": "位于高架铁路施工区下方路口附近的黑色汽车。",
    "test:2788": "沿主干道行驶的绿色公交车。",
    "test:1408": "沿主干道行驶的绿色公交车。",
    "test:2774": "位于路口右侧的黄色公交车。",
    "test:698": "从匝道向左转的黄色跑车。",
    "test:2924": "停在画面底部附近的红色汽车。",
    "test:3269": "位于中间车道的黄色汽车。",
    "test:1744": "位于上方道路上的黑色卡车。",
    "test:2131": "停在居民楼附近路边的红色汽车。",
    "test:243": "位于画面右侧道路上的蓝色公交车。",
    "test:2656": "在多层道路下层行驶的白色厢式货车。",
    "test:2435": "在街道左侧行驶的黄色公交车。",
    "test:1118": "位于道路左侧的蓝色卡车。",
    "test:320": "位于左侧道路附近的白色厢式货车。",
    "test:2071": "位于水域附近的黄色公交车。",
    "test:2607": "停在画面中右侧附近的红色卡车。",
    "test:1980": "在道路右侧行驶的黑色汽车。",
    "test:3084": "位于人行天桥附近的蓝色卡车。",
    "test:2098": "沿画面中部道路行驶的蓝色卡车。",
    "test:2729": "停在右下角附近的红色汽车。",
    "test:376": "在路口等待的白色厢式货车。",
    "test:141": "位于画面底部附近的绿色公交车。",
    "test:277": "沿道路行驶的白色公交车。",
    "test:298": "位于下层道路的红色出租车。",
    "test:326": "位于画面顶部中央的白色卡车。",
    "test:2597": "沿公路行驶的绿色公交车。",
    "test:1333": "位于画面底部的红色摩托车。",
    "test:1764": "位于画面中心附近的蓝色公交车。",
    "test:2056": "停在已停车辆旁边的蓝色三轮车。",
    "test:2224": "位于楼梯附近的黑衣行人。",
    "test:1073": "位于公交站旁边的蓝色公交车。",
    "test:652": "停在画面左侧的黄色汽车。",
    # --- full_eval / fine_attribute (50) ---
    "test:1431": "停在住宅区周围的红色汽车。",
    "test:1341": "位于主干道上的蓝色公交车。",
    "test:1068": "道路上的黑色汽车。",
    "test:2366": "位于施工工地的白色卡车。",
    "test:2294": "在公交专用道行驶的黑色公交车。",
    "test:2508": "位于主干道上的红色卡车。",
    "test:1517": "在弯曲道路上行驶的白色汽车。",
    "test:3365": "在道路上移动的黄色公交车。",
    "test:2917": "位于主干道上的黑色汽车。",
    "test:2967": "画面中的黑蓝相间公交车。",
    "test:900": "在主干道行驶的蓝色公交车。",
    "test:1053": "位于画面偏左下位置的黑衣行人。",
    "test:809": "画面中的蓝色公交车。",
    "test:262": "位于道路上的绿色公交车。",
    "test:2322": "运载牲畜的蓝色卡车。",
    "test:2749": "在道路上行驶的白色公交车。",
    "test:1611": "停在有顶步道下的蓝色带篷三轮车。",
    "test:2152": "位于路口左侧的蓝色带篷三轮车。",
    "test:771": "位于道路上的红色卡车。",
    "test:1651": "停在站台旁的黄白相间有轨电车。",
    "test:2973": "位于画面中左侧附近的红色带篷三轮车。",
    "test:1274": "位于道路上的白色厢式货车。",
    "test:1739": "在公路上行驶的红色公交车。",
    "test:1580": "位于画面顶部中央、车灯明亮的移动车辆。",
    "test:466": "在巷道中间移动的绿色带篷三轮车。",
    "test:186": "在主干道上行驶的红色跑车。",
    "test:1203": "在道路上行驶的红色汽车。",
    "test:2944": "在道路上行驶的蓝色公交车。",
    "test:1782": "位于画面中部的红衣行人。",
    "test:3002": "位于道路上的绿色汽车。",
    "test:1817": "停在路边的白色厢式货车。",
    "test:3200": "停在指定区域的红色卡车。",
    "test:641": "停在屋顶停车场的红色车辆。",
    "test:1161": "红色带篷三轮车。",
    "test:1590": "位于画面底部中央、货箱有遮盖的卡车。",
    "test:2172": "位于道路上的白色公交车。",
    "test:1141": "位于道路上的黄色汽车。",
    "test:1424": "在立交桥上行驶的白色公交车。",
    "test:1524": "前景中非常醒目、拖有绿色集装箱挂车的蓝色卡车。",
    "test:2914": "停在住宅区各处的蓝色汽车。",
    "test:1092": "位于道路上的黄色汽车。",
    "test:1842": "在主干道上行驶的白色汽车。",
    "test:1063": "画面中的黄色汽车。",
    "test:1895": "位于主干道上的白色厢式货车。",
    "test:2533": "位于道路上的白色公交车。",
    "test:1756": "位于道路尽头的蓝色卡车。",
    "test:1490": "在主干道上行驶的红色汽车。",
    "test:2820": "在道路上行驶的黄色公交车。",
    "test:1802": "位于道路上的蓝色公交车。",
    "test:510": "在最右侧车道行驶的红色汽车。",
    # --- full_eval / multi_distractor (50) ---
    "test:597": "位于路口中的黑色摩托车。",
    "test:1460": "位于道路上的公交车。",
    "test:1525": "位于加油站附近的汽车。",
    "test:674": "在画面右侧移动的厢式货车。",
    "test:2446": "在画面右下方移动的厢式货车。",
    "test:475": "停在画面中右侧附近的红色卡车。",
    "test:2691": "位于路口附近的蓝色汽车。",
    "test:1208": "停在建筑物旁小停车场内的蓝色汽车。",
    "test:2940": "正在左转的白色汽车。",
    "test:1913": "在画面底部中央附近移动的汽车。",
    "test:3053": "位于画面中心附近的汽车。",
    "test:2764": "位于画面右侧公交车前方的汽车。",
    "test:1087": "位于左下角的白色汽车。",
    "test:248": "位于画面中心附近的绿衣行人。",
    "test:1686": "位于画面底部偏中附近的汽车。",
    "test:951": "停在屋顶停车场的红色汽车。",
    "test:1917": "停在右侧停车场的红色汽车。",
    "test:1620": "离画面左下角最近的汽车。",
    "test:2737": "位于画面左下附近的汽车。",
    "test:2839": "位于道路上的汽车。",
    "test:1964": "在主干道上转弯的黄色车辆。",
    "test:2269": "位于画面右侧附近的厢式货车。",
    "test:2092": "位于公路上的蓝色公交车。",
    "test:1417": "位于画面右下角附近的厢式货车。",
    "test:990": "位于画面右下角附近的公交车。",
    "test:1748": "位于轨道尽头的黑色有轨电车。",
    "test:1328": "沿道路行驶的红色汽车。",
    "test:2363": "位于画面最右侧的汽车。",
    "test:1106": "位于道路右侧的卡车。",
    "test:193": "位于画面底部附近中间车道的汽车。",
    "test:740": "正在路口转弯的汽车。",
    "test:479": "沿街道停放的蓝色汽车。",
    "test:499": "运载牛群的蓝色卡车。",
    "test:3097": "位于大桥中心附近的红色汽车。",
    "test:3403": "位于画面最右侧的汽车。",
    "test:529": "位于建筑物前方的白色汽车。",
    "test:3195": "位于画面左上角附近的汽车。",
    "test:164": "位于左下角附近的白色公交车。",
    "test:225": "位于画面左下角附近的汽车。",
    "test:2327": "位于左下角附近的蓝色汽车。",
    "test:2137": "沿路边停放的摩托车。",
    "test:1874": "位于公交站旁边的蓝色公交车。",
    "test:1279": "位于画面最右侧的汽车。",
    "test:2130": "停在画面中心附近的白色汽车。",
    "test:1449": "停在画面中心附近的蓝色卡车。",
    "test:3414": "位于画面中右侧的汽车。",
    "test:68": "穿过路口的黑色汽车。",
    "test:949": "经过黄色网格线的黄色公交车。",
    "test:758": "位于加油站内的公交车。",
    "test:2861": "停在亮灯窗户建筑物附近的卡车。",
    # --- full_eval / spatial_relation (50) ---
    "test:878": "位于画面右侧的公交车。",
    "test:1551": "位于画面中部的厢式货车。",
    "test:2704": "停在画面右侧的厢式货车。",
    "test:2135": "停在画面顶部中央附近的厢式货车。",
    "test:2948": "位于公路中间车道的公交车。",
    "test:1711": "停在画面底部中央附近的厢式货车。",
    "test:3376": "位于画面顶部附近的公交车。",
    "test:896": "位于画面中心附近的公交车。",
    "test:2472": "位于画面中心附近的卡车。",
    "test:355": "位于画面偏底部中央位置的厢式货车。",
    "test:2831": "位于画面顶部中央的公交车。",
    "test:523": "在画面右侧道路上行驶的汽车。",
    "test:286": "停在画面中左侧的厢式货车。",
    "test:832": "位于画面顶部中央附近的汽车。",
    "test:667": "位于画面右上角附近的公交车。",
    "test:706": "位于画面右下角的公交车。",
    "test:392": "位于道路左侧的公交车。",
    "test:3206": "位于画面顶部中央附近的公交车。",
    "test:1830": "位于画面底部中央附近的厢式货车。",
    "test:2557": "位于画面顶部中央的卡车。",
    "test:1442": "位于画面偏右上方一侧的公交车。",
    "test:2679": "停在画面右侧的厢式货车。",
    "test:1582": "在画面中右侧道路上行驶的厢式货车。",
    "test:2680": "位于画面右下角附近的公交车。",
    "test:2250": "位于照明良好区域附近的汽车。",
    "test:576": "位于中右侧附近的摩托车。",
    "test:1558": "在画面左侧移动的厢式货车。",
    "test:1183": "位于画面偏右上位置的公交车。",
    "test:1720": "位于画面顶部中央附近的行人。",
    "test:916": "位于画面偏上方一侧的厢式货车。",
    "test:1959": "位于画面左上角附近的公交车。",
    "test:3360": "位于画面左下角附近的卡车。",
    "test:3016": "停在画面顶部中央附近的汽车。",
    "test:1511": "位于中心略偏上位置的卡车。",
    "test:2458": "停在画面右下角的厢式货车。",
    "test:2925": "位于画面顶部中央附近的公交车。",
    "test:1288": "位于画面左边缘附近的公交车。",
    "test:539": "位于画面左下角附近的汽车。",
    "test:2319": "位于画面顶部中央附近的卡车。",
    "test:1004": "在中间车道行驶的卡车。",
    "test:112": "位于画面右下角附近的公交车。",
    "test:1498": "停在画面中左侧的公交车。",
    "test:2170": "位于画面底部中央附近的摩托车。",
    "test:1562": "位于公路中部的公交车。",
    "test:2898": "位于画面右侧的卡车。",
    "test:965": "位于画面底部中央的卡车。",
    "test:2681": "位于画面底部中央附近的汽车。",
    "test:468": "位于画面底部中央的厢式货车。",
    "test:1267": "位于画面右上角附近的公交车。",
    "test:182": "位于画面底部中央附近的汽车。",
    # --- mve_30 / fine_attribute (10) ---
    "val:1047": "身穿亮色衣物沿街道中央骑行的骑车人。",
    "val:1094": "位于画面右下角、红色且车顶有椭圆形结构的带篷三轮车。",
    "val:378": "位于画面顶部附近的绿色带篷三轮车。",
    "val:274": "在街道上行驶的白色汽车。",
    "val:1444": "推着婴儿车的人。",
    "val:6": "装有蓝色车牌的银色汽车。",
    "val:1411": "位于步道上的白色带篷三轮车。",
    "val:144": "在空旷处行走并投下长影的行人。",
    "val:1230": "停在铺装地面上的白色汽车。",
    "val:1132": "位于道路左侧附近的黑色带篷三轮车。",
    # --- mve_30 / multi_distractor (10) ---
    "val:775": "在画面边缘附近移动的绿色卡车。",
    "val:230": "正在转弯的蓝色出租车。",
    "val:72": "位于画面最右侧的黄色汽车。",
    "val:4": "位于道路中央的白色汽车。",
    "val:563": "位于其他车辆前方的白色汽车。",
    "val:446": "停在道路右侧的黑色汽车。",
    "val:937": "沿道路中央行驶的绿色卡车。",
    "val:287": "位于街道中部的黑色汽车。",
    "val:41": "在中间车道非常显眼的红色汽车。",
    "val:1315": "在人群中非常显眼的蓝色衣着行人。",
    # --- mve_30 / spatial_relation (10) ---
    "val:502": "位于画面右侧人行横道附近的汽车。",
    "val:1114": "位于拐角处的工程车辆。",
    "val:323": "站在自行车旁边的人。",
    "val:1283": "位于左下角附近的小摊位。",
    "val:819": "停在中央隔离带附近的三轮车。",
    "val:665": "位于画面最右侧的行人。",
    "val:1227": "在路口中央可见的红色公交车。",
    "val:1448": "位于画面右侧的三轮车。",
    "val:974": "停在大石头附近的红色三轮车。",
    "val:529": "沿中间车道行驶的粉色公交车。",
    # --- no_target (33) ---
    "test:2888": "位于画面中心附近的卡车。",
    "test:537": "位于画面右下角附近的汽车。",
    "test:1532": "穿过路口的白色汽车。",
    "test:858": "位于高架公路上的卡车。",
    "test:1856": "位于画面左下角附近的公交车。",
    "test:2198": "分散在广场周围的摩托车。",
    "test:1583": "位于在建建筑物附近的黑色卡车。",
    "test:1589": "停在画面中右侧附近的厢式货车。",
    "test:2968": "位于画面右下角附近的公交车。",
    "test:2068": "沿道路行驶的蓝色厢式货车。",
    "test:2355": "位于画面右侧的卡车。",
    "test:2312": "位于画面偏底部中右位置的公交车。",
    "test:284": "在右侧道路上移动的厢式货车。",
    "test:274": "位于画面底部附近的白色公交车。",
    "test:1668": "位于画面中心附近的公交车。",
    "test:1769": "位于画面左下角附近的汽车。",
    "test:1791": "位于画面左下角附近的汽车。",
    "test:2106": "位于画面左侧的绿色自行车。",
    "test:3123": "在道路上移动的白色汽车。",
    "test:650": "位于背景中的汽车。",
    "test:2541": "停在公路下方的黄色出租车。",
    "test:549": "位于画面左下附近的公交车。",
    "test:3108": "位于画面左下角附近的公交车。",
    "test:2922": "位于广场中央区域的汽车。",
    "test:1816": "画面中的卡车。",
    "test:582": "在道路右侧行驶的公交车。",
    "test:1409": "位于人行道中右侧附近的汽车。",
    "test:866": "画面中的白色公交车。",
    "test:219": "位于画面左下角附近的汽车。",
    "test:1616": "位于道路左侧的公交车。",
    "test:1778": "画面中的汽车。",
    "test:201": "停在路边的卡车。",
    "test:2652": "位于画面中右侧附近的红色汽车。",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def num(val: float) -> int | float:
    return int(val) if float(val).is_integer() else round(float(val), 2)


def iou_xyxy(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    aa = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    bb = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    denom = aa + bb - inter
    return inter / denom if denom > 0 else 0.0


def is_plural_caption(cap: str) -> bool:
    c = cap.strip()
    return bool(PLURAL_HEAD_RE.search(c) or PLURAL_VERB_RE.search(c))


def extract_tags(cap: str, same_class_count: int | None) -> list[str]:
    target_clause = LANDMARK_SPLIT_RE.split(cap, maxsplit=1)[0]
    tags: list[str] = []
    has_color = bool(COLOR_RE.search(target_clause))
    has_part = bool(PART_ATTR_RE.search(target_clause))
    has_spatial = bool(SPATIAL_RE.search(cap))
    has_action = bool(ACTION_RE.search(cap))
    if has_color:
        tags.append("color_attr")
    if has_part:
        tags.append("part_or_feature_attr")
    if has_spatial:
        tags.append("spatial_relation")
    if has_action:
        tags.append("action_or_state")
    if (has_color or has_part) and has_spatial:
        tags.append("composite")
    if same_class_count is not None and same_class_count >= MULTI_DISTRACTOR_MIN_SAME_CLASS:
        tags.append("multi_distractor")
    if not (has_color or has_part or has_spatial or has_action):
        tags.append("category_only")
    return sorted(set(tags))


def scale_bucket(area_px: float) -> str:
    # COCO pixel-area thresholds, recorded strictly for post-hoc evaluation.
    if area_px < 1024:
        return "small"
    if area_px < 9216:
        return "medium"
    return "large"


def parse_visdrone_ann(text: str) -> list[tuple[int, int, int, int, int, int, int]]:
    rows = []
    for line in text.strip().splitlines():
        parts = [int(x) for x in line.strip().split(",") if x.strip() != ""]
        if len(parts) >= 8 and parts[4] != 0 and 1 <= parts[5] <= 10:
            x, y, w, h = parts[:4]
            rows.append((x, y, x + w, y + h, parts[5], parts[6], parts[7]))
    return rows


def load_corpus_stats(split_name: str) -> dict[str, Any]:
    d = json.loads((RAW_DIR / f"RefDrone_{split_name}_mdetr.json").read_text(encoding="utf-8"))
    by_img = defaultdict(list)
    for a in d["annotations"]:
        by_img[a["image_id"]].append(a)
    counts = Counter()
    blank_empty = 0
    for im in d["images"]:
        al = by_img[im["id"]]
        non_empty = [a for a in al if not a.get("empty", False)]
        if not al:
            counts["no_ann"] += 1
        elif not non_empty:
            counts["no_target"] += 1
            if not im["caption"].strip():
                blank_empty += 1
        elif len(non_empty) == 1 and len(al) == 1:
            counts["single_target"] += 1
        else:
            counts["multi_target"] += 1
    return {
        "expressions": len(d["images"]),
        "unique_images": len({im["file_name"] for im in d["images"]}),
        "annotations": len(d["annotations"]),
        "non_empty_annotations": sum(not a.get("empty", False) for a in d["annotations"]),
        "empty_annotations": sum(bool(a.get("empty", False)) for a in d["annotations"]),
        "single_target": counts["single_target"],
        "multi_target": counts["multi_target"],
        "no_target": counts["no_target"],
        "blank_empty": blank_empty,
    }


def collect_candidates(
    split_name: str, zf: zipfile.ZipFile
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    d = json.loads((RAW_DIR / f"RefDrone_{split_name}_mdetr.json").read_text(encoding="utf-8"))
    by_img = defaultdict(list)
    for a in d["annotations"]:
        by_img[a["image_id"]].append(a)
    ann_map = {Path(n).name: n for n in zf.namelist() if n.lower().endswith(".txt")}
    vd_cache: dict[str, list[tuple[int, int, int, int, int, int, int]]] = {}

    def get_vd(fn: str):
        if fn not in vd_cache:
            txt = zf.read(ann_map[Path(fn).stem + ".txt"]).decode("utf-8")
            vd_cache[fn] = parse_visdrone_ann(txt)
        return vd_cache[fn]

    singles: list[dict[str, Any]] = []
    empties: list[dict[str, Any]] = []
    excl = Counter()

    for im in d["images"]:
        al = by_img[im["id"]]
        cap = im["caption"].strip()
        non_empty = [a for a in al if not a.get("empty", False)]
        if not al:
            excl["no_ann_rows"] += 1
            continue
        if not non_empty:
            if not cap:
                excl["blank_empty_excluded"] += 1
                continue
            if is_plural_caption(cap):
                excl["plural_empty_excluded"] += 1
                continue
            a = al[0]
            empties.append(
                {
                    "orig_split": split_name,
                    "orig_image_id": int(im["id"]),
                    "orig_ann_id": int(a["id"]),
                    "source_image": im["file_name"],
                    "width": int(im["width"]),
                    "height": int(im["height"]),
                    "query_en": cap,
                    "orig_empty": True,
                    "orig_category_id": int(a["category_id"]),
                    "orig_category_name": "none",
                    "orig_bbox_xywh": [num(v) for v in a["bbox"]],
                    "gt_bbox": None,
                    "orig_area": a["area"],
                    "orig_iscrowd": int(a["iscrowd"]),
                    "tokens_positive": a.get("tokens_positive", []),
                    "vd_same_class_count": None,
                    "vd_truncation": None,
                    "vd_occlusion": None,
                    "tags": extract_tags(cap, None),
                }
            )
            continue
        if len(non_empty) > 1 or len(al) > 1:
            excl["multi_target_excluded"] += 1
            continue
        if not cap:
            excl["blank_single_excluded"] += 1
            continue
        if is_plural_caption(cap):
            excl["plural_single_excluded"] += 1
            continue

        a = non_empty[0]
        x, y, w, h = a["bbox"]
        x1, y1, x2, y2 = float(x), float(y), float(x + w), float(y + h)
        if not (w > 0 and h > 0 and 0 <= x1 < x2 <= im["width"] and 0 <= y1 < y2 <= im["height"]):
            excl["invalid_bbox_excluded"] += 1
            continue
        cid = int(a["category_id"])
        vd_rows = get_vd(im["file_name"])
        same_cnt = sum(1 for r in vd_rows if r[4] == cid)
        best_match = max(
            (r for r in vd_rows if r[4] == cid),
            key=lambda r: iou_xyxy((x1, y1, x2, y2), r[:4]),
            default=None,
        )
        best_iou = iou_xyxy((x1, y1, x2, y2), best_match[:4]) if best_match else 0.0
        assert best_match is not None and best_iou >= 0.9, (
            f"VisDrone GT mismatch for {split_name}:{im['id']} {im['file_name']} best_iou={best_iou}"
        )
        singles.append(
            {
                "orig_split": split_name,
                "orig_image_id": int(im["id"]),
                "orig_ann_id": int(a["id"]),
                "source_image": im["file_name"],
                "width": int(im["width"]),
                "height": int(im["height"]),
                "query_en": cap,
                "orig_empty": False,
                "orig_category_id": cid,
                "orig_category_name": VISDRONE_CLASSES[cid],
                "orig_bbox_xywh": [num(v) for v in a["bbox"]],
                "gt_bbox": [num(x1), num(y1), num(x2), num(y2)],
                "orig_area": num(a["area"]),
                "orig_iscrowd": int(a["iscrowd"]),
                "tokens_positive": a.get("tokens_positive", []),
                "vd_same_class_count": same_cnt,
                "vd_truncation": int(best_match[5]),
                "vd_occlusion": int(best_match[6]),
                "tags": extract_tags(cap, same_cnt),
            }
        )

    return singles, empties, dict(excl)


def pick_unique_by_image(
    tiers: list[list[dict[str, Any]]],
    quota: int,
    used_images: set[str],
    rng: random.Random,
) -> list[dict[str, Any]]:
    chosen: list[dict[str, Any]] = []
    for tier in tiers:
        pool = list(tier)
        rng.shuffle(pool)
        # Stable sort by (orig_image_id) after shuffle isn't needed; pool is already deterministically ordered.
        for item in pool:
            if len(chosen) >= quota:
                return chosen
            if item["source_image"] in used_images:
                continue
            used_images.add(item["source_image"])
            chosen.append(item)
    return chosen


def has_attr(item: dict[str, Any]) -> bool:
    t = item["tags"]
    return "color_attr" in t or "part_or_feature_attr" in t


def select_samples(
    val_singles: list[dict[str, Any]],
    test_singles: list[dict[str, Any]],
    test_empties: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rng = random.Random(SEED)
    # Sort inputs by deterministic key before any shuffling
    val_singles = sorted(val_singles, key=lambda x: (x["source_image"], x["orig_image_id"]))
    test_singles = sorted(test_singles, key=lambda x: (x["source_image"], x["orig_image_id"]))
    test_empties = sorted(test_empties, key=lambda x: (x["source_image"], x["orig_image_id"]))

    selected: list[dict[str, Any]] = []
    used_val: set[str] = set()
    used_test: set[str] = set()

    # --- mve_30 (from RefDrone val) ---
    mve_fine = pick_unique_by_image(
        [
            [x for x in val_singles if "part_or_feature_attr" in x["tags"]],
            [x for x in val_singles if "color_attr" in x["tags"] and "spatial_relation" not in x["tags"]],
            [x for x in val_singles if "color_attr" in x["tags"]],
        ],
        QUOTAS["mve_30"]["fine_attribute"],
        used_val,
        rng,
    )
    for x in mve_fine:
        x.update(split="mve_30", category="fine_attribute")
        selected.append(x)

    mve_spatial = pick_unique_by_image(
        [
            [x for x in val_singles if "spatial_relation" in x["tags"] and not has_attr(x) and x["vd_same_class_count"] < MULTI_DISTRACTOR_MIN_SAME_CLASS],
            [x for x in val_singles if "spatial_relation" in x["tags"] and not has_attr(x)],
            [x for x in val_singles if "spatial_relation" in x["tags"] and x["vd_same_class_count"] < MULTI_DISTRACTOR_MIN_SAME_CLASS],
            [x for x in val_singles if "spatial_relation" in x["tags"]],
        ],
        QUOTAS["mve_30"]["spatial_relation"],
        used_val,
        rng,
    )
    for x in mve_spatial:
        x.update(split="mve_30", category="spatial_relation")
        selected.append(x)

    mve_multi = pick_unique_by_image(
        [[x for x in val_singles if "multi_distractor" in x["tags"]]],
        QUOTAS["mve_30"]["multi_distractor"],
        used_val,
        rng,
    )
    for x in mve_multi:
        x.update(split="mve_30", category="multi_distractor")
        selected.append(x)

    # --- full_eval (from RefDrone test) ---
    eval_fine = pick_unique_by_image(
        [
            [x for x in test_singles if "part_or_feature_attr" in x["tags"]],
            [x for x in test_singles if "color_attr" in x["tags"] and "spatial_relation" not in x["tags"]],
        ],
        QUOTAS["full_eval"]["fine_attribute"],
        used_test,
        rng,
    )
    for x in eval_fine:
        x.update(split="full_eval", category="fine_attribute")
        selected.append(x)

    eval_spatial = pick_unique_by_image(
        [
            [x for x in test_singles if "spatial_relation" in x["tags"] and not has_attr(x) and x["vd_same_class_count"] < MULTI_DISTRACTOR_MIN_SAME_CLASS],
            [x for x in test_singles if "spatial_relation" in x["tags"] and not has_attr(x)],
        ],
        QUOTAS["full_eval"]["spatial_relation"],
        used_test,
        rng,
    )
    for x in eval_spatial:
        x.update(split="full_eval", category="spatial_relation")
        selected.append(x)

    eval_comp = pick_unique_by_image(
        [[x for x in test_singles if "composite" in x["tags"]]],
        QUOTAS["full_eval"]["composite"],
        used_test,
        rng,
    )
    for x in eval_comp:
        x.update(split="full_eval", category="composite")
        selected.append(x)

    eval_multi = pick_unique_by_image(
        [[x for x in test_singles if "multi_distractor" in x["tags"]]],
        QUOTAS["full_eval"]["multi_distractor"],
        used_test,
        rng,
    )
    for x in eval_multi:
        x.update(split="full_eval", category="multi_distractor")
        selected.append(x)

    # --- no_target (from RefDrone test, disjoint source_image set) ---
    nt = pick_unique_by_image(
        [test_empties],
        QUOTAS["no_target"]["no_target"],
        used_test,
        rng,
    )
    for x in nt:
        x.update(split="no_target", category="no_target")
        selected.append(x)

    # Verify zero overlap across splits and assign neutral shuffled IDs & image names.
    rng_id = random.Random(SEED + 1)
    rng_id.shuffle(selected)
    unique_imgs = sorted({x["source_image"] for x in selected})
    rng_img = random.Random(SEED + 2)
    rng_img.shuffle(unique_imgs)
    img_alias = {fn: f"i{idx:04d}.jpg" for idx, fn in enumerate(unique_imgs, start=1)}

    for idx, x in enumerate(selected, start=1):
        x["id"] = f"s{idx:04d}"
        alias = img_alias[x["source_image"]]
        x["image_rel_path"] = f"images/{alias}"
        x["thumb_rel_path"] = f"thumbs/{alias}"

    return selected


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def render_qa_preview(item: dict[str, Any], src_path: Path, out_path: Path) -> None:
    with Image.open(src_path) as im:
        rgb = im.convert("RGB")
    w, h = rgb.size
    draw = ImageDraw.Draw(rgb)
    scale = max(1, round(w / 640))
    if item["gt_bbox"] is not None:
        x1, y1, x2, y2 = item["gt_bbox"]
        # Gold outer outline + dark contrast edge for visibility in bright/dark areas
        draw.rectangle([x1 - 1, y1 - 1, x2 + 1, y2 + 1], outline=(0, 0, 0), width=scale * 2 + 2)
        draw.rectangle([x1, y1, x2, y2], outline=(255, 215, 0), width=scale * 2)
        tag = f"{item['id']} | {item['orig_category_name']} | {item['scale_bucket']} | occ={item['vd_occlusion']}"
        f_tag = load_font(max(14, round(w * 0.014)))
        tb = draw.textbbox((0, 0), tag, font=f_tag)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        tx = min(max(4, x1), max(4, w - tw - 10))
        ty = y1 - th - 10 if y1 - th - 10 >= 4 else min(h - th - 10, y2 + 6)
        draw.rectangle([tx - 4, ty - 2, tx + tw + 6, ty + th + 4], fill=(20, 24, 32))
        draw.text((tx + 1, ty), tag, fill=(255, 215, 0), font=f_tag)

    # Bottom caption strip appended outside the image so GT box near top/bottom is never covered
    banner_h = max(108, round(h * 0.16))
    canvas = Image.new("RGB", (w, h + banner_h), (18, 22, 30))
    canvas.paste(rgb, (0, 0))
    cdraw = ImageDraw.Draw(canvas)
    f_head = load_font(max(13, round(w * 0.0125)))
    f_body = load_font(max(13, round(w * 0.0125)))
    gt_str = "NONE (empty=true)" if item["gt_bbox"] is None else f"{item['gt_bbox']}  same_cls={item['vd_same_class_count']}  occ={item['vd_occlusion']}  trunc={item['vd_truncation']}"
    line1 = f"[{item['split']} / {item['category']}] id={item['id']}  src={item['source_image']} ({item['orig_split']}:{item['orig_image_id']})  {w}x{h}"
    line2 = f"GT={gt_str}  scale={item['scale_bucket']}"
    line3 = f"EN: {item['query_en']}"
    line4 = f"ZH: {item['query_zh']}"
    pad = 14
    step_y = max(21, round((banner_h - 16) / 4))
    y_cursor = h + 10
    for txt, font, color in (
        (line1, f_head, (125, 211, 252)),
        (line2, f_head, (167, 243, 208)),
        (line3, f_body, (241, 245, 249)),
        (line4, f_body, (253, 224, 71)),
    ):
        cdraw.text((pad, y_cursor), txt, fill=color, font=font)
        y_cursor += step_y

    canvas.save(out_path, format="JPEG", quality=88, optimize=True)


def pick_qa_items(samples: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rng = random.Random(SEED + 3)
    by_key = defaultdict(list)
    for s in samples:
        by_key[(s["split"], s["category"])].append(s)
    plan = [
        ("mve_30", "fine_attribute", 2),
        ("mve_30", "spatial_relation", 2),
        ("mve_30", "multi_distractor", 2),
        ("full_eval", "fine_attribute", 2),
        ("full_eval", "spatial_relation", 2),
        ("full_eval", "composite", 2),
        ("full_eval", "multi_distractor", 2),
        ("no_target", "no_target", 4),
    ]
    qa: list[dict[str, Any]] = []
    for sp, cat, k in plan:
        pool = sorted(by_key[(sp, cat)], key=lambda x: x["id"])
        rng.shuffle(pool)
        qa.extend(pool[:k])
    return qa


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dump-selected", action="store_true", help="Print selected items for translation review without writing outputs.")
    parser.add_argument("--skip-hash-check", action="store_true", help="Skip SHA256 verification of raw archives.")
    args = parser.parse_args()

    checksums: dict[str, str] = {}
    for fname, expected_sha in EXPECTED_FILES.items():
        p = RAW_DIR / fname
        if not p.exists():
            raise FileNotFoundError(f"Missing required raw file: {p}")
        if not args.skip_hash_check:
            digest = sha256_file(p)
            if digest != expected_sha:
                raise ValueError(f"SHA256 mismatch for {fname}: got {digest}, expected {expected_sha}")
            checksums[fname] = digest
        else:
            checksums[fname] = expected_sha

    corpus = {s: load_corpus_stats(s) for s in ("train", "val", "test")}

    with zipfile.ZipFile(RAW_DIR / "VisDrone2019-DET-val.zip", "r") as zval, zipfile.ZipFile(
        RAW_DIR / "VisDrone2019-DET-test-dev.zip", "r"
    ) as ztest:
        val_singles, val_empties, val_excl = collect_candidates("val", zval)
        test_singles, test_empties, test_excl = collect_candidates("test", ztest)
        selected = select_samples(val_singles, test_singles, test_empties)

        if args.dump_selected:
            out_dump = []
            for x in sorted(selected, key=lambda r: (r["split"], r["category"], r["id"])):
                key = f"{x['orig_split']}:{x['orig_image_id']}"
                out_dump.append(
                    {
                        "key": key,
                        "id": x["id"],
                        "split": x["split"],
                        "category": x["category"],
                        "tags": x["tags"],
                        "orig_category_name": x["orig_category_name"],
                        "vd_same_class_count": x["vd_same_class_count"],
                        "query_en": x["query_en"],
                    }
                )
            print(json.dumps(out_dump, ensure_ascii=False, indent=2))
            return

        # Verify every selected sample has a reviewed Chinese translation.
        missing_zh = [
            f"{x['orig_split']}:{x['orig_image_id']} ({x['query_en']})"
            for x in selected
            if f"{x['orig_split']}:{x['orig_image_id']}" not in QUERY_ZH
        ]
        if missing_zh:
            raise ValueError(f"Missing {len(missing_zh)} QUERY_ZH entries; first: {missing_zh[:5]}")

        # Clean output dirs for deterministic rebuild.
        for d in (IMAGES_DIR, THUMBS_DIR, QA_DIR):
            if d.exists():
                shutil.rmtree(d)
            d.mkdir(parents=True, exist_ok=True)

        zip_maps = {
            "val": (zval, {Path(n).name: n for n in zval.namelist() if n.lower().endswith(".jpg")}),
            "test": (ztest, {Path(n).name: n for n in ztest.namelist() if n.lower().endswith(".jpg")}),
        }

        manifest_samples: list[dict[str, Any]] = []
        decode_ok = 0
        for x in selected:
            zf, imap = zip_maps[x["orig_split"]]
            raw_jpg = zf.read(imap[x["source_image"]])
            img_out = HERE / x["image_rel_path"]
            thumb_out = HERE / x["thumb_rel_path"]

            # Save exact unmodified original JPEG bytes.
            img_out.write_bytes(raw_jpg)

            # Decode and verify exact dimensions.
            with Image.open(img_out) as pil:
                pil.load()
                w, h = pil.size
                if (w, h) != (x["width"], x["height"]):
                    raise ValueError(f"Dimension mismatch for {x['source_image']}: decoded {(w, h)} vs json {(x['width'], x['height'])}")
                # Generate lightweight preview <= 1280px wide, JPEG quality 80.
                rgb = pil.convert("RGB")
                if w > THUMB_MAX_WIDTH:
                    nh = round(h * (THUMB_MAX_WIDTH / w))
                    rgb = rgb.resize((THUMB_MAX_WIDTH, nh), Image.Resampling.LANCZOS)
                rgb.save(thumb_out, format="JPEG", quality=THUMB_QUALITY, optimize=True)
            decode_ok += 1

            bbox = x["gt_bbox"]
            if bbox is not None:
                x1, y1, x2, y2 = bbox
                if not (0 <= x1 < x2 <= w and 0 <= y1 < y2 <= h):
                    raise ValueError(f"Illegal xyxy bbox for {x['id']}: {bbox} in {w}x{h}")
                area_px = num((x2 - x1) * (y2 - y1))
                area_ratio = round(area_px / (w * h), 6)
                sb = scale_bucket(area_px)
            else:
                area_px = None
                area_ratio = None
                sb = None

            zh_key = f"{x['orig_split']}:{x['orig_image_id']}"
            manifest_samples.append(
                {
                    "id": x["id"],
                    "source_image": x["source_image"],
                    "split": x["split"],
                    "category": x["category"],
                    "tags": x["tags"],
                    "image_rel_path": x["image_rel_path"],
                    "thumb_rel_path": x["thumb_rel_path"],
                    "img_width": w,
                    "img_height": h,
                    "query_en": x["query_en"],
                    "query_zh": QUERY_ZH[zh_key],
                    "gt_bbox": bbox,
                    "orig_split": x["orig_split"],
                    "orig_image_id": x["orig_image_id"],
                    "orig_ann_id": x["orig_ann_id"],
                    "orig_empty": x["orig_empty"],
                    "orig_category_id": x["orig_category_id"],
                    "orig_category_name": x["orig_category_name"],
                    "orig_bbox_xywh": x["orig_bbox_xywh"],
                    "orig_area": x["orig_area"],
                    "orig_iscrowd": x["orig_iscrowd"],
                    "tokens_positive": x["tokens_positive"],
                    "vd_same_class_count": x["vd_same_class_count"],
                    "vd_truncation": x["vd_truncation"],
                    "vd_occlusion": x["vd_occlusion"],
                    "bbox_area_px": area_px,
                    "bbox_area_ratio": area_ratio,
                    "scale_bucket": sb,
                }
            )

        # Validate zero leakage, unique IDs, target-count rules, and xyxy bounds via M2 policy.py.
        validate_splits(manifest_samples)

        # Generate GT inspection previews (>= 10; 18 images covering all splits and categories).
        qa_items = pick_qa_items(manifest_samples)
        for idx, item in enumerate(qa_items, start=1):
            out_name = f"qa_{idx:02d}_{item['id']}_{item['split']}_{item['category']}.jpg"
            render_qa_preview(item, HERE / item["image_rel_path"], QA_DIR / out_name)

        split_counts = Counter(r["split"] for r in manifest_samples)
        cat_counts = {
            sp: dict(sorted(Counter(r["category"] for r in manifest_samples if r["split"] == sp).items()))
            for sp in ("mve_30", "full_eval", "no_target")
        }
        scale_counts = {
            sp: dict(sorted(Counter(r["scale_bucket"] for r in manifest_samples if r["split"] == sp and r["scale_bucket"] is not None).items()))
            for sp in ("mve_30", "full_eval")
        }
        occ_counts = {
            sp: dict(sorted(Counter(str(r["vd_occlusion"]) for r in manifest_samples if r["split"] == sp and r["vd_occlusion"] is not None).items()))
            for sp in ("mve_30", "full_eval")
        }

        manifest = {
            "schema_version": 2,
            "dataset_name": "RefDrone-VisDrone2019-DET-AIF02-v2",
            "source_url": "https://huggingface.co/datasets/sunzc-sunny/RefDrone",
            "image_source_url": "https://github.com/VisDrone/VisDrone-Dataset",
            "image_mirror_url": "https://github.com/ultralytics/assets/releases/tag/v0.0.0",
            "paper_url": "https://arxiv.org/abs/2502.00392",
            "code_url": "https://github.com/sunzc-sunny/refdrone",
            "license": "RefDrone annotations: CC BY 4.0; VisDrone2019-DET images: academic/non-commercial research benchmark (no LICENSE file in official GitHub repo; see DATA_CARD.md)",
            "licenses": {
                "refdrone_annotations": "CC BY 4.0 (https://huggingface.co/datasets/sunzc-sunny/RefDrone, https://github.com/sunzc-sunny/refdrone)",
                "visdrone_images": "No explicit LICENSE file in VisDrone/VisDrone-Dataset GitHub repo; distributed by AISKYEYE (Tianjin University) for academic/non-commercial research with citation (see DATA_CARD.md)",
            },
            "split_policy": {
                "seed": SEED,
                "group_key": "source_image",
                "one_expression_per_source_image": True,
                "source_split_mapping": {
                    "mve_30": "RefDrone_val_mdetr.json + VisDrone2019-DET-val",
                    "full_eval": "RefDrone_test_mdetr.json + VisDrone2019-DET-test-dev",
                    "no_target": "RefDrone_test_mdetr.json + VisDrone2019-DET-test-dev",
                },
                "single_target_rule": "len(non_empty_anns) == 1 and len(all_anns) == 1; non-blank caption; exclude plural-head/plural-verb single-bbox ambiguity; exact match (IoU>=0.9) to VisDrone2019-DET 1-indexed GT box.",
                "no_target_rule": "all(ann.empty == True) and caption.strip() != ''; exclude plural-head/plural-verb captions to avoid singular/plural surface-form bias relative to full_eval; gt_bbox set to null.",
                "category_rules": {
                    "multi_distractor": f"vd_same_class_count >= {MULTI_DISTRACTOR_MIN_SAME_CLASS} valid VisDrone GT instances of same class in frame",
                    "spatial_relation": "explicit positional, directional, or landmark relation phrase in query_en",
                    "fine_attribute": "target-clause part/clothing/accessory/feature attribute prioritized over color-only appearance attribute (excluding landmark modifiers)",
                    "composite": "both target attribute (color_attr or part_or_feature_attr) and spatial_relation",
                    "no_target": "native RefDrone empty=true annotation with non-blank singular caption",
                },
                "post_hoc_scale_note": "scale_bucket (COCO pixel area: small <1024, medium 1024-9215, large >=9216) and bbox_area_ratio are strictly for post-hoc evaluation stratification, not inference input or sampling selection.",
                "id_neutrality_policy": "id (s0001..), image_rel_path (images/i0001.jpg), and thumb_rel_path (thumbs/i0001.jpg) are assigned after fixed-seed shuffling and contain no answer, split, category, or VisDrone sequence-prefix clues. Original filenames remain in source_image.",
                "corpus_stats": corpus,
                "exclusion_counts": {"val": val_excl, "test": test_excl},
                "eligible_pool_counts": {
                    "val_clean_single": len(val_singles),
                    "val_clean_single_images": len({x["source_image"] for x in val_singles}),
                    "val_clean_empty": len(val_empties),
                    "test_clean_single": len(test_singles),
                    "test_clean_single_images": len({x["source_image"] for x in test_singles}),
                    "test_clean_empty": len(test_empties),
                    "test_clean_empty_images": len({x["source_image"] for x in test_empties}),
                },
                "target_quotas": QUOTAS,
                "actual_counts": {
                    "total": len(manifest_samples),
                    "by_split": dict(sorted(split_counts.items())),
                    "by_split_and_category": cat_counts,
                    "unique_source_images": len({r["source_image"] for r in manifest_samples}),
                    "scale_bucket_post_hoc": scale_counts,
                    "vd_occlusion_post_hoc": occ_counts,
                },
                "validation": {
                    "images_decoded": decode_ok,
                    "dimension_mismatches": 0,
                    "illegal_bboxes": 0,
                    "validate_splits_passed": True,
                    "qa_gt_preview_count": len(qa_items),
                },
                "raw_sha256": checksums,
            },
            "samples": manifest_samples,
        }

        MANIFEST_PATH.write_text(
            json.dumps(manifest, ensure_ascii=False, allow_nan=False, indent=2),
            encoding="utf-8",
        )
        print(f"Built {MANIFEST_PATH} with {len(manifest_samples)} samples across {len({r['source_image'] for r in manifest_samples})} unique images.")
        print("By split:", dict(sorted(split_counts.items())))
        print("By split & category:", json.dumps(cat_counts, ensure_ascii=False))
        print("Scale bucket (post-hoc):", json.dumps(scale_counts, ensure_ascii=False))
        print("QA previews:", len(qa_items))


if __name__ == "__main__":
    main()
