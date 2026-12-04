# -*- coding: utf-8 -*-
"""通过 Flask 真实路由验证页面渲染：模式切换、城市类别下拉、本地人数+天数。"""

import sys
from app import app

client = app.test_client()
failed = 0


def check(label, cond, extra=''):
    global failed
    if cond:
        print(f'通过  {label}')
    else:
        failed += 1
        print(f'失败  {label} {extra}')


# 1 首页与 GET 页面
html = client.get('/').get_data(as_text=True)
check('首页列出「外出培训费用核算」', '外出培训费用核算' in html)

resp = client.get('/training_fee')
html = resp.get_data(as_text=True)
check('GET 页面 200', resp.status_code == 200, resp.status_code)
check('GET 只有外出/本地两个模式', html.count('type="radio"') == 2, html.count('type="radio"'))
check('GET 城市类别是下拉框', '<select name="city_tier">' in html)
check('GET 城市类两个选项', '一类城市（京沪广深杭厦）' in html and '二类城市（一类以外）' in html)
check('GET 没有城市名输入', 'tier1list' not in html and 'placeholder="如：上海"' not in html)
check('GET 天数 10 个选项', '>0.5 天（半天）<' in html and '>5 天<' in html)
check('GET 六个人数输入框', html.count('class="cnt-input"') == 6)
check('GET 本地用单人数输入', 'name="local_people"' in html)

# 2 外出 T3：一类城市 4天3晚，男员工2 + 女高层1 = 4750
data = {
    'mode': 'outstation', 'city_tier': 'CITY_TIER_1',
    'start_date': '2026-03-01', 'end_date': '2026-03-04',
    'cnt_M_STAFF': '2', 'cnt_F_SCHOOL_TOP': '1',
}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('T3 合计 4750', '4750' in html)
check('T3 显示一类城市', '一类城市' in html)
check('T3 房间 2 间', '共 2 间房' in html)
check('T3 自动人员标签', '女·高层1' in html and '男·员工2' in html)
check('T3 房间明细', '单价依据' in html)
check('T3 每人明细', '每人费用明细' in html)

# 3 外出二类：3天2晚，男女员工各一 = 1860
data = {
    'mode': 'outstation', 'city_tier': 'CITY_TIER_2',
    'start_date': '2026-03-01', 'end_date': '2026-03-03',
    'cnt_M_STAFF': '1', 'cnt_F_STAFF': '1',
}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('二类 3天2晚 1860', '1860' in html and '二类城市' in html)

# 4 本地：4 人 0.5 天 = 200
data = {'mode': 'local', 'local_people': '4', 'days': '0.5'}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('本地 4 人半天 200', '200' in html and '0.5 天' in html)
check('本地无住宿', '本地培训无住宿' in html)
check('本地明细不比级别', '人员级别' not in html.split('这个数是怎么算出来的')[0])

# 5 本地：6 人 2 天 = 1200
data = {'mode': 'local', 'local_people': '6', 'days': '2'}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('本地 6 人 2 天 1200', '1200' in html)

# 6 本地：5 人 1.5 天 = 750
data = {'mode': 'local', 'local_people': '5', 'days': '1.5'}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('本地 5 人 1.5 天 750', '750' in html)

# 7 日期倒置
data = {'mode': 'outstation', 'city_tier': 'CITY_TIER_2',
        'start_date': '2026-03-05', 'end_date': '2026-03-01', 'cnt_M_STAFF': '1'}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('日期倒置提示', '日期不合法' in html)

# 8 无人员
data = {'mode': 'outstation', 'city_tier': 'CITY_TIER_2',
        'start_date': '2026-03-01', 'end_date': '2026-03-03'}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('空人员提示', '请至少填写参训人数' in html)

# 9 当日往返 + 22 点后返程 = 400
data = {'mode': 'outstation', 'city_tier': 'CITY_TIER_2', 'late_return': '1',
        'start_date': '2026-03-01', 'end_date': '2026-03-01', 'cnt_M_STAFF': '1'}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('当日往返加晚 400', '400' in html and '住宿 1 晚' in html)

# 10 本地不良输入：人数为 0 仍提示
data = {'mode': 'local', 'local_people': '0', 'days': '1'}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('本地人数 0 提示', '请至少填写参训人数' in html)

# 11 本地模式提交后表单回填
data = {'mode': 'local', 'local_people': '7', 'days': '3'}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('本地回填人数', 'value="7"' in html)
check('本地回填天数', 'value="3" selected' in html)

# 12 外出提交后城市类别回填
data = {'mode': 'outstation', 'city_tier': 'CITY_TIER_2',
        'start_date': '2026-03-01', 'end_date': '2026-03-03', 'cnt_M_STAFF': '4'}
html = client.post('/training_fee', data=data).get_data(as_text=True)
check('回填二类城市', 'value="CITY_TIER_2" selected' in html)
check('回填人数 4', 'value="4"' in html)

print('失败项:', failed)
sys.exit(1 if failed else 0)
