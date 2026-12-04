教师外出培训三项费用报销上限核算工具

技 术 规 格 说 明（v1.1）

面向开发实现 ｜ 钉钉宜搭表单 + 前端 JS 计算

# 1  需求概述

输入一次出差的城市、起止日期、返程情况与人员名单，输出住宿费、餐费、市内交通费三项的可报销金额上限。核算口径为"标准内凭票实报实销，超出部分自费"。

不在本工具内核算，仍走实报实销：培训费、资料费、往返大交通（火车/飞机）、景点门票。

| 费用类别 | 是否在本工具核算 |
| --- | --- |
| 培训费、资料费 | 否，实报实销 |
| 往返大交通（火车 / 飞机） | 否，实报实销 |
| 景点门票（每人 1 个） | 否，单独实报实销 |
| 住宿费 | 是，按标准核算上限 |
| 餐费 | 是，按标准核算上限 |
| 市内交通费 | 是，按标准核算上限 |
| 本地（郑州市区）培训 | 是，餐费与市内交通合并为半天 50 元/人、全天 100 元/人 |

# 2  枚举与配置常量

## 2.1  人员级别 staffLevel

| 级别 | 代码 | 说明 |
| --- | --- | --- |
| 学校高层 | SCHOOL_TOP | 董事长、校长 |
| 学校中层及以上 | SCHOOL_MIDDLE | 含副校级 |
| 教职员工 | STAFF | 普通教职工 |

## 2.2  城市类别 cityTier

一类城市固定 6 个，其余（含省辖市及其他省会城市）一律归为二类。

| 类别 | 范围 |
| --- | --- |
| CITY_TIER_1 | 北京、上海、广州、深圳、杭州、厦门（共 6 个） |
| CITY_TIER_2 | 上列 6 城以外的所有城市 |

## 2.3  费用标准表 STANDARD

单位：住宿费 = 元/间/晚；餐费 = 元/人/天；市内交通 = 元/人/天。下表须配置化（独立常量或"费用标准"数据表），调标时只改数据、不改代码。

| 级别 | 住宿费 | 餐费 | 市内交通 |
| --- | --- | --- | --- |
| 一类 · 学校高层 | 500 | 150 | 100 |
| 一类 · 学校中层及以上 | 400 | 120 | 80 |
| 一类 · 教职员工 | 350 | 100 | 50 |
| 二类 · 学校高层 | 380 | 120 | 100 |
| 二类 · 学校中层及以上 | 320 | 100 | 80 |
| 二类 · 教职员工 | 270 | 80 | 50 |

{
  "CITY_TIER_1": {
    "SCHOOL_TOP":    { "hotel": 500, "meal": 150, "transport": 100 },
    "SCHOOL_MIDDLE": { "hotel": 400, "meal": 120, "transport": 80  },
    "STAFF":         { "hotel": 350, "meal": 100, "transport": 50  }
  },
  "CITY_TIER_2": {
    "SCHOOL_TOP":    { "hotel": 380, "meal": 120, "transport": 100 },
    "SCHOOL_MIDDLE": { "hotel": 320, "meal": 100, "transport": 80  },
    "STAFF":         { "hotel": 270, "meal": 80,  "transport": 50  }
  }
}

注：门票标准不在本工具核算（一类：高层 200 / 中层 150 / 员工 120；二类：高层 150 / 中层 120 / 员工 100，元/人），仅供表单提示文案使用。

# 3  本地（郑州市区）培训模式

在郑州市区范围内参加培训、当天往返且不发生住宿的，走本地培训分支：不计算住宿费，餐费与市内交通费合并按人按天核算，不分人员级别。

| 培训时长 | 可报销上限（餐费 + 市内交通合并） | 说明 |
| --- | --- | --- |
| 半天 | 50 元/人 | 上午或下午的半日培训 |
| 一天（全天） | 100 元/人 | 全天培训 |

// 前置：培训类型 = 本地（郑州市区）
// 时长参数：half 表示半天，full 表示一天
localLimit = count(members) * (half ? 50 : 100)        // 单个半天 / 单个全天
// 连续多天：localLimit = 人数 * 100 * 全天天数 + 人数 * 50 * 半天数
hotelLimit = 0                                          // 本地培训不涉及住宿

要点：本地培训不适用分房规则、住宿晚数计算，也不适用“22:00 后返程可多计 1 晚”的规定；半天 / 一天默认按“单日培训时长 ≤ 4 小时为半天”判定（阈值可配置）。

# 4  数据结构

## 4.1  输入 TripInput

interface TripInput {
  city: string;          // 出差城市中文名
  startDate: string;     // 出发日 yyyy-MM-dd
  endDate: string;       // 返程日 yyyy-MM-dd
  lateReturn: boolean;   // true = 返程票 22:00 后 或 当日无车次
  members: Member[];     // 至少 1 人
}

interface Member {
  name: string;
  gender: 'M' | 'F';                                  // 男 / 女
  level: 'SCHOOL_TOP' | 'SCHOOL_MIDDLE' | 'STAFF';
}

## 4.2  输出 CalcResult

interface CalcResult {
  days: number;           // N 天
  nights: number;         // L 晚
  rooms: Room[];          // 房间明细（供财务核对）
  hotelLimit: number;     // 住宿费上限，元
  mealLimit: number;      // 餐费上限，元
  transportLimit: number; // 市内交通上限，元
  totalLimit: number;     // 三项合计上限，元
}

interface Room {
  occupants: string[];    // 同住人姓名
  unitPrice: number;      // 该间单价，元/间/晚
  nights: number;         // = CalcResult.nights
  subtotal: number;       // unitPrice * nights
}

# 5  计算流程

Step 1  城市分档
        tier = TIER1.includes(city) ? 'CITY_TIER_1' : 'CITY_TIER_2'

Step 2  天数 N 与晚数 L
        N = 结束日 - 出发日 + 1        // 含首尾两天
        L = N - 1 + (lateReturn ? 1 : 0)

Step 3  生成房间列表 rooms（见第 6 节）

Step 4  汇总三项上限
        hotelLimit     = Σ room.unitPrice * L
        mealLimit      = Σ STANDARD[tier][m.level].meal      * N
        transportLimit = Σ STANDARD[tier][m.level].transport * N
        totalLimit     = hotelLimit + mealLimit + transportLimit

要点：住宿按"晚"计（N−1），餐费与市内交通按"天"计（N）。返程为当日 22:00 后或无车次时可多算 1 晚住宿。

# 6  分房算法

| 编号 | 规则 |
| --- | --- |
| R1 | 学校高层（SCHOOL_TOP）每人独占 1 间，不参与拼房 |
| R2 | 中层、员工按性别分组，同性别 2 人合住 1 间 |
| R3 | 组内按职级降序排序（中层 > 员工），依次两两配对，保证组合稳定可复现 |
| R4 | 两人合住 1 间时，该间单价取 2 人中较高者的住宿标准 |
| R5 | 同性别人数为奇数时，落单 1 人单独 1 间，按其本人标准，不收单房差 |
| R6 | 不同性别一律不同房，各自计入各自房间 |

function buildRooms(members, tier) {
  const STD = STANDARD[tier];
  const rooms = [];

  // R1：高层每人独占一间
  members.filter(m => m.level === 'SCHOOL_TOP').forEach(m => {
    rooms.push({ occupants: [m.name], unitPrice: STD[m.level].hotel });
  });

  // R2 ~ R5：其余人员按性别分组、同性别两人一间
  const rest = members.filter(m => m.level !== 'SCHOOL_TOP');
  const rank = { SCHOOL_MIDDLE: 2, STAFF: 1 };
  ['M', 'F'].forEach(g => {
    const group = rest.filter(m => m.gender === g)
      .sort((a, b) => rank[b.level] - rank[a.level]);   // 职级降序
    for (let i = 0; i < group.length; i += 2) {
      const pair = [group[i], group[i + 1]].filter(Boolean);
      rooms.push({
        occupants: pair.map(m => m.name),
        unitPrice: Math.max(...pair.map(m => STD[m.level].hotel)), // R4 取高
      });
    }
  });

  return rooms;   // unitPrice 以“元/间/晚”计，汇总时再乘 L
}

# 7  边界与异常处理

| 编号 | 场景 | 处理方式 |
| --- | --- | --- |
| E1 | 结束日期早于出发日期（N ≤ 0） | 抛出错误，提示"日期不合法" |
| E2 | N = 1（当日往返） | L = 0，仅核算餐费与市内交通 |
| E3 | lateReturn = true 且 N = 1 | L = 1，允许多算 1 晚住宿 |
| E4 | members 为空 | 三项上限与合计均返回 0 |
| E5 | 城市不属于 6 个一类城市 | 归为 CITY_TIER_2 |
| E6 | level 取值非法 | 拒绝提交并抛出错误 |
| E7 | 计算结果出现小数 | Math.round 取整到元 |

# 8  测试用例（单元测试用）

下表数值可直接作为断言期望值，覆盖分房、天数、返程加晚、单人、当日往返等场景。

| 编号 | 城市类别 | 行程 | 人员构成 | 住宿 | 餐费 | 交通 | 合计 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | 二类 | 3天2晚 | 1男1女 · 员工×2 | 1080 | 480 | 300 | 1860 |
| T2 | 二类 | 3天3晚 · 22点后返程 | 1男1女 · 员工×2 | 1620 | 480 | 300 | 2400 |
| T3 | 一类 | 4天3晚 | 2男员工 + 1女高层 | 2550 | 1400 | 800 | 4750 |
| T4 | 二类 | 3天2晚 | 2男1女 · 员工×3 | 1080 | 720 | 450 | 2250 |
| T5 | 一类 | 3天2晚 | 1男中层 + 1男员工 | 800 | 660 | 390 | 1850 |
| T6 | 二类 | 5天4晚 | 1男1女 · 高层×2 | 3040 | 1200 | 1000 | 5240 |
| T7 | 二类 | 3天2晚 | 1名员工（单人） | 540 | 240 | 150 | 930 |
| T8 | 一类 | 1天0晚 · 当日往返 | 1名员工（单人） | 0 | 100 | 50 | 150 |
| T9 | 本地 | 半天 | 4人（不分级别） | 0 | 200 | — | 200 |
| T10 | 本地 | 全天 × 2天 | 6人（不分级别） | 0 | 1200 | — | 1200 |

注：T9、T10 为本地（郑州市区）培训，住宿费为 0，餐费与市内交通费合并核算，合并额计入“餐费”列（“—”表示已并入餐费）。

# 9  实现约定

calculate(input) 为纯函数，无副作用；前端在表单提交前调用，结果写入只读字段。

金额一律 Math.round 取整到元，展示不加小数。

标准表独立存放，政策调标只改数据、不改逻辑。

表单校验：members 至少 1 人；日期格式 yyyy-MM-dd；lateReturn 缺省为 false。

培训费、资料费、往返大交通、景点门票不进入本函数。

小学与幼儿园教师一同外出的，分开提交审批单、发票分开开具，不在本工具内合并计算。

本地（郑州市区）培训走独立分支：住宿费恒为 0，餐费与市内交通合并按半天 50 元/人、全天 100 元/人计算。
