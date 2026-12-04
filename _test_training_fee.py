# -*- coding: utf-8 -*-
"""按技术规格第 8 节 T1~T10 验证核算逻辑（适配「城市类别 + 性别/级别/人数」新接口）。"""

import sys
from tools.training_fee import calculate_training_fee, TrainingFeeError, CITY_TIER_1

TIER1 = ('北京', '上海', '广州', '深圳', '杭州', '厦门')


def to_groups(members):
    out = []
    for gender in ('M', 'F'):
        for level in ('SCHOOL_TOP', 'SCHOOL_MIDDLE', 'STAFF'):
            n = sum(1 for m in members if m['gender'] == gender and m['level'] == level)
            if n:
                out.append({'gender': gender, 'level': level, 'count': n})
    return out


def kwargs_of(case):
    """把旧用例（city/members/full_days）翻译成新接口：外出用 groups，本地用人数+天数。"""
    city = case.pop('city', '')
    members = case.pop('members', [])
    mode = case.pop('mode', 'outstation')
    if mode == 'local':
        full = case.pop('full_days', 0) or 0
        half = case.pop('half_days', 0) or 0
        case['tier'] = 'LOCAL'
        case['local_people'] = len(members)
        case['days'] = full + half * 0.5
    else:
        case['tier'] = 'CITY_TIER_1' if city in TIER1 else 'CITY_TIER_2'
        case['groups'] = to_groups(members)
    return case


CASES = [
    ('T1', dict(mode='outstation', city='洛阳', start_date='2026-03-01', end_date='2026-03-03',
                late_return=False,
                members=[{'name': '男员工', 'gender': 'M', 'level': 'STAFF'},
                         {'name': '女员工', 'gender': 'F', 'level': 'STAFF'}]),
     dict(hotel_limit=1080, meal_limit=480, transport_limit=300, total_limit=1860)),
    ('T2', dict(mode='outstation', city='洛阳', start_date='2026-03-01', end_date='2026-03-03',
                late_return=True,
                members=[{'name': '男员工', 'gender': 'M', 'level': 'STAFF'},
                         {'name': '女员工', 'gender': 'F', 'level': 'STAFF'}]),
     dict(hotel_limit=1620, meal_limit=480, transport_limit=300, total_limit=2400)),
    ('T3', dict(mode='outstation', city='上海', start_date='2026-03-01', end_date='2026-03-04',
                late_return=False,
                members=[{'name': '男员工A', 'gender': 'M', 'level': 'STAFF'},
                         {'name': '男员工B', 'gender': 'M', 'level': 'STAFF'},
                         {'name': '女高层', 'gender': 'F', 'level': 'SCHOOL_TOP'}]),
     dict(hotel_limit=2550, meal_limit=1400, transport_limit=800, total_limit=4750)),
    ('T4', dict(mode='outstation', city='洛阳', start_date='2026-03-01', end_date='2026-03-03',
                late_return=False,
                members=[{'name': '男A', 'gender': 'M', 'level': 'STAFF'},
                         {'name': '男B', 'gender': 'M', 'level': 'STAFF'},
                         {'name': '女C', 'gender': 'F', 'level': 'STAFF'}]),
     dict(hotel_limit=1080, meal_limit=720, transport_limit=450, total_limit=2250)),
    ('T5', dict(mode='outstation', city='北京', start_date='2026-03-01', end_date='2026-03-03',
                late_return=False,
                members=[{'name': '男中层', 'gender': 'M', 'level': 'SCHOOL_MIDDLE'},
                         {'name': '男员工', 'gender': 'M', 'level': 'STAFF'}]),
     dict(hotel_limit=800, meal_limit=660, transport_limit=390, total_limit=1850)),
    ('T6', dict(mode='outstation', city='洛阳', start_date='2026-03-01', end_date='2026-03-05',
                late_return=False,
                members=[{'name': '男高层', 'gender': 'M', 'level': 'SCHOOL_TOP'},
                         {'name': '女高层', 'gender': 'F', 'level': 'SCHOOL_TOP'}]),
     dict(hotel_limit=3040, meal_limit=1200, transport_limit=1000, total_limit=5240)),
    ('T7', dict(mode='outstation', city='洛阳', start_date='2026-03-01', end_date='2026-03-03',
                late_return=False,
                members=[{'name': '员工', 'gender': 'M', 'level': 'STAFF'}]),
     dict(hotel_limit=540, meal_limit=240, transport_limit=150, total_limit=930)),
    ('T8', dict(mode='outstation', city='上海', start_date='2026-03-01', end_date='2026-03-01',
                late_return=False,
                members=[{'name': '员工', 'gender': 'M', 'level': 'STAFF'}]),
     dict(hotel_limit=0, meal_limit=100, transport_limit=50, total_limit=150)),
    ('T9', dict(mode='local', city='郑州', start_date=None, end_date=None, late_return=False,
                members=[{'name': f'教师{i}', 'gender': 'M', 'level': 'STAFF'} for i in range(1, 5)],
                full_days=0, half_days=1),
     dict(hotel_limit=0, meal_limit=200, transport_limit=0, total_limit=200)),
    ('T10', dict(mode='local', city='郑州', start_date=None, end_date=None, late_return=False,
                 members=[{'name': f'教师{i}', 'gender': 'M', 'level': 'STAFF'} for i in range(1, 7)],
                 full_days=2, half_days=0),
     dict(hotel_limit=0, meal_limit=1200, transport_limit=0, total_limit=1200)),
]

failed = 0
for code, raw, expect in CASES:
    kwargs = kwargs_of(dict(raw))
    try:
        r = calculate_training_fee(**kwargs)
    except Exception as e:
        print(f'{code} 抛异常: {e}')
        failed += 1
        continue
    bad = [k for k, v in expect.items() if r[k] != v]
    if bad:
        failed += 1
        print(f'{code} 失败: ' + ', '.join(f'{k} 期望 {expect[k]} 实际 {r[k]}' for k in bad))
    else:
        print(f'{code} 通过  合计 {r["total_limit"]} 元'
              f'（{r["days"]}天{r["nights"]}晚，{len(r["rooms"])}间房，{r["people_count"]}人）')

# ---------- 边界 ----------
try:
    r = calculate_training_fee(tier='CITY_TIER_2', start_date='2026-03-01', end_date='2026-03-01',
                               late_return=True,
                               groups=[{'gender': 'M', 'level': 'STAFF', 'count': 1}])
    assert r['nights'] == 1 and r['total_limit'] == 270 + 80 + 50, r
    print(f'E3 通过  当日往返加 1 晚，合计 {r["total_limit"]} 元')
except Exception as e:
    failed += 1
    print(f'E3 失败: {e}')

try:
    r = calculate_training_fee(tier='CITY_TIER_2', start_date='2026-03-01', end_date='2026-03-03',
                               groups=[])
    assert r['total_limit'] == 0 and r['rooms'] == []
    print('E4 通过  空人员返回 0')
except Exception as e:
    failed += 1
    print(f'E4 失败: {e}')

for label, kwargs in [
    ('E1 日期倒置', dict(tier='CITY_TIER_2', start_date='2026-03-05', end_date='2026-03-01',
                         groups=[{'gender': 'M', 'level': 'STAFF', 'count': 1}])),
    ('E6 非法级别', dict(tier='CITY_TIER_2', start_date='2026-03-01', end_date='2026-03-03',
                         groups=[{'gender': 'M', 'level': 'BOSS', 'count': 1}])),
    ('E7 非法城市类别', dict(tier='CITY_TIER_9', start_date='2026-03-01', end_date='2026-03-03',
                            groups=[{'gender': 'M', 'level': 'STAFF', 'count': 1}])),
    ('E8 人数非整数', dict(tier='CITY_TIER_2', start_date='2026-03-01', end_date='2026-03-03',
                          groups=[{'gender': 'M', 'level': 'STAFF', 'count': 'abc'}])),
    ('E9 人数为负', dict(tier='CITY_TIER_2', start_date='2026-03-01', end_date='2026-03-03',
                        groups=[{'gender': 'M', 'level': 'STAFF', 'count': -2}])),
    ('E10 缺日期', dict(tier='CITY_TIER_2', start_date='', end_date='2026-03-03',
                         groups=[{'gender': 'M', 'level': 'STAFF', 'count': 1}])),
    ('E12 本地天数超 5 天', dict(tier='LOCAL', local_people=3, days=5.5)),
    ('E13 本地天数非 0.5 步进', dict(tier='LOCAL', local_people=3, days=1.3)),
    ('E14 本地人数为负', dict(tier='LOCAL', local_people=-1, days=1)),
]:
    try:
        calculate_training_fee(**kwargs)
        failed += 1
        print(f'{label} 失败: 未抛出异常')
    except TrainingFeeError as e:
        print(f'{label} 通过  抛出: {e}')

# 本地按 0.5 天步进的金额：4 人 × 1.5 天 × 100 = 600
try:
    r = calculate_training_fee(tier='LOCAL', local_people=4, days=1.5)
    assert r['total_limit'] == 600 and r['days_text'] == '1.5', r
    print(f'E15 通过  本地 4 人 1.5 天 = {r["total_limit"]} 元（天数显示 {r["days_text"]}）')
except Exception as e:
    failed += 1
    print(f'E15 失败: {e}')

# 分组标签生成是否可读、房号分配是否正常
try:
    r = calculate_training_fee(
        tier='CITY_TIER_1', start_date='2026-03-01', end_date='2026-03-04',
        groups=[{'gender': 'M', 'level': 'SCHOOL_TOP', 'count': 1},
                {'gender': 'M', 'level': 'STAFF', 'count': 3},
                {'gender': 'F', 'level': 'STAFF', 'count': 2}])
    tags = [d['name'] for d in r['detail_rows']]
    assert tags == ['男·高层1', '男·员工1', '男·员工2', '男·员工3', '女·员工1', '女·员工2'], tags
    assert len(r['rooms']) == 1 + 2 + 1, len(r['rooms'])
    print(f'E11 通过  自动标签 {tags}，房间 {len(r["rooms"])} 间')
except Exception as e:
    failed += 1
    print(f'E11 失败: {e}')

print('失败项:', failed)
sys.exit(1 if failed else 0)
