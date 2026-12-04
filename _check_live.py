# -*- coding: utf-8 -*-
"""对正在运行的服务发真实 POST，确认线上页面与计算结果一致。"""
import urllib.parse
import urllib.request

URL = 'http://127.0.0.1:5000/training_fee'


def post(pairs):
    body = urllib.parse.urlencode(pairs, encoding='utf-8').encode('utf-8')
    req = urllib.request.Request(URL, data=body, method='POST')
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read().decode('utf-8')


# 外出：一类城市 4天3晚，男员工2 + 女高层1 = 4750
s1, h1 = post([
    ('mode', 'outstation'), ('city_tier', 'CITY_TIER_1'),
    ('start_date', '2026-03-01'), ('end_date', '2026-03-04'),
    ('cnt_M_STAFF', '2'), ('cnt_F_SCHOOL_TOP', '1'),
])
print('外出 status', s1, '合计4750', '4750' in h1, '一类城市', '一类城市' in h1,
      '自动标签', '女·高层1' in h1, '房间明细', '房间明细' in h1)

# 本地：5 人 1.5 天 = 750（不分级别、只填人数与天数）
s2, h2 = post([('mode', 'local'), ('local_people', '5'), ('days', '1.5')])
print('本地 status', s2, '合计750', '750' in h2, '1.5天', '1.5 天' in h2,
      '无住宿', '本地培训无住宿' in h2)

i = h1.find('三项费用可报销合计上限')
print('结果区片段:', h1[i:i + 180].replace('\n', ' ')[:180])
