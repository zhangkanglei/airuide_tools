# -*- coding: utf-8 -*-
"""教师外出培训三项费用（住宿、餐费、市内交通）报销上限核算。

口径：标准内凭票实报实销，超出部分自费。
培训费、资料费、往返大交通（火车/飞机）、景点门票不在本工具内核算。

输入不采集姓名，只按「性别 + 级别 + 人数」分组录入，人员标签自动生成（如「男·员工2」）。
"""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

# ========== 可配置常量（调标只改这里） ==========

# 一类城市名单仅作参考口径，界面不再让用户输入城市名，直接选择类别
CITY_TIER_1 = ['北京', '上海', '广州', '深圳', '杭州', '厦门']

STANDARD = {
    'CITY_TIER_1': {
        'SCHOOL_TOP': {'hotel': 500, 'meal': 150, 'transport': 100},
        'SCHOOL_MIDDLE': {'hotel': 400, 'meal': 120, 'transport': 80},
        'STAFF': {'hotel': 350, 'meal': 100, 'transport': 50},
    },
    'CITY_TIER_2': {
        'SCHOOL_TOP': {'hotel': 380, 'meal': 120, 'transport': 100},
        'SCHOOL_MIDDLE': {'hotel': 320, 'meal': 100, 'transport': 80},
        'STAFF': {'hotel': 270, 'meal': 80, 'transport': 50},
    },
}

TIER_LABELS = {'CITY_TIER_1': '一类城市', 'CITY_TIER_2': '二类城市'}
TIER_NAMES = {'CITY_TIER_1': '一类城市（北京、上海、广州、深圳、杭州、厦门）',
              'CITY_TIER_2': '二类城市（一类城市以外的其他城市）',
              'LOCAL': '本地（郑州市区）'}

LEVEL_LABELS = {
    'SCHOOL_TOP': '学校高层（董事长、校长）',
    'SCHOOL_MIDDLE': '学校中层及以上（含副校级）',
    'STAFF': '教职员工',
}

LEVEL_SHORT = {
    'SCHOOL_TOP': '学校高层',
    'SCHOOL_MIDDLE': '学校中层及以上',
    'STAFF': '教职员工',
}

LEVEL_TAG = {'SCHOOL_TOP': '高层', 'SCHOOL_MIDDLE': '中层', 'STAFF': '员工'}

LEVEL_RANK = {'SCHOOL_MIDDLE': 2, 'STAFF': 1}

GENDER_LABELS = {'M': '男', 'F': '女'}

# 本地（郑州市区）培训：餐费与市内交通合并，不分性别与级别，按人按天计
LOCAL_PER_DAY = 100               # 元/人/天；半天即 0.5 天，折算 50 元
LOCAL_DAYS_MIN = 0.5
LOCAL_DAYS_MAX = 5
LOCAL_DAYS_STEP = 0.5


class TrainingFeeError(ValueError):
    """输入不合法，可直接展示给用户。"""


def _round(value):
    """四舍五入到元（与规格 Math.round 一致，不用 Python 的银行家舍入）。"""
    return int(Decimal(str(value)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _fmt_days(value):
    """天数展示：整数去掉小数点，0.5 保留一位。"""
    fv = float(value)
    return str(int(fv)) if fv == int(fv) else f'{fv:g}'


def _parse_date(value, label):
    if not value:
        raise TrainingFeeError(f'请填写{label}')
    try:
        return date.fromisoformat(str(value).strip())
    except Exception:
        raise TrainingFeeError(f'{label}格式不正确，应为 yyyy-MM-dd')


def _to_count(value, label):
    if value is None or str(value).strip() == '':
        return 0
    try:
        n = int(str(value).strip())
    except Exception:
        raise TrainingFeeError(f'{label}的人数必须是整数')
    if n < 0:
        raise TrainingFeeError(f'{label}的人数不能为负数')
    return n


def _expand_groups(groups):
    """把「性别 + 级别 + 人数」分组展开为人员列表，标签按组内序号生成。"""
    clean = []
    counters = {}
    for g in groups or []:
        gender = str(g.get('gender') or '').strip().upper()
        level = str(g.get('level') or '').strip()
        label = f'{GENDER_LABELS.get(gender, gender)}{LEVEL_SHORT.get(level, level)}'
        if gender not in ('M', 'F'):
            raise TrainingFeeError('性别取值不合法')
        if level not in LEVEL_LABELS:
            raise TrainingFeeError('人员级别取值不合法')
        count = _to_count(g.get('count'), label)
        for _ in range(count):
            key = (gender, level)
            counters[key] = counters.get(key, 0) + 1
            clean.append({
                'name': f'{GENDER_LABELS[gender]}·{LEVEL_TAG[level]}{counters[key]}',
                'gender': gender,
                'level': level,
            })
    if len(clean) > 200:
        raise TrainingFeeError('参训人数过多（超过 200 人），请分次核算')
    return clean


def calculate_training_fee(tier, start_date='', end_date='', late_return=False,
                           groups=None, local_people=0, days=0.5):
    """纯函数：返回三项费用上限、房间明细与逐步计算过程。

    tier: 'CITY_TIER_1' 一类城市 / 'CITY_TIER_2' 二类城市 / 'LOCAL' 本地
    外出：用 groups（性别/级别/人数）与出发、返程日期计算
    本地：用 local_people（人数）与 days（0.5~5 天，按 0.5 天步进）计算，不分级别
    """
    tier = str(tier or '').strip()
    if tier not in ('CITY_TIER_1', 'CITY_TIER_2', 'LOCAL'):
        raise TrainingFeeError('请选择培训地点类别（一类城市 / 二类城市 / 本地）')

    # ---------- 本地（郑州市区）培训 ----------
    if tier == 'LOCAL':
        people = _to_count(local_people, '本地培训')
        try:
            d = float(str(days).strip())
        except Exception:
            raise TrainingFeeError('本地培训天数不合法，请从 0.5 至 5 天中选择')
        if d < LOCAL_DAYS_MIN or d > LOCAL_DAYS_MAX:
            raise TrainingFeeError(f'本地培训天数只能选择 {LOCAL_DAYS_MIN} 至 {LOCAL_DAYS_MAX} 天')
        if abs(d / LOCAL_DAYS_STEP - round(d / LOCAL_DAYS_STEP)) > 1e-9:
            raise TrainingFeeError('本地培训天数只能按 0.5 天为单位选择')

        merged = _round(people * d * LOCAL_PER_DAY)
        days_text = _fmt_days(d)

        steps = [
            {'title': '第一步：确认培训地点类别',
             'text': '本地（郑州市区）培训、当天往返且不发生住宿，走本地分支，不计算住宿费。'},
            {'title': '第二步：确定人数与天数',
             'text': f'参训 {people} 人，培训 {days_text} 天。'},
            {'title': '第三步：合并核算餐费与市内交通',
             'text': f'{people} 人 × {days_text} 天 × {LOCAL_PER_DAY} 元/人/天 = {merged} 元。'
                     f'本地培训不分性别、不分人员级别、不分城市类别，半天即 0.5 天、折算 50 元/人。'},
            {'title': '第四步：三项合计',
             'text': f'住宿费 0 元 + 餐费与市内交通合并 {merged} 元 = 三项合计上限 {merged} 元。'},
        ]

        return {
            'mode': 'local',
            'mode_label': '本地（郑州市区）培训',
            'city': '郑州市区',
            'tier': 'LOCAL',
            'tier_label': '本地培训（不分城市类别）',
            'days': d,
            'days_text': days_text,
            'nights': 0,
            'people_count': people,
            'rooms': [],
            'detail_rows': [],
            'hotel_limit': 0,
            'meal_limit': merged,
            'transport_limit': 0,
            'total_limit': merged,
            'merged': True,
            'steps': steps,
        }

    # ---------- 外出培训 ----------
    members = _expand_groups(groups)

    start = _parse_date(start_date, '出发日期')
    end = _parse_date(end_date, '返程日期')

    days = (end - start).days + 1
    if days <= 0:
        raise TrainingFeeError('日期不合法：返程日期不能早于出发日期')

    # 当日往返默认 0 晚；22:00 后返程或无当日车次可多计 1 晚
    nights = days - 1 + (1 if late_return else 0)

    std = STANDARD[tier]
    tier_label = TIER_LABELS[tier]

    people = len(members)
    if people == 0:
        return {
            'mode': 'outstation', 'mode_label': '外出培训', 'city': '',
            'tier': tier, 'tier_label': tier_label, 'days': days, 'days_text': _fmt_days(days),
            'nights': nights,
            'people_count': 0, 'rooms': [], 'detail_rows': [],
            'hotel_limit': 0, 'meal_limit': 0, 'transport_limit': 0, 'total_limit': 0,
            'merged': False, 'steps': [], 'late_return': bool(late_return),
        }

    # 分房：高层独住；中层与员工按性别分组、同性两人一间
    rooms = []
    for m in members:
        if m['level'] == 'SCHOOL_TOP':
            rooms.append({'occupants': [m['name']],
                          'unit_price': std['SCHOOL_TOP']['hotel'],
                          'basis': f"学校高层单独一间（{std['SCHOOL_TOP']['hotel']} 元/间/晚）"})
    rest = [m for m in members if m['level'] != 'SCHOOL_TOP']
    for gender in ('M', 'F'):
        group = [m for m in rest if m['gender'] == gender]
        group.sort(key=lambda x: -LEVEL_RANK.get(x['level'], 0))
        for i in range(0, len(group), 2):
            pair = group[i:i + 2]
            prices = [std[p['level']]['hotel'] for p in pair]
            price = max(prices)
            if len(pair) == 1:
                basis = (f"同性别人数为奇数，单人一间，按本人标准"
                         f"（{LEVEL_SHORT[pair[0]['level']]} {price} 元/间/晚），不收单房差")
            else:
                high = pair[0] if prices[0] >= prices[1] else pair[1]
                basis = (f"二人合住，取两人中较高标准"
                         f"（{LEVEL_SHORT[high['level']]} {price} 元/间/晚）")
            rooms.append({'occupants': [p['name'] for p in pair],
                          'unit_price': price, 'basis': basis})

    for r in rooms:
        r['nights'] = nights
        r['subtotal'] = _round(r['unit_price'] * nights)

    hotel_limit = _round(sum(r['unit_price'] * nights for r in rooms))

    # 每人每天标准 × 天数
    detail_rows = []
    meal_limit = 0
    transport_limit = 0
    for m in members:
        s = std[m['level']]
        meal_sub = _round(s['meal'] * days)
        trans_sub = _round(s['transport'] * days)
        meal_limit += meal_sub
        transport_limit += trans_sub
        detail_rows.append({
            'name': m['name'],
            'gender': GENDER_LABELS[m['gender']],
            'level': LEVEL_SHORT[m['level']],
            'meal_unit': s['meal'],
            'meal_subtotal': meal_sub,
            'transport_unit': s['transport'],
            'transport_subtotal': trans_sub,
        })

    meal_limit = _round(meal_limit)
    transport_limit = _round(transport_limit)
    total_limit = hotel_limit + meal_limit + transport_limit

    late_text = '，返程为 22:00 后或当日无车次，加计 1 晚' if late_return else ''
    steps = [
        {'title': '第一步：确定城市类别',
         'text': f'本次培训按「{tier_label}」标准执行。一类城市指北京、上海、广州、深圳、杭州、厦门，'
                 f'其余城市（含各省省会、省辖市）一律按二类城市，本地市区培训走本地标准。'},
        {'title': '第二步：计算天数与住宿晚数',
         'text': f'{start.isoformat()} 至 {end.isoformat()} 含首尾共 {days} 天；'
                 f'住宿按 {days} − 1 = {days - 1} 晚计{late_text}，实际计 {nights} 晚。'
                 f'餐费和市内交通按 {days} 天计。'},
        {'title': '第三步：分房',
         'text': f'参训 {people} 人。学校高层每人独占 1 间；中层与员工按性别分组、同性别 2 人合住 1 间，'
                 f'职级高者优先配对，合住房间单价取两人中较高标准，落单者单独 1 间且不收单房差。'
                 f'本次共 {len(rooms)} 间房。'},
        {'title': '第四步：住宿费上限',
         'text': '各房间单价合计 × 住宿晚数：'
                 + ' + '.join(f'{r["unit_price"]}×{nights}' for r in rooms)
                 + f' = {hotel_limit} 元。'},
        {'title': '第五步：餐费上限',
         'text': '每人餐标 × 天数后求和：'
                 + ' + '.join(f'{d["meal_unit"]}×{days}' for d in detail_rows)
                 + f' = {meal_limit} 元。'},
        {'title': '第六步：市内交通上限',
         'text': '每人交通标准 × 天数后求和：'
                 + ' + '.join(f'{d["transport_unit"]}×{days}' for d in detail_rows)
                 + f' = {transport_limit} 元。'},
        {'title': '第七步：三项合计',
         'text': f'住宿 {hotel_limit} + 餐费 {meal_limit} + 市内交通 {transport_limit}'
                 f' = {total_limit} 元。此为可报销上限，标准内凭票实报实销，超出部分自费。'},
    ]

    return {
        'mode': 'outstation',
        'mode_label': '外出培训',
        'city': '',
        'tier': tier,
        'tier_label': tier_label,
        'days': days,
        'days_text': _fmt_days(days),
        'nights': nights,
        'people_count': people,
        'rooms': rooms,
        'detail_rows': detail_rows,
        'hotel_limit': hotel_limit,
        'meal_limit': meal_limit,
        'transport_limit': transport_limit,
        'total_limit': total_limit,
        'merged': False,
        'late_return': bool(late_return),
        'steps': steps,
    }
