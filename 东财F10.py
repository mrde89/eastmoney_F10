import requests
import pandas as pd
import time
import  re
import random
import json


"""
以下信息都是通过东方财富网获取的，
URL：https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH600176&color=b#/cwfx
以上是以600176为例的获取财务数据
"""

def parse_capital(val, hk_rate=0.92, usd_rate=7.25):
    """
    解析资金金额字符串，转换为数字。单位：人民币元
    hk_rate: 港元汇率，默认0.92
    usd_rate: 美元汇率，默认7.25
    """
    if pd.isna(val):
        return None
    num = float(re.findall(r"[\d\.]+", val)[0])
    if "亿元" in val:
        return round(num*1e8, 2)
    elif "万元" in val:
        return round(num * 1e4, 2)
    elif "亿港元" in val:
        return round(num * hk_rate*1e8, 2)
    elif "万港元" in val:
        return round(num * 1e4 * hk_rate, 2)
    elif "亿美元" in val:
        return round(num * usd_rate*1e8, 2)
    elif "万美元" in val:
        return round(num * 1e4 * usd_rate, 2)
    else:
        return None

def encode(code: str):
    if code.startswith(("6","900")):
        code = code+".SH"
    elif code.startswith(("0","3","2")):
        code = code+".SZ"
    elif code.startswith(("4","8","92")):
        code = code+".BJ"
    else:
        raise ValueError("Invalid stock code")
    return code

def 日K线(code: str, fqt: str = '1',cn = True,指数 = False,recent_days = '10000'):
    """
    获取指定股票的K线数据并返回DataFrame
    :param code: 股票代码（如 '000333'），当指数为True时，请传入指数代码（如 '1.000001'）
    :param fqt: 复权选项（'0'-不复权，'1'-前复权，'2'-后复权）
    :return: pandas.DataFrame
    :cn: 是否返回中文列名
    :指数: 指数切换选项，如果为True，输入指数代码返回指数数据
    :recent_days: 获取最近多少天的数据,默认值10000，基本上可以获取在多数股票的全部数据
    返回值为DataFrame
    """
    if not 指数:
        prefix_map = {
                ('0', '3', '2'): '0.',
                ('6', '900'): '1.',
                ('4', '8', '92'): '0.',
            }

        # 遍历前缀映射表，匹配股票代码的前缀
        for prefixes, prefix in prefix_map.items():
            if code.startswith(prefixes):
                secid = f"{prefix}{code}"
    else:
        """
        加前缀，上证相关加1.， 深证相关加0.，中证相关加2.
        详情参照如下链接：
        https://quote.eastmoney.com/center/gridlist.html#index_sh
        """
        prefix_map = {
            ('0', '8'):'1.',
            ('3','987','480'):'0.',
            ('93','H','CE'):'2.'
        }
        # 遍历前缀映射表，匹配股票代码的前缀
        for prefixes, prefix in prefix_map.items():
            if code.startswith(prefixes):
                secid = f"{prefix}{code}"
    url = "http://54.push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        # 'cb': 'jQuery3510849079491566346_1753516649858',
        'secid': secid,
        'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
        'fields1': 'f1,f2,f3,f4,f5,f6',
        'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61',
        'klt': '101',
        'fqt': fqt,
        'beg': '0',
        'end': '20500101',
        'lmt': recent_days,
    }

    response = requests.get(url, params=params)
    data = response.json()
    result = data['data']['klines']

    columns = [
        "日期", "开盘价", "收盘价", "最高价", "最低价", "成交量", "成交额",
        "振幅(%)", "涨跌幅(%)", "涨跌", "换手率(%)"
    ]
    columns_E =[
        'date','open', 'close', 'high', 'low', 'volume', 'amount',
        "amplitude", "change_percent", "change", "turnover_rate"
    ]
    data_list = [item.split(',') for item in result]
    if cn:
        df = pd.DataFrame(data_list, columns=columns)
        for col in columns[1:]:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    else:
        df = pd.DataFrame(data_list, columns=columns_E)
        for col in columns_E[1:]:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    return df

def 个股发行信息(code: str):
    """
    获取东方财富证券发行信息。
    
    参数：
    - secucode: 股票代码，例如 "000001"
    
    返回：
    - 返回 dateframe，或 None（请求失败）
    """
    code = encode(code)

    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "Accept": "*/*",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "Host": "datacenter.eastmoney.com",
        "Origin": "https://emweb.securities.eastmoney.com",
        "Pragma": "no-cache",
        "Referer": "https://emweb.securities.eastmoney.com/",
        "Sec-Ch-Ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_PCF10_ORG_ISSUEINFO",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": 1,
        "sortTypes": "",
        "sortColumns": "",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))  # 当前时间戳，用于绕过缓存
    }

    try:
        response = requests.get(url=url, headers=headers,params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                cols_map = {
                    'SECURITY_CODE': "股票代码",
                    "STR_BAOJIAN": "保荐机构",
                    "STR_ZHUCHENGXIAO": "主承销商",
                    "FOUND_DATE": "成立日期",
                    "LISTING_DATE": "上市日期",
                    "AFTER_ISSUE_PE": "发行市盈率(倍)",
                    "ONLINE_ISSUE_DATE": "网上发行日期",
                    "ISSUE_WAY": "发行方式",
                    "PAR_VALUE": "每股面值",
                    "TOTAL_ISSUE_NUM": "发行量",
                    "ISSUE_PRICE": "每股发行价(元)",
                    "DEC_SUMISSUEFEE": "发行费用(元)",
                    "TOTAL_FUNDS": "发行总市值(元)",
                    "NET_RAISE_FUNDS": "募集资金净额(元)",
                    "OPEN_PRICE": "首日开盘价(元)",
                    "CLOSE_PRICE": "首日收盘价(元)",
                    "TURNOVERRATE": "首日换手率",
                    "HIGH_PRICE": "首日最高价(元)",
                    "OFFLINE_VAP_RATIO": "网下配售中签率",
                    "ONLINE_ISSUE_LWR": "定价中签率"
                }
                df.rename(columns=cols_map, inplace=True)

                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 获取行业类型(code: str) -> str:
    """
    根据股票代码获取其所属行业类型（保险、银行、证券等）

    参数：
        code (str): 股票代码，例如 "600000"

    返回：
        str: 行业类型，如 '保险', '银行', '证券' 等
    """
    df = 个股基本信息(code)
    if not df.empty:
        industry = df['所属东财行业'].iloc[0]  # 取第一行数据

        # 判断字符串中是否包含关键词
        
        if '证券' in industry:
            return '证券'
        elif '保险' in industry:
            return '保险'
        elif '其他非银行金融' in industry:
            return '其他非银行金融'
        elif '银行' in industry:
            return '银行'
        else:
            # 默认返回最后一个部分，去除空格
            parts = industry.split('-')
            return parts[-1].strip()
    else:
        raise ValueError(f"无法获取 {code} 的行业信息")

def 个股基本信息(code: str):
    """
    获取东方财富证券基本信息。
    
    参数：
    - code: 股票代码，例如 "000001"
    
    返回：
    - 返回 DataFrame，或空 DataFrame（请求失败或无数据）
    """
    code  = encode(code)

    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "Accept": "*/*",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "Host": "datacenter.eastmoney.com",
        "Origin": "https://emweb.securities.eastmoney.com",
        "Pragma": "no-cache",
        "Referer": "https://emweb.securities.eastmoney.com/",
        "Sec-Ch-Ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_BASIC_ORGINFO",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": 1,
        "sortTypes": "",
        "sortColumns": "",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    try:
        response = requests.get(url=url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                cols_map ={
                    "ORG_NAME": "公司名称",
                    "ORG_NAME_EN": "英文名称",
                    "STR_CODEA": "A股代码",
                    "STR_NAMEA": "A股简称",
                    "EXPAND_NAME_ABBR": "A股扩位简称",
                    "FORMERNAME": "曾用名",
                    "STR_CODEB": "B股代码",
                    "STR_NAMEB": "B股简称",
                    "STR_CODEH": "H股代码",
                    "STR_NAMEH": "H股简称",
                    "SECURITY_TYPE": "证券类别",
                    "EM2016": "所属东财行业",
                    "TRADE_MARKET": "上市交易所",
                    "INDUSTRYCSRC1": "所属证监会行业",
                    "PRESIDENT": "总经理",
                    "LEGAL_PERSON": "法人代表",
                    "SECRETARY": "董秘",
                    "CHAIRMAN": "董事长",
                    "SECPRESENT": "证券事务代表",
                    "INDEDIRECTORS": "独立董事",
                    "ORG_TEL": "联系电话",
                    "ORG_EMAIL": "电子信箱",
                    "ORG_FAX": "传真",
                    "ORG_WEB": "公司网址",
                    "ADDRESS": "办公地址",
                    "REG_ADDRESS": "注册地址",
                    "PROVINCE": "区域",
                    "ADDRESS_POSTCODE": "邮政编码",
                    "REG_CAPITAL": "注册资本",
                    "REG_NUM": "工商登记",
                    "EMP_NUM": "雇员人数",
                    "TATOLNUMBER": "管理人员人数",
                    "LAW_FIRM": "律师事务所",
                    "ACCOUNTFIRM_NAME": "会计师事务所",
                    "ORG_PROFILE": "公司简介",
                    "BUSINESS_SCOPE": "经营范围",
                    "LISTING_DATE": "上市日期",
                    "FOUND_DATE":  "成立日期",
                    "MAIN_BUSINESS": "主营业务",
                    "ORG_CODE": "机构代码",
                    "SECURITY_NAME_ABBR":  "证券简称",
                    "TRADE_MARKETT": "交易市场",
                    "ACTUAL_HOLDER": "实际控制人",
                }
                df.rename(columns=cols_map, inplace=True)
                #删除掉所有空列
                # df.dropna(axis= 1,how='all', inplace=True)

                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 主要财务指标(code: str) -> pd.DataFrame:
    """
    从东方财富网获取指定股票的主要财务数据，并返回DataFrame格式。

    参数：
        secucode (str): 股票代码（如 '600176.SH'）

    返回：
        pd.DataFrame: 财务数据的DataFrame，如果失败则返回空DataFrame。
    """
    code  = encode(code)
    base_url = "https://datacenter.eastmoney.com/securities/api/data/get"
    
    params = {
        "type": "RPT_F10_FINANCE_MAINFINADATA",
        "sty": "APP_F10_MAINFINADATA",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "p": 1,
        "ps": 200,
        "sr": -1,
        "st": "REPORT_DATE",
        "source": "HSF10",
        "client": "PC"
    }

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    try:
        response = requests.get(base_url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        json_data = response.json()

        # 提取 result.data 并转为 DataFrame
        data = json_data.get("result", {}).get("data", [])
        df = pd.DataFrame(data)

        #更名字典
        colmap = {
            'SECUCODE': '证券代码',
            'SECURITY_CODE': '股票代码',
            'SECURITY_NAME_ABBR': '股票简称',
            'ORG_CODE': '机构代码',
            'ORG_TYPE': '机构类型',
            'REPORT_DATE': '报告期',
            'REPORT_TYPE': '报告类型',
            'REPORT_DATE_NAME': '报告期名称',
            'SECURITY_TYPE_CODE': '证券类型代码',
            'NOTICE_DATE': '公告日期',
            'UPDATE_DATE': '更新日期',
            'CURRENCY': '货币单位',
            'EPSJB': '每股收益(基本)',
            'EPSKCJB': '每股收益(扣非)',
            'EPSXS': '每股收益(稀释)',
            'BPS': '每股净资产',
            'MGZBGJ': '每股资本公积',
            'MGWFPLR': '每股未分配利润',
            'MGJYXJJE': '每股经营现金流',
            'TOTALOPERATEREVE': '营业总收入',
            'MLR': '毛利润',
            'PARENTNETPROFIT': '归母净利润',
            'KCFJCXSYJLR': '扣非净利润',
            'TOTALOPERATEREVETZ': '营业总收入同比增长',
            'PARENTNETPROFITTZ': '归母净利润同比增长',
            'KCFJCXSYJLRTZ': '扣非净利润同比增长',
            'YYZSRGDHBZC': '营业总收入滚动环比增长',
            'NETPROFITRPHBZC': '归母净利润滚动环比增长',
            'KFJLRGDHBZC': '扣非净利润滚动环比增长',
            'ROEJQ': '净资产收益率(加权)',
            'ROEKCJQ': '净资产收益率(扣非加权)',
            'ZZCJLL': '总资产净利率',
            'XSJLL': '销售净利率',
            'XSMLL': '销售毛利率',
            'YSZKYYSR': '应收账款/营业收入',
            'XSJXLYYSR': '销售净现金流/营业收入',
            'JYXJLYYSR': '经营现金流/营业收入',
            'TAXRATE': '税负率',
            'LD': '流动比率',
            'SD': '速动比率',
            'XJLLB': '现金流量比率',
            'ZCFZL': '资产负债率',
            'QYCS': '权益乘数',
            'CQBL': '产权比率',
            'ZZCZZTS': '总资产周转天数',
            'CHZZTS': '存货周转天数',
            'YSZKZZTS': '应收账款周转天数',
            'TOAZZL': '总资产周转率',
            'CHZZL': '存货周转率',
            'YSZKZZL': '应收账款周转率',
            'TOTALDEPOSITS': '总存款',
            'GROSSLOANS': '总贷款',
            'LTDRR': '存贷比',
            'NEWCAPITALADER': '新增资本充足率',
            'HXYJBCZL': '核心一级资本充足率',
            'NONPERLOAN': '不良贷款',
            'BLDKBBL': '不良贷款比率',
            'NZBJE': '内在价值',
            'TOTAL_ROI': '总投资收益率',
            'NET_ROI': '净投资收益率',
            'EARNED_PREMIUM': '已赚保费',
            'COMPENSATE_EXPENSE': '赔付支出',
            'SURRENDER_RATE_LIFE': '寿险退保率',
            'SOLVENCY_AR': '偿付能力充足率',
            'JZB': '净资本',
            'JZC': '净资产',
            'JZBJZC': '净资本/净资产',
            'ZYGPGMJZC': '自有公募基金净资产',
            'ZYGDSYLZQJZB': '自营固定收益证券净资本',
            'YYFXZB': '营业风险资本',
            'JJYWFXZB': '基金业务风险资本',
            'ZQZYYWFXZB': '证券自营业务风险资本',
            'ZQCXYWFXZB': '证券承销业务风险资本',
            'RZRQYWFXZB': '融资融券业务风险资本',
            'EPSJBTZ': '每股收益(基本)同比增长',
            'BPSTZ': '每股净资产同比增长',
            'MGZBGJTZ': '每股资本公积同比增长',
            'MGWFPLRTZ': '每股未分配利润同比增长',
            'MGJYXJJETZ': '每股经营现金流同比增长',
            'ROEJQTZ': '净资产收益率(加权)同比增长',
            'ZZCJLLTZ': '总资产净利率同比增长',
            'ZCFZLTZ': '资产负债率同比变化',
            'REPORT_YEAR': '报告年度',
            'ROIC': '投入资本回报率',
            'ROICTZ': '投入资本回报率同比',
            'NBV_LIFE': '寿险新业务价值',
            'NBV_RATE': '新业务价值率',
            'NHJZ_CURRENT_AMT': '年化净值当前金额',
            'DJD_TOI_YOY': '剔除定增营业总收入同比',
            'DJD_DPNP_YOY': '剔除定增归母净利润同比',
            'DJD_DEDUCTDPNP_YOY': '剔除定增扣非净利润同比',
            'DJD_TOI_QOQ': '剔除定增营业总收入环比',
            'DJD_DPNP_QOQ': '剔除定增归母净利润环比',
            'DJD_DEDUCTDPNP_QOQ': '剔除定增扣非净利润环比',
            'XSMLL_TB': '销售毛利率同比',
            'PER_TOI': '人均营业收入',
            'PER_OI': '人均营业利润',
            'PER_EBIT': '人均息税前利润',
            'STAFF_NUM': '员工人数',
            'AVG_TOI': '人均营业总收入',
            'AVG_NET_PROFIT': '人均净利润', 
            'PREPAID_ACCOUNTS_RATIO': '预付账款占比',
            'ACCOUNTS_PAYABLE_TR': '应付账款周转率',
            'FIXED_ASSET_TR': '固定资产周转率',
            'CURRENT_ASSET_TR': '流动资产周转率',
            'PREPAID_ACCOUNTS_TDAYS': '预付账款周转天数',
            'PAYABLE_TDAYS': '应付账款周转天数',
            'OPERATE_CYCLE': '经营周期',
            'GUARD_SPEED_RATIO': '保守速动比率',
            'CASH_RATIO': '现金比率',
            'INTEREST_COVERAGE_RATIO': '利息保障倍数',
            'CA_TA': '流动资产/总资产',
            'NCA_TA': '非流动资产/总资产',
            'LIQUIDATION_RATIO': '清偿能力比率',
            'INTEREST_DEBT_RATIO': '带息负债比',
            'FC_LIABILITIES': '金融负债',
            'FCFF_FORWARD': '未来自由现金流',
            'FCFF_BACK': '历史自由现金流',
            'SS_OI': '所属行业营业收入',
            'SS_TA': '所属行业总资产',
            'NCO_OP': '经营性净现金流',
            'NCO_NETPROFIT': '净利润折现值',
            'NCO_FIXED': '折旧/固定资产',
            'FIRST_ADEQUACY_RATIO': '一级资本充足率',
            'NET_INTEREST_SPREAD': '利差',
            'NET_INTEREST_MARGIN': '净利差率',
            'LOAN_ADVANCES': '贷款及垫款',
            'NON_PERFORMING_LOAN': '不良贷款余额',
            'OVERDUE_LOANS': '逾期贷款',
            'LOAN_PROVISION_RATIO': '贷款拨备覆盖率',
            'REVENUE_RATIO': '收入占比',
            'LIABILITY': '负债总额',
            'CAPITAL_PROVISIONS_SUM': '资本准备金总额',
            'RISK_COVERAGE': '风险覆盖率',
            'CAPITAL_LEVERAGE_RATIO': '资本杠杆率',
            'LIQUIDITY_COVERAGE_RATIO': '流动性覆盖率',
            'NET_FUNDING_RATIO': '净稳定资金比率',
            'NET_CAPITAL_LIABILITIES': '净资本负债',
            'NET_ASSETS_LIABILITIES': '净资产负债率',
            'PROPRIETARY_CAPITAL': '自有资本'
        }
        df.rename(columns=colmap,inplace=True)

        return df

    except requests.RequestException as e:
        print(f"请求失败：{e}")
        return pd.DataFrame()

def 利润表_单季(code: str, report_dates: list = None, page_size: int = 300) -> pd.DataFrame:
    """
    获取东方财富网指定股票的单季利润科目相关数据，返回DataFrame。

    参数:
        code (str): 股票代码（如 '300059'）
        report_dates (list): 报告期列表（如 ['20250331', '20241231']），不传则默认近5期
        page_size (int): 返回条数，默认300

    返回:
        pd.DataFrame: 主要业务构成数据，失败返回空DataFrame
    """
    # 动态获取行业类型
    industry_type = 获取行业类型(code)

    # 构造 type 和 sty 的前缀
    report_prefix = {
        '保险': 'I',
        '银行': 'B',
        '证券': 'S',
        '其他非银行金融':'S',
    }.get(industry_type, 'G')  # 默认为G

    code = encode(code)
    base_url = "https://datacenter.eastmoney.com/securities/api/data/get"

    

    if report_dates is None:
        #下载全部数据
        filter_str = f'(SECUCODE="{code}")'
    else:
        dates = []
        for date in report_dates:
            dates.append(date[:4] +'-'+ date[4:6] +'-'+ date[6:8])  # 格式化日期为 YYYY-MM-DD
        report_dates_str = ",".join([f"'{d}'" for d in dates])
        filter_str = f'(SECUCODE="{code}")(REPORT_DATE in ({report_dates_str}))'

    params = {
        "type": f"RPT_F10_FINANCE_{report_prefix}INCOMEQC",
        "sty": f"PC_F10_{report_prefix}INCOMEQC",
        "filter": filter_str,
        "p": 1,
        "ps": page_size,
        "sr": -1,
        "st": "REPORT_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    colmap = {
        "SECUCODE": "证券代码",
        "SECURITY_CODE": "证券代码",
        "SECURITY_NAME_ABBR": "证券简称",
        "ORG_CODE": "机构代码",
        "ORG_TYPE": "机构类型",
        "REPORT_DATE": "报告日",
        "REPORT_TYPE": "报告类型",
        "REPORT_DATE_NAME": "报告期名称",
        "SECURITY_TYPE_CODE": "证券类型代码",
        "NOTICE_DATE": "公告日期",
        "UPDATE_DATE": "更新日期",
        "CURRENCY": "货币",
        "OPINION_TYPE": "审计意见类型",
        "OSOPINION_TYPE": "其他审计意见类型",
        "TOTAL_OPERATE_INCOME": "营业总收入",
        "TOTAL_OPERATE_INCOME_QOQ": "营业总收入环比",
        "OPERATE_INCOME": "主营业务收入",
        "OPERATE_INCOME_QOQ": "主营业务收入环比",
        "INTEREST_INCOME": "利息收入",
        "INTEREST_INCOME_QOQ": "利息收入环比",
        "EARNED_PREMIUM": "已赚保费",
        "EARNED_PREMIUM_QOQ": "已赚保费环比",
        "FEE_COMMISSION_INCOME": "手续费及佣金收入",
        "FEE_COMMISSION_INCOME_QOQ": "手续费及佣金收入环比",
        "OTHER_BUSINESS_INCOME": "其他业务收入",
        "OTHER_BUSINESS_INCOME_QOQ": "其他业务收入环比",
        "TOI_OTHER": "其他营业收入",
        "TOI_OTHER_QOQ": "其他营业收入环比",
        "TOTAL_OPERATE_COST": "营业总成本",
        "TOTAL_OPERATE_COST_QOQ": "营业总成本环比",
        "OPERATE_COST": "主营业务成本",
        "OPERATE_COST_QOQ": "主营业务成本环比",
        "INTEREST_EXPENSE": "利息支出",
        "INTEREST_EXPENSE_QOQ": "利息支出环比",
        "FEE_COMMISSION_EXPENSE": "手续费及佣金支出",
        "FEE_COMMISSION_EXPENSE_QOQ": "手续费及佣金支出环比",
        "RESEARCH_EXPENSE": "研发费用",
        "RESEARCH_EXPENSE_QOQ": "研发费用环比",
        "SURRENDER_VALUE": "退保金",
        "SURRENDER_VALUE_QOQ": "退保金环比",
        "NET_COMPENSATE_EXPENSE": "赔付支出净额",
        "NET_COMPENSATE_EXPENSE_QOQ": "赔付支出净额环比",
        "NET_CONTRACT_RESERVE": "提取保险合同准备金净额",
        "NET_CONTRACT_RESERVE_QOQ": "提取保险合同准备金净额环比",
        "POLICY_BONUS_EXPENSE": "保单红利支出",
        "POLICY_BONUS_EXPENSE_QOQ": "保单红利支出环比",
        "REINSURE_EXPENSE": "分保费用",
        "REINSURE_EXPENSE_QOQ": "分保费用环比",
        "OTHER_BUSINESS_COST": "其他业务成本",
        "OTHER_BUSINESS_COST_QOQ": "其他业务成本环比",
        "OPERATE_TAX_ADD": "营业税金及附加",
        "OPERATE_TAX_ADD_QOQ": "营业税金及附加环比",
        "SALE_EXPENSE": "销售费用",
        "SALE_EXPENSE_QOQ": "销售费用环比",
        "MANAGE_EXPENSE": "管理费用",
        "MANAGE_EXPENSE_QOQ": "管理费用环比",
        "ME_RESEARCH_EXPENSE": "管理费用-研发费用",
        "ME_RESEARCH_EXPENSE_QOQ": "管理费用-研发费用环比",
        "FINANCE_EXPENSE": "财务费用",
        "FINANCE_EXPENSE_QOQ": "财务费用环比",
        "FE_INTEREST_EXPENSE": "财务费用-利息支出",
        "FE_INTEREST_EXPENSE_QOQ": "财务费用-利息支出环比",
        "FE_INTEREST_INCOME": "财务费用-利息收入",
        "FE_INTEREST_INCOME_QOQ": "财务费用-利息收入环比",
        "ASSET_IMPAIRMENT_LOSS": "资产减值损失",
        "ASSET_IMPAIRMENT_LOSS_QOQ": "资产减值损失环比",
        "CREDIT_IMPAIRMENT_LOSS": "信用减值损失",
        "CREDIT_IMPAIRMENT_LOSS_QOQ": "信用减值损失环比",
        "OTHER_INCOME": "其他收益",
        "OTHER_INCOME_QOQ": "其他收益环比",
        "TOC_OTHER": "其他营业成本",
        "TOC_OTHER_QOQ": "其他营业成本环比",
        "INVEST_INCOME": "投资收益",
        "INVEST_INCOME_QOQ": "投资收益环比",
        "INVEST_JOINT_INCOME": "联营企业和合营企业投资收益",
        "INVEST_JOINT_INCOME_QOQ": "联营企业和合营企业投资收益环比",
        "ACF_END_INCOME": "以公允价值计量且变动计入当期损益的金融资产到期收益",
        "ACF_END_INCOME_QOQ": "以公允价值计量且变动计入当期损益的金融资产到期收益环比",
        "EXCHANGE_INCOME": "汇兑收益",
        "EXCHANGE_INCOME_QOQ": "汇兑收益环比",
        "NET_EXPOSURE_INCOME": "净敞口套期收益",
        "NET_EXPOSURE_INCOME_QOQ": "净敞口套期收益环比",
        "FAIRVALUE_CHANGE_INCOME": "公允价值变动损益",
        "FAIRVALUE_CHANGE_INCOME_QOQ": "公允价值变动损益环比",
        "ASSET_DISPOSAL_INCOME": "资产处置收益",
        "ASSET_DISPOSAL_INCOME_QOQ": "资产处置收益环比",
        "CREDIT_IMPAIRMENT_INCOME": "信用减值损失新",
        "CREDIT_IMPAIRMENT_INCOME_QOQ": "信用减值损失新环比",
        "ASSET_IMPAIRMENT_INCOME": "资产减值损失新",
        "ASSET_IMPAIRMENT_INCOME_QOQ": "资产减值损失新环比",
        "OPERATE_PROFIT": "营业利润",
        "OPERATE_PROFIT_QOQ": "营业利润环比",
        "NONBUSINESS_INCOME": "非经常性损益-营业外收入",
        "NONBUSINESS_INCOME_QOQ": "非经常性损益-营业外收入环比",
        "NONCURRENT_DISPOSAL_INCOME": "非流动资产处置利得",
        "NONCURRENT_DISPOSAL_INCOME_QOQ": "非流动资产处置利得环比",
        "NONBUSINESS_EXPENSE": "非经常性损益-营业外支出",
        "NONBUSINESS_EXPENSE_QOQ": "非经常性损益-营业外支出环比",
        "NONCURRENT_DISPOSAL_LOSS": "非流动资产处置损失",
        "NONCURRENT_DISPOSAL_LOSS_QOQ": "非流动资产处置损失环比",
        "OPERATE_PROFIT_OTHER": "其他调整项-营业利润",
        "OPERATE_PROFIT_OTHER_QOQ": "其他调整项-营业利润环比",
        "OPERATE_PROFIT_BALANCE": "营业利润平衡项目",
        "OPERATE_PROFIT_BALANCE_QOQ": "营业利润平衡项目环比",
        "TOTAL_PROFIT": "利润总额",
        "TOTAL_PROFIT_QOQ": "利润总额环比",
        "EFFECT_TP_OTHER": "其他影响利润总额项目",
        "EFFECT_TP_OTHER_QOQ": "其他影响利润总额项目环比",
        "TOTAL_PROFIT_BALANCE": "利润总额余额",
        "TOTAL_PROFIT_BALANCE_QOQ": "利润总额余额环比",
        "INCOME_TAX": "所得税费用",
        "INCOME_TAX_QOQ": "所得税费用环比",
        "NETPROFIT": "净利润",
        "NETPROFIT_QOQ": "净利润环比",
        "CONTINUED_NETPROFIT": "持续经营净利润",
        "CONTINUED_NETPROFIT_QOQ": "持续经营净利润环比",
        "DISCONTINUED_NETPROFIT": "终止经营净利润",
        "DISCONTINUED_NETPROFIT_QOQ": "终止经营净利润环比",
        "NETPROFIT_OTHER": "其他调整项-净利润",
        "NETPROFIT_OTHER_QOQ": "其他调整项-净利润环比",
        "NETPROFIT_BALANCE": "净利润余额",
        "NETPROFIT_BALANCE_QOQ": "净利润余额环比",
        "EFFECT_NETPROFIT_OTHER": "其他影响净利润项目",
        "EFFECT_NETPROFIT_OTHER_QOQ": "其他影响净利润项目环比",
        "EFFECT_NETPROFIT_BALANCE": "净利润余额影响",
        "EFFECT_NETPROFIT_BALANCE_QOQ": "净利润余额影响环比",
        "UNCONFIRM_INVEST_LOSS": "未确认投资损失",
        "UNCONFIRM_INVEST_LOSS_QOQ": "未确认投资损失环比",
        "MINORITY_INTEREST": "少数股东损益",
        "MINORITY_INTEREST_QOQ": "少数股东损益环比",
        "PARENT_NETPROFIT": "归属于母公司所有者的净利润",
        "PARENT_NETPROFIT_QOQ": "归属于母公司所有者的净利润环比",
        "BASIC_EPS": "基本每股收益",
        "BASIC_EPS_QOQ": "基本每股收益环比",
        "DILUTED_EPS": "稀释每股收益",
        "DILUTED_EPS_QOQ": "稀释每股收益环比",
        "UNABLE_OCI": "不可计入其他综合收益",
        "UNABLE_OCI_QOQ": "不可计入其他综合收益环比",
        "CREDITRISK_FAIRVALUE_CHANGE": "信用风险引起的公允价值变动",
        "CREDITRISK_FAIRVALUE_CHANGE_QOQ": "信用风险引起的公允价值变动环比",
        "OTHERRIGHT_FAIRVALUE_CHANGE": "其他权利公允价值变动",
        "OTHERRIGHT_FAIRVALUE_CHANGE_QOQ": "其他权利公允价值变动环比",
        "SETUP_PROFIT_CHANGE": "设立利润变动",
        "SETUP_PROFIT_CHANGE_QOQ": "设立利润变动环比",
        "RIGHTLAW_UNABLE_OCI": "法律规定不可计入其他综合收益",
        "RIGHTLAW_UNABLE_OCI_QOQ": "法律规定不可计入其他综合收益环比",
        "UNABLE_OCI_OTHER": "其他不可计入其他综合收益",
        "UNABLE_OCI_OTHER_QOQ": "其他不可计入其他综合收益环比",
        "UNABLE_OCI_BALANCE": "不可计入其他综合收益余额",
        "UNABLE_OCI_BALANCE_QOQ": "不可计入其他综合收益余额环比",
        "ABLE_OCI": "可计入其他综合收益",
        "ABLE_OCI_QOQ": "可计入其他综合收益环比",
        "RIGHTLAW_ABLE_OCI": "法律规定可计入其他综合收益",
        "RIGHTLAW_ABLE_OCI_QOQ": "法律规定可计入其他综合收益环比",
        "AFA_FAIRVALUE_CHANGE": "以公允价值计量的金融资产变动",
        "AFA_FAIRVALUE_CHANGE_QOQ": "以公允价值计量的金融资产变动环比",
        "HMI_AFA": "持有至到期投资重分类",
        "HMI_AFA_QOQ": "持有至到期投资重分类环比",
        "CASHFLOW_HEDGE_VALID": "现金流量套期有效部分",
        "CASHFLOW_HEDGE_VALID_QOQ": "现金流量套期有效部分环比",
        "CREDITOR_FAIRVALUE_CHANGE": "债权人公允价值变动",
        "CREDITOR_FAIRVALUE_CHANGE_QOQ": "债权人公允价值变动环比",
        "CREDITOR_IMPAIRMENT_RESERVE": "债权人减值准备",
        "CREDITOR_IMPAIRMENT_RESERVE_QOQ": "债权人减值准备环比",
        "FINANCE_OCI_AMT": "金融工具其他综合收益金额",
        "FINANCE_OCI_AMT_QOQ": "金融工具其他综合收益金额环比",
        "CONVERT_DIFF": "外币折算差额",
        "CONVERT_DIFF_QOQ": "外币折算差额环比",
        "ABLE_OCI_OTHER": "其他可计入其他综合收益",
        "ABLE_OCI_OTHER_QOQ": "其他可计入其他综合收益环比",
        "ABLE_OCI_BALANCE": "可计入其他综合收益余额",
        "ABLE_OCI_BALANCE_QOQ": "可计入其他综合收益余额环比",
        "OCI_OTHER": "其他综合收益其他",
        "OCI_OTHER_QOQ": "其他综合收益其他环比",
        "OCI_BALANCE": "其他综合收益余额",
        "OCI_BALANCE_QOQ": "其他综合收益余额环比",
        "OTHER_COMPRE_INCOME": "其他综合收益",
        "OTHER_COMPRE_INCOME_QOQ": "其他综合收益环比",
        "PARENT_OCI": "归属于母公司所有者的其他综合收益",
        "PARENT_OCI_QOQ": "归属于母公司所有者的其他综合收益环比",
        "MINORITY_OCI": "少数股东其他综合收益",
        "MINORITY_OCI_QOQ": "少数股东其他综合收益环比",
        "PARENT_OCI_OTHER": "母公司其他综合收益其他",
        "PARENT_OCI_OTHER_QOQ": "母公司其他综合收益其他环比",
        "PARENT_OCI_BALANCE": "母公司其他综合收益余额",
        "PARENT_OCI_BALANCE_QOQ": "母公司其他综合收益余额环比",
        "TOTAL_COMPRE_INCOME": "综合收益总额",
        "TOTAL_COMPRE_INCOME_QOQ": "综合收益总额环比",
        "PARENT_TCI": "归属于母公司所有者的综合收益",
        "PARENT_TCI_QOQ": "归属于母公司所有者的综合收益环比",
        "MINORITY_TCI": "少数股东综合收益",
        "MINORITY_TCI_QOQ": "少数股东综合收益环比",
        "EFFECT_TCI_BALANCE": "综合收益余额影响",
        "EFFECT_TCI_BALANCE_QOQ": "综合收益余额影响环比",
        "TCI_OTHER": "其他综合收益",
        "TCI_OTHER_QOQ": "其他综合收益环比",
        "TCI_BALANCE": "综合收益余额",
        "TCI_BALANCE_QOQ": "综合收益余额环比",
        "PRECOMBINE_PROFIT": "合并前利润",
        "PRECOMBINE_PROFIT_QOQ": "合并前利润环比",
        "PRECOMBINE_TCI": "合并前综合收益",
        "PRECOMBINE_TCI_QOQ": "合并前综合收益环比",
        "DEDUCT_PARENT_NETPROFIT": "扣除非经常性损益后的净利润",
        "DEDUCT_PARENT_NETPROFIT_QOQ": "扣除非经常性损益后的净利润环比",
        "TOTAL_OPERATE_INCOME_YOY": "营业总收入同比",
        "OPERATE_INCOME_YOY": "主营业务收入同比",
        "INTEREST_INCOME_YOY": "利息收入同比",
        "EARNED_PREMIUM_YOY": "已赚保费同比",
        "FEE_COMMISSION_INCOME_YOY": "手续费及佣金收入同比",
        "OTHER_BUSINESS_INCOME_YOY": "其他业务收入同比",
        "TOI_OTHER_YOY": "其他营业收入同比",
        "TOTAL_OPERATE_COST_YOY": "营业总成本同比",
        "OPERATE_COST_YOY": "主营业务成本同比",
        "INTEREST_EXPENSE_YOY": "利息支出同比",
        "FEE_COMMISSION_EXPENSE_YOY": "手续费及佣金支出同比",
        "RESEARCH_EXPENSE_YOY": "研发费用同比",
        "SURRENDER_VALUE_YOY": "退保金同比",
        "NET_COMPENSATE_EXPENSE_YOY": "赔付支出净额同比",
        "NET_CONTRACT_RESERVE_YOY": "提取保险合同准备金净额同比",
        "POLICY_BONUS_EXPENSE_YOY": "保单红利支出同比",
        "REINSURE_EXPENSE_YOY": "分保费用同比",
        "OTHER_BUSINESS_COST_YOY": "其他业务成本同比",
        "OPERATE_TAX_ADD_YOY": "营业税金及附加同比",
        "SALE_EXPENSE_YOY": "销售费用同比",
        "MANAGE_EXPENSE_YOY": "管理费用同比",
        "ME_RESEARCH_EXPENSE_YOY": "管理费用-研发费用同比",
        "FINANCE_EXPENSE_YOY": "财务费用同比",
        "FE_INTEREST_EXPENSE_YOY": "财务费用-利息支出同比",
        "FE_INTEREST_INCOME_YOY": "财务费用-利息收入同比",
        "ASSET_IMPAIRMENT_LOSS_YOY": "资产减值损失同比",
        "CREDIT_IMPAIRMENT_LOSS_YOY": "信用减值损失同比",
        "OTHER_INCOME_YOY": "其他收益同比",
        "TOC_OTHER_YOY": "其他营业成本同比",
        "INVEST_INCOME_YOY": "投资收益同比",
        "INVEST_JOINT_INCOME_YOY": "联营企业和合营企业投资收益同比",
        "ACF_END_INCOME_YOY": "以公允价值计量且变动计入当期损益的金融资产到期收益同比",
        "EXCHANGE_INCOME_YOY": "汇兑收益同比",
        "NET_EXPOSURE_INCOME_YOY": "净敞口套期收益同比",
        "FAIRVALUE_CHANGE_INCOME_YOY": "公允价值变动损益同比",
        "ASSET_DISPOSAL_INCOME_YOY": "资产处置收益同比",
        "CREDIT_IMPAIRMENT_INCOME_YOY": "信用减值损失新同比",
        "ASSET_IMPAIRMENT_INCOME_YOY": "资产减值损失新同比",
        "OPERATE_PROFIT_YOY": "营业利润同比",
        "NONBUSINESS_INCOME_YOY": "非经常性损益-营业外收入同比",
        "NONCURRENT_DISPOSAL_INCOME_YOY": "非流动资产处置利得同比",
        "NONBUSINESS_EXPENSE_YOY": "非经常性损益-营业外支出同比",
        "NONCURRENT_DISPOSAL_LOSS_YOY": "非流动资产处置损失同比",
        "OPERATE_PROFIT_OTHER_YOY": "其他调整项-营业利润同比",
        "OPERATE_PROFIT_BALANCE_YOY": "营业利润平衡项目同比",
        "TOTAL_PROFIT_YOY": "利润总额同比",
        "EFFECT_TP_OTHER_YOY": "其他影响利润总额项目同比",
        "TOTAL_PROFIT_BALANCE_YOY": "利润总额余额同比",
        "INCOME_TAX_YOY": "所得税费用同比",
        "NETPROFIT_YOY": "净利润同比",
        "CONTINUED_NETPROFIT_YOY": "持续经营净利润同比",
        "DISCONTINUED_NETPROFIT_YOY": "终止经营净利润同比",
        "NETPROFIT_OTHER_YOY": "其他调整项-净利润同比",
        "NETPROFIT_BALANCE_YOY": "净利润余额同比",
        "EFFECT_NETPROFIT_OTHER_YOY": "其他影响净利润项目同比",
        "EFFECT_NETPROFIT_BALANCE_YOY": "净利润余额影响同比",
        "UNCONFIRM_INVEST_LOSS_YOY": "未确认投资损失同比",
        "MINORITY_INTEREST_YOY": "少数股东损益同比",
        "PARENT_NETPROFIT_YOY": "归属于母公司所有者的净利润同比",
        "BASIC_EPS_YOY": "基本每股收益同比",
        "DILUTED_EPS_YOY": "稀释每股收益同比",
        "UNABLE_OCI_YOY": "不可计入其他综合收益同比",
        "CREDITRISK_FAIRVALUE_CHANGE_YOY": "信用风险引起的公允价值变动同比",
        "OTHERRIGHT_FAIRVALUE_CHANGE_YOY": "其他权利公允价值变动同比",
        "SETUP_PROFIT_CHANGE_YOY": "设立利润变动同比",
        "RIGHTLAW_UNABLE_OCI_YOY": "法律规定不可计入其他综合收益同比",
        "UNABLE_OCI_OTHER_YOY": "其他不可计入其他综合收益同比",
        "UNABLE_OCI_BALANCE_YOY": "不可计入其他综合收益余额同比",
        "ABLE_OCI_YOY": "可计入其他综合收益同比",
        "RIGHTLAW_ABLE_OCI_YOY": "法律规定可计入其他综合收益同比",
        "AFA_FAIRVALUE_CHANGE_YOY": "以公允价值计量的金融资产变动同比",
        "HMI_AFA_YOY": "持有至到期投资重分类同比",
        "CASHFLOW_HEDGE_VALID_YOY": "现金流量套期有效部分同比",
        "CREDITOR_FAIRVALUE_CHANGE_YOY": "债权人公允价值变动同比",
        "CREDITOR_IMPAIRMENT_RESERVE_YOY": "债权人减值准备同比",
        "FINANCE_OCI_AMT_YOY": "金融工具其他综合收益金额同比",
        "CONVERT_DIFF_YOY": "外币折算差额同比",
        "ABLE_OCI_OTHER_YOY": "其他可计入其他综合收益同比",
        "ABLE_OCI_BALANCE_YOY": "可计入其他综合收益余额同比",
        "OCI_OTHER_YOY": "其他综合收益其他同比",
        "OCI_BALANCE_YOY": "其他综合收益余额同比",
        "OTHER_COMPRE_INCOME_YOY": "其他综合收益同比",
        "PARENT_OCI_YOY": "归属于母公司所有者的其他综合收益同比",
        "MINORITY_OCI_YOY": "少数股东其他综合收益同比",
        "PARENT_OCI_OTHER_YOY": "母公司其他综合收益其他同比",
        "PARENT_OCI_BALANCE_YOY": "母公司其他综合收益余额同比",
        "TOTAL_COMPRE_INCOME_YOY": "综合收益总额同比",
        "PARENT_TCI_YOY": "归属于母公司所有者的综合收益同比",
        "MINORITY_TCI_YOY": "少数股东综合收益同比",
        "EFFECT_TCI_BALANCE_YOY": "综合收益余额影响同比",
        "TCI_OTHER_YOY": "其他综合收益同比",
        "TCI_BALANCE_YOY": "综合收益余额同比",
        "PRECOMBINE_PROFIT_YOY": "合并前利润同比",
        "PRECOMBINE_TCI_YOY": "合并前综合收益同比",
        "DEDUCT_PARENT_NETPROFIT_YOY": "扣除非经常性损益后的净利润同比",
        "INTEREST_NI": "利息净收入",
        "FEE_COMMISSION_NI": "手续费及佣金净收入",
        "OPERATE_INCOME_OTHER": "其他营业收入",
        "OPERATE_INCOME_BALANCE": "营业总收入平衡项目",
        "OPERATE_EXPENSE": "营业支出",
        "BUSINESS_MANAGE_EXPENSE": "管理费用",
        "OPERATE_EXPENSE_OTHER": "其他营业支出",
        "OPERATE_EXPENSE_BALANCE": "营业总支出平衡项目",
        "INTEREST_NI_QOQ": "利息净收入环比",
        "FEE_COMMISSION_NI_QOQ": "手续费及佣金净收入环比",
        "OPERATE_INCOME_OTHER_QOQ": "其他营业收入环比",
        "OPERATE_INCOME_BALANCE_QOQ": "营业总收入平衡项目环比",
        "OPERATE_EXPENSE_QOQ": "营业支出环比",
        "BUSINESS_MANAGE_EXPENSE_QOQ": "管理费用环比",
        "OPERATE_EXPENSE_OTHER_QOQ": "其他营业支出环比",
        "OPERATE_EXPENSE_BALANCE_QOQ": "营业总支出平衡项目环比",
        "INTEREST_NI_YOY": "利息净收入同比",
        "FEE_COMMISSION_NI_YOY": "手续费及佣金净收入同比",
        "OPERATE_INCOME_OTHER_YOY": "其他营业收入同比",
        "OPERATE_INCOME_BALANCE_YOY": "营业总收入平衡项目同比",
        "OPERATE_EXPENSE_YOY": "营业支出同比",
        "BUSINESS_MANAGE_EXPENSE_YOY": "管理费用同比",
        "OPERATE_EXPENSE_OTHER_YOY": "其他营业支出同比",
        "OPERATE_EXPENSE_BALANCE_YOY": "营业总支出平衡项目同比",
        "INSURANCE_INCOME": "已赚保费",
        "INSURANCE_INCOME_QOQ": "已赚保费环比",
        "REINSURE_INCOME": "再保险收入",
        "REINSURE_INCOME_QOQ": "再保险收入环比",
        "REINSURE_PREMIUM": "分保保费",
        "REINSURE_PREMIUM_QOQ": "分保保费环比",
        "EXTRACT_UNEXPIRE_RESERVE": "提取未到期责任准备金",
        "EXTRACT_UNEXPIRE_RESERVE_QOQ": "提取未到期责任准备金环比",
        "EARNED_PREMIUM_BALANCE": "已赚保费平衡项目",
        "EARNED_PREMIUM_BALANCE_QOQ": "已赚保费平衡项目环比",
        "BANK_INTEREST_NI": "银行利息净收入",
        "BANK_INTEREST_NI_QOQ": "银行利息净收入环比",
        "BANK_INTEREST_INCOME": "银行利息收入",
        "BANK_INTEREST_INCOME_QOQ": "银行利息收入环比",
        "BANK_INTEREST_EXPENSE": "银行利息支出",
        "BANK_INTEREST_EXPENSE_QOQ": "银行利息支出环比",
        "UNINSURANCE_CNI": "非保险业务净收入",
        "UNINSURANCE_CNI_QOQ": "非保险业务净收入环比",
        "UNINSURANCE_CI": "非保险业务收入",
        "UNINSURANCE_CI_QOQ": "非保险业务收入环比",
        "UNINSURANCE_CE": "非保险业务支出",
        "UNINSURANCE_CE_QOQ": "非保险业务支出环比",
        "FAIRVALUE_CHANGE": "公允价值变动损益",
        "FAIRVALUE_CHANGE_QOQ": "公允价值变动损益环比",
        "COMPENSATE_EXPENSE": "赔付支出",
        "COMPENSATE_EXPENSE_QOQ": "赔付支出环比",
        "AMORTIZE_COMPENSATE_EXPENSE": "摊回赔付支出",
        "AMORTIZE_COMPENSATE_EXPENSE_QOQ": "摊回赔付支出环比",
        "EXTRACT_INSURANCE_RESERVE": "提取保险责任准备金",
        "EXTRACT_INSURANCE_RESERVE_QOQ": "提取保险责任准备金环比",
        "AMORTIZE_INSURANCE_RESERVE": "摊回保险责任准备金",
        "AMORTIZE_INSURANCE_RESERVE_QOQ": "摊回保险责任准备金环比",
        "AMORTIZE_REINSURE_EXPENSE": "摊回分保费用",
        "AMORTIZE_REINSURE_EXPENSE_QOQ": "摊回分保费用环比",
        "FAIRVALUE_CHANGE_YOY": "公允价值变动损益同比",
        "INSURANCE_INCOME_YOY": "已赚保费同比",
        "REINSURE_INCOME_YOY": "再保险收入同比",
        "REINSURE_PREMIUM_YOY": "分保保费同比",
        "EXTRACT_UNEXPIRE_RESERVE_YOY": "提取未到期责任准备金同比",
        "EARNED_PREMIUM_BALANCE_YOY": "已赚保费平衡项目同比",
        "BANK_INTEREST_NI_YOY": "银行利息净收入同比",
        "BANK_INTEREST_INCOME_YOY": "银行利息收入同比",
        "BANK_INTEREST_EXPENSE_YOY": "银行利息支出同比",
        "UNINSURANCE_CNI_YOY": "非保险业务净收入同比",
        "UNINSURANCE_CI_YOY": "非保险业务收入同比",
        "UNINSURANCE_CE_YOY": "非保险业务支出同比",
        "COMPENSATE_EXPENSE_YOY": "赔付支出同比",
        "AMORTIZE_COMPENSATE_EXPENSE_YOY": "摊回赔付支出同比",
        "EXTRACT_INSURANCE_RESERVE_YOY": "提取保险责任准备金同比",
        "AMORTIZE_INSURANCE_RESERVE_YOY": "摊回保险责任准备金同比",
        "AMORTIZE_REINSURE_EXPENSE_YOY": "摊回分保费用同比",
        "AGENT_SECURITY_NI": "代理证券业务净收入",
        "SECURITY_UNDERWRITE_NI": "证券承销业务净收入",
        "ASSET_MANAGE_NI": "资产管理业务净收入",
        "FINANCE_ADVISER_NI": "财务顾问业务净收入",
        "RECOMMEND_NI": "推荐业务净收入",
        "FUND_MANAGE_NI": "基金管理业务净收入",
        "FUND_SALE_NI": "基金销售业务净收入",
        "BROKER_NI": "经纪业务净收入",
        "COMMISSION_NI_OTHER": "其他手续费及佣金净收入",
        
        "AGENT_SECURITY_NI_QOQ": "代理证券业务净收入环比",
        "SECURITY_UNDERWRITE_NI_QOQ": "证券承销业务净收入环比",
        "ASSET_MANAGE_NI_QOQ": "资产管理业务净收入环比",
        "FINANCE_ADVISER_NI_QOQ": "财务顾问业务净收入环比",
        "RECOMMEND_NI_QOQ": "推荐业务净收入环比",
        "FUND_MANAGE_NI_QOQ": "基金管理业务净收入环比",
        "FUND_SALE_NI_QOQ": "基金销售业务净收入环比",
        "BROKER_NI_QOQ": "经纪业务净收入环比",
        "COMMISSION_NI_OTHER_QOQ": "其他手续费及佣金净收入环比",
        
        "AGENT_SECURITY_NI_YOY": "代理证券业务净收入同比",
        "SECURITY_UNDERWRITE_NI_YOY": "证券承销业务净收入同比",
        "ASSET_MANAGE_NI_YOY": "资产管理业务净收入同比",
        "FINANCE_ADVISER_NI_YOY": "财务顾问业务净收入同比",
        "RECOMMEND_NI_YOY": "推荐业务净收入同比",
        "FUND_MANAGE_NI_YOY": "基金管理业务净收入同比",
        "FUND_SALE_NI_YOY": "基金销售业务净收入同比",
        "BROKER_NI_YOY": "经纪业务净收入同比",
        "COMMISSION_NI_OTHER_YOY": "其他手续费及佣金净收入同比"


    }

    try:
        response = requests.get(base_url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        json_data = response.json()
        data = json_data.get("result", {}).get("data", [])
        df = pd.DataFrame(data)
        df.rename(columns=colmap, inplace=True)
        df.报告日 = df.报告日.apply(lambda x: pd.to_datetime(x).strftime('%Y%m%d'))
        return df
    except Exception as e:
        print(f"请求失败：{e}")
        return pd.DataFrame()

def 利润表(code: str, report_dates: list = None, page_size: int = 200) -> pd.DataFrame:
    """
    获取东方财富网指定股票的年度利润表以及各科目同比百分比相关数据，返回DataFrame。

    参数:
        code (str): 股票代码（如 '002415'）
        report_dates (list): 报告期列表（如 ['2025-03-31', '2024-12-31']），不传则默认近5期
        page_size (int): 返回条数，默认5

    返回:
        pd.DataFrame: 利润表数据，失败返回空DataFrame
    """
    # 动态获取行业类型
    industry_type = 获取行业类型(code)

    # 构造 type 和 sty 的前缀
    report_prefix = {
        '保险': 'I',
        '银行': 'B',
        '证券': 'S',
        '其他非银行金融':'S',
    }.get(industry_type, 'G')  # 默认为G

    code = encode(code)
    base_url = "https://datacenter.eastmoney.com/securities/api/data/get"

    if report_dates is None:
        filter_str = f'(SECUCODE="{code}")'
    else:
        # 构造 filter 字符串
        report_dates_str = ",".join([f"'{d}'" for d in report_dates])
        filter_str = f'(SECUCODE="{code}")(REPORT_DATE in ({report_dates_str}))'


    params = {
        "type": f"RPT_F10_FINANCE_{report_prefix}INCOME",
        "sty": f"APP_F10_{report_prefix}INCOME",
        "filter": filter_str,
        "p": 1,
        "ps": page_size,
        "sr": -1,
        "st": "REPORT_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))  # 时间戳参数防止缓存
    }

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    colmap = {
            'SECUCODE': '证券代码',
            'SECURITY_CODE': '股票代码',
            'SECURITY_NAME_ABBR': '股票简称',
            'ORG_CODE': '机构代码',
            'ORG_TYPE': '机构类型',
            'REPORT_DATE': '报告日',
            'REPORT_TYPE': '报告类型',
            'REPORT_DATE_NAME': '报告期名称',
            'SECURITY_TYPE_CODE': '证券类型代码',
            'NOTICE_DATE': '公告日期',
            'UPDATE_DATE': '更新日期',
            'CURRENCY': '货币单位',
            'TOTAL_OPERATE_INCOME': '营业总收入',
            'TOTAL_OPERATE_INCOME_YOY': '营业总收入同比',
            'OPERATE_INCOME': '主营业务收入',
            'OPERATE_INCOME_YOY': '主营业务收入同比',
            'INTEREST_INCOME': '利息收入',
            'INTEREST_INCOME_YOY': '利息收入同比',
            'EARNED_PREMIUM': '已赚保费',
            'EARNED_PREMIUM_YOY': '已赚保费同比',
            'FEE_COMMISSION_INCOME': '手续费及佣金收入',
            'FEE_COMMISSION_INCOME_YOY': '手续费及佣金收入同比',
            'OTHER_BUSINESS_INCOME': '其他业务收入',
            'OTHER_BUSINESS_INCOME_YOY': '其他业务收入同比',
            'TOI_OTHER': '其他营业收入',
            'TOI_OTHER_YOY': '其他营业收入同比',
            'TOTAL_OPERATE_COST': '营业总成本',
            'TOTAL_OPERATE_COST_YOY': '营业总成本同比',
            'OPERATE_COST': '主营业务成本',
            'OPERATE_COST_YOY': '主营业务成本同比',
            'INTEREST_EXPENSE': '利息支出',
            'INTEREST_EXPENSE_YOY': '利息支出同比',
            'FEE_COMMISSION_EXPENSE': '手续费及佣金支出',
            'FEE_COMMISSION_EXPENSE_YOY': '手续费及佣金支出同比',
            'RESEARCH_EXPENSE': '研发支出',
            'RESEARCH_EXPENSE_YOY': '研发支出同比',
            'SURRENDER_VALUE': '退保金',
            'SURRENDER_VALUE_YOY': '退保金同比',
            'NET_COMPENSATE_EXPENSE': '净赔付支出',
            'NET_COMPENSATE_EXPENSE_YOY': '净赔付支出同比',
            'NET_CONTRACT_RESERVE': '手续费及佣金净支出',
            'NET_CONTRACT_RESERVE_YOY': '手续费及佣金净支出同比',
            'POLICY_BONUS_EXPENSE': '保单红利支出',
            'POLICY_BONUS_EXPENSE_YOY': '保单红利支出同比',
            'REINSURE_EXPENSE': '分出保费支出',
            'REINSURE_EXPENSE_YOY': '分出保费支出同比',
            'OTHER_BUSINESS_COST': '其他业务成本',
            'OTHER_BUSINESS_COST_YOY': '其他业务成本同比',
            'OPERATE_TAX_ADD': '营业税金及附加',
            'OPERATE_TAX_ADD_YOY': '营业税金及附加同比',
            'SALE_EXPENSE': '销售费用',
            'SALE_EXPENSE_YOY': '销售费用同比',
            'MANAGE_EXPENSE': '管理费用',
            'MANAGE_EXPENSE_YOY': '管理费用同比',
            'ME_RESEARCH_EXPENSE': '研发费用',
            'ME_RESEARCH_EXPENSE_YOY': '研发费用同比',
            'FINANCE_EXPENSE': '财务费用',
            'FINANCE_EXPENSE_YOY': '财务费用同比',
            'FE_INTEREST_EXPENSE': '利息费用',
            'FE_INTEREST_EXPENSE_YOY': '利息费用同比',
            'FE_INTEREST_INCOME': '利息收入（财务）',
            'FE_INTEREST_INCOME_YOY': '利息收入（财务）同比',
            'ASSET_IMPAIRMENT_LOSS': '资产减值损失',
            'ASSET_IMPAIRMENT_LOSS_YOY': '资产减值损失同比',
            'CREDIT_IMPAIRMENT_LOSS': '信用减值损失',
            'CREDIT_IMPAIRMENT_LOSS_YOY': '信用减值损失同比',
            'TOC_OTHER': '其他营业支出',
            'TOC_OTHER_YOY': '其他营业支出同比',
            'FAIRVALUE_CHANGE_INCOME': '公允价值变动损益',
            'FAIRVALUE_CHANGE_INCOME_YOY': '公允价值变动损益同比',
            'INVEST_INCOME': '投资收益',
            'INVEST_INCOME_YOY': '投资收益同比',
            'INVEST_JOINT_INCOME': '联营及合营收益',
            'INVEST_JOINT_INCOME_YOY': '联营及合营收益同比',
            'NET_EXPOSURE_INCOME': '敞口收益净额',
            'NET_EXPOSURE_INCOME_YOY': '敞口收益净额同比',
            'EXCHANGE_INCOME': '汇兑收益',
            'EXCHANGE_INCOME_YOY': '汇兑收益同比',
            'ASSET_DISPOSAL_INCOME': '资产处置收益',
            'ASSET_DISPOSAL_INCOME_YOY': '资产处置收益同比',
            'ASSET_IMPAIRMENT_INCOME': '资产减值损失新',
            'ASSET_IMPAIRMENT_INCOME_YOY': '资产减值损失新同比',
            'CREDIT_IMPAIRMENT_INCOME': '信用减值损失新',
            'CREDIT_IMPAIRMENT_INCOME_YOY': '信用减值损失新同比',
            'OTHER_INCOME': '其他收益',
            'OTHER_INCOME_YOY': '其他收益同比',
            'OPERATE_PROFIT_OTHER': '营业利润—其他',
            'OPERATE_PROFIT_OTHER_YOY': '营业利润—其他同比',
            'OPERATE_PROFIT_BALANCE': '利润总额调整项',
            'OPERATE_PROFIT_BALANCE_YOY': '利润总额调整项同比',
            'OPERATE_PROFIT': '营业利润',
            'OPERATE_PROFIT_YOY': '营业利润同比',
            'NONBUSINESS_INCOME': '营业外收入',
            'NONBUSINESS_INCOME_YOY': '营业外收入同比',
            'NONCURRENT_DISPOSAL_INCOME': '非流动资产处置收益',
            'NONCURRENT_DISPOSAL_INCOME_YOY': '非流动资产处置收益同比',
            'NONBUSINESS_EXPENSE': '营业外支出',
            'NONBUSINESS_EXPENSE_YOY': '营业外支出同比',
            'NONCURRENT_DISPOSAL_LOSS': '非流动资产处置损失',
            'NONCURRENT_DISPOSAL_LOSS_YOY': '非流动资产处置损失同比',
            'EFFECT_TP_OTHER': '影响总利润的其他科目',
            'EFFECT_TP_OTHER_YOY': '影响总利润的其他科目同比',
            'TOTAL_PROFIT_BALANCE': '利润总额余额',
            'TOTAL_PROFIT_BALANCE_YOY': '利润总额余额同比',
            'TOTAL_PROFIT': '利润总额',
            'TOTAL_PROFIT_YOY': '利润总额同比',
            'INCOME_TAX': '所得税费用',
            'INCOME_TAX_YOY': '所得税费用同比',
            'EFFECT_NETPROFIT_OTHER': '影响净利润的其他科目',
            'EFFECT_NETPROFIT_OTHER_YOY': '影响净利润的其他科目同比',
            'EFFECT_NETPROFIT_BALANCE': '影响净利润的其他科目余额',
            'EFFECT_NETPROFIT_BALANCE_YOY': '影响净利润的其他科目余额同比',
            'UNCONFIRM_INVEST_LOSS': '未确认投资损失',
            'UNCONFIRM_INVEST_LOSS_YOY': '未确认投资损失同比',
            'NETPROFIT': '净利润',
            'NETPROFIT_YOY': '净利润同比',
            'PRECOMBINE_PROFIT': '合并前利润',
            'PRECOMBINE_PROFIT_YOY': '合并前利润同比',
            'CONTINUED_NETPROFIT': '持续经营净利润',
            'CONTINUED_NETPROFIT_YOY': '持续经营净利润同比',
            'DISCONTINUED_NETPROFIT': '终止经营净利润',
            'DISCONTINUED_NETPROFIT_YOY': '终止经营净利润同比',
            'PARENT_NETPROFIT': '归母净利润',
            'PARENT_NETPROFIT_YOY': '归母净利润同比',
            'MINORITY_INTEREST': '少数股东损益',
            'MINORITY_INTEREST_YOY': '少数股东损益同比',
            'DEDUCT_PARENT_NETPROFIT': '扣非净利润',
            'DEDUCT_PARENT_NETPROFIT_YOY': '扣非利润同比',
            'NETPROFIT_OTHER': '归属于母公司股东以外所有者的净利润',
            'NETPROFIT_OTHER_YOY': '归属于母公司股东以外所有者的净利润同比',
            'NETPROFIT_BALANCE': '净利润余额',
            'NETPROFIT_BALANCE_YOY': '净利润余额同比',
            'BASIC_EPS': '基本每股收益',
            'BASIC_EPS_YOY': '基本每股收益同比',
            'DILUTED_EPS': '稀释每股收益',
            'DILUTED_EPS_YOY': '稀释每股收益同比',
            'OTHER_COMPRE_INCOME': '其他综合收益项目',
            'OTHER_COMPRE_INCOME_YOY': '其他综合收益项目同比',
            'PARENT_OCI': '归母其他综合收益',
            'PARENT_OCI_YOY': '归母其他综合收益同比',
            'MINORITY_OCI': '少数股东其他综合收益',
            'MINORITY_OCI_YOY': '少数股东其他综合收益同比',
            'PARENT_OCI_OTHER': '归母其他综合收益－其他',
            'PARENT_OCI_OTHER_YOY': '归母其他综合收益－其他同比',
            'PARENT_OCI_BALANCE': '归母其他综合收益余额',
            'PARENT_OCI_BALANCE_YOY': '归母其他综合收益余额同比',
            'UNABLE_OCI': '不可重分类权益变动',
            'UNABLE_OCI_YOY': '不可重分类权益变动同比',
            'CREDITRISK_FAIRVALUE_CHANGE': '信用风险调整的公允价值变动',
            'CREDITRISK_FAIRVALUE_CHANGE_YOY': '信用风险调整的公允价值变动同比',
            'OTHERRIGHT_FAIRVALUE_CHANGE': '其他权益工具公允价值变动',
            'OTHERRIGHT_FAIRVALUE_CHANGE_YOY': '其他权益工具公允价值变动同比',
            'SETUP_PROFIT_CHANGE': '设立费用变动',
            'SETUP_PROFIT_CHANGE_YOY': '设立费用变动同比',
            'RIGHTLAW_UNABLE_OCI': '权利法下不可重分类权益变动',
            'RIGHTLAW_UNABLE_OCI_YOY': '权利法下不可重分类权益变动同比',
            'UNABLE_OCI_OTHER': '其他不可重分类权益变动',
            'UNABLE_OCI_OTHER_YOY': '其他不可重分类权益变动同比',
            'UNABLE_OCI_BALANCE': '不可重分类权益变动余额',
            'UNABLE_OCI_BALANCE_YOY': '不可重分类权益变动余额同比',
            'ABLE_OCI': '可重分类权益变动',
            'ABLE_OCI_YOY': '可重分类权益变动同比',
            'RIGHTLAW_ABLE_OCI': '权利法下可重分类权益变动',
            'RIGHTLAW_ABLE_OCI_YOY': '权利法下可重分类权益变动同比',
            'AFA_FAIRVALUE_CHANGE': '其他综合收益公允价值变动',
            'AFA_FAIRVALUE_CHANGE_YOY': '其他综合收益公允价值变动同比',
            'HMI_AFA': '持有至到期投资转其他综合收益',
            'HMI_AFA_YOY': '持有至到期投资转其他综合收益同比',
            'CASHFLOW_HEDGE_VALID': '现金流量套期有效部分',
            'CASHFLOW_HEDGE_VALID_YOY': '现金流量套期有效部分同比',
            'CREDITOR_FAIRVALUE_CHANGE': '债务人公允价值变动（信用风险）',
            'CREDITOR_FAIRVALUE_CHANGE_YOY': '债务人公允价值变动（信用风险）同比',
            'CREDITOR_IMPAIRMENT_RESERVE': '债务人减值准备',
            'CREDITOR_IMPAIRMENT_RESERVE_YOY': '债务人减值准备同比',
            'FINANCE_OCI_AMT': '其他综合收益（可供出售金融资产）',
            'FINANCE_OCI_AMT_YOY': '其他综合收益（可供出售金融资产）同比',
            'CONVERT_DIFF': '可转换债券转换差额',
            'CONVERT_DIFF_YOY': '可转换债券转换差额同比',
            'ABLE_OCI_OTHER': '其他可重分类权益变动',
            'ABLE_OCI_OTHER_YOY': '其他可重分类权益变动同比',
            'ABLE_OCI_BALANCE': '可重分类权益变动余额',
            'ABLE_OCI_BALANCE_YOY': '可重分类权益变动余额同比',
            'OCI_OTHER': '其他综合收益',
            'OCI_OTHER_YOY': '其他综合收益同比',
            'OCI_BALANCE': '综合收益余额',
            'OCI_BALANCE_YOY': '综合收益余额同比',
            'TOTAL_COMPRE_INCOME': '综合收益总额',
            'TOTAL_COMPRE_INCOME_YOY': '综合收益总额同比',
            'PARENT_TCI': '归母综合收益总额',
            'PARENT_TCI_YOY': '归母综合收益总额同比',
            'MINORITY_TCI': '少数股东综合收益总额',
            'MINORITY_TCI_YOY': '少数股东综合收益总额同比',
            'PRECOMBINE_TCI': '合并前其他综合收益',
            'PRECOMBINE_TCI_YOY': '合并前其他综合收益同比',
            'EFFECT_TCI_BALANCE': '影响综合收益余额的其他科目',
            'EFFECT_TCI_BALANCE_YOY': '影响综合收益余额的其他科目同比',
            'TCI_OTHER': '其他影响综合收益的科目',
            'TCI_OTHER_YOY': '其他影响综合收益的科目同比',
            'TCI_BALANCE': '综合收益余额',
            'TCI_BALANCE_YOY': '综合收益余额同比',
            'ACF_END_INCOME': '终止确认投资收益',
            'ACF_END_INCOME_YOY': '终止确认投资收益同比',
            'OPINION_TYPE': '审计意见类型',
            "INTEREST_NI": "利息收入",
            "INTEREST_NI_YOY": "利息收入同比",
            "FEE_COMMISSION_NI": "手续费及佣金收入",
            "FEE_COMMISSION_NI_YOY": "手续费及佣金收入同比",
            "OPERATE_INCOME_OTHER": "其他业务收入",
            "OPERATE_INCOME_OTHER_YOY": "其他业务收入同比",
            "OPERATE_INCOME_BALANCE": "营业利润—其他",
            "OPERATE_INCOME_BALANCE_YOY": "营业利润—其他同比",
            "OPERATE_EXPENSE": "营业费用",
            "OPERATE_EXPENSE_YOY": "营业费用同比",
            "BUSINESS_MANAGE_EXPENSE": "营业管理费用",
            "BUSINESS_MANAGE_EXPENSE_YOY": "营业管理费用同比",
            "OPERATE_EXPENSE_OTHER": "其他业务成本",
            "OPERATE_EXPENSE_OTHER_YOY": "其他业务成本同比",
            "OPERATE_EXPENSE_BALANCE": "影响营业利润的其他余额",
            "OPERATE_EXPENSE_BALANCE_YOY": "影响营业利润的其他余额同比",
            "OSOPINION_TYPE": "审计意见类型",
            "INSURANCE_INCOME": "已赚保费",
            "REINSURE_INCOME": "分入保费收入",
            "REINSURE_PREMIUM": "分出保费",
            "EXTRACT_UNEXPIRE_RESERVE": "提取未到期责任准备金",
            "EARNED_PREMIUM_BALANCE": "已赚保费余额",
            "BANK_INTEREST_NI": "银行净利息收入",
            "BANK_INTEREST_INCOME": "银行利息收入",
            "BANK_INTEREST_EXPENSE": "银行利息支出",
            "UNINSURANCE_CNI": "非保险业务净收入",
            "UNINSURANCE_CI": "非保险业务收入",
            "UNINSURANCE_CE": "非保险业务支出",
            "FAIRVALUE_CHANGE": "公允价值变动损益",
            "COMPENSATE_EXPENSE": "赔付支出",
            "AMORTIZE_COMPENSATE_EXPENSE": "摊回赔付支出",
            "EXTRACT_INSURANCE_RESERVE": "提取保险责任准备金",
            "AMORTIZE_INSURANCE_RESERVE": "摊回保险责任准备金",
            "AMORTIZE_REINSURE_EXPENSE": "摊回分保费用",
            "INSURANCE_INCOME_YOY": "已赚保费同比",
            "REINSURE_INCOME_YOY": "分入保费收入同比",
            "REINSURE_PREMIUM_YOY": "分出保费同比",
            "EXTRACT_UNEXPIRE_RESERVE_YOY": "提取未到期责任准备金同比",
            "EARNED_PREMIUM_BALANCE_YOY": "已赚保费余额同比",
            "BANK_INTEREST_NI_YOY": "银行净利息收入同比",
            "BANK_INTEREST_INCOME_YOY": "银行利息收入同比",
            "BANK_INTEREST_EXPENSE_YOY": "银行利息支出同比",
            "UNINSURANCE_CNI_YOY": "非保险业务净收入同比",
            "UNINSURANCE_CI_YOY": "非保险业务收入同比",
            "UNINSURANCE_CE_YOY": "非保险业务支出同比",
            "FAIRVALUE_CHANGE_YOY": "公允价值变动损益同比",
            "汇兑收益同比": "汇兑收益同比",  # 同上，英文字段应为"FOREIGN_EXCHANGE_GAIN_YOY"
            "COMPENSATE_EXPENSE_YOY": "赔付支出同比",
            "AMORTIZE_COMPENSATE_EXPENSE_YOY": "摊回赔付支出同比",
            "EXTRACT_INSURANCE_RESERVE_YOY": "提取保险责任准备金同比",
            "AMORTIZE_INSURANCE_RESERVE_YOY": "摊回保险责任准备金同比",
            "AMORTIZE_REINSURE_EXPENSE_YOY": "摊回分保费用同比"

        }


    try:
        response = requests.get(base_url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        json_data = response.json()
        data = json_data.get("result", {}).get("data", [])
        df = pd.DataFrame(data)
        df.rename(columns=colmap, inplace=True)
        df.报告日 = df.报告日.apply(lambda x: pd.to_datetime(x).strftime('%Y%m%d'))
        return df
    except Exception as e:
        print(f"请求失败：{e}")
        return pd.DataFrame()

def 资产负债表(code: str, report_dates: list = None, page_size: int = 200) -> pd.DataFrame:
    """
    获取东方财富网指定股票的资产负债表数据，返回DataFrame。

    参数:
        code (str): 股票代码（如 '600176'）
        report_dates (list): 报告期列表（如 ['2025-03-31', '2024-12-31']），不传则默认近5期
        page_size (int): 返回条数，默认5

    返回:
        pd.DataFrame: 资产负债表数据，失败返回空DataFrame
    """
    # 动态获取行业类型
    industry_type = 获取行业类型(code)

    # 构造 type 和 sty 的前缀
    report_prefix = {
        '保险': 'I',
        '银行': 'B',
        '证券': 'S',
        '其他非银行金融':'S',
    }.get(industry_type, 'G')  # 默认为G

    code = encode(code)
    base_url = "https://datacenter.eastmoney.com/securities/api/data/get"

    if report_dates is None:
        filter_str = f'(SECUCODE="{code}")'
    else:
        # 构造 filter 字符串
        report_dates_str = ",".join([f"'{d}'" for d in report_dates])
        filter_str = f'(SECUCODE="{code}")(REPORT_DATE in ({report_dates_str}))'

    params = {
        "type": f"RPT_F10_FINANCE_{report_prefix}BALANCE",
        "sty": f"F10_FINANCE_{report_prefix}BALANCE",
        "filter": filter_str,
        "p": 1,
        "ps": page_size,
        "sr": -1,
        "st": "REPORT_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    colmap = {
            'SECUCODE': '证券代码',
            'SECURITY_CODE': '证券代码',
            'SECURITY_NAME_ABBR': '证券简称',
            'ORG_CODE': '机构代码',
            'ORG_TYPE': '机构类型',
            'REPORT_DATE': '报告日',
            'REPORT_TYPE': '报告类型',
            'REPORT_DATE_NAME': '报告期名称',
            'SECURITY_TYPE_CODE': '证券类型代码',
            'NOTICE_DATE': '公告日期',
            'UPDATE_DATE': '更新日期',
            'CURRENCY': '货币',
            'ACCEPT_DEPOSIT_INTERBANK': '同业存放款项',
            'ACCOUNTS_PAYABLE': '应付账款',
            'ACCOUNTS_RECE': '应收账款',
            'ACCRUED_EXPENSE': '应计费用',
            'ADVANCE_RECEIVABLES': '预收账款',
            'AGENT_TRADE_SECURITY': '代理买卖证券',
            'AGENT_UNDERWRITE_SECURITY': '代理承销证券',
            'AMORTIZE_COST_FINASSET': '以摊余成本计量的金融资产',
            'AMORTIZE_COST_FINLIAB': '以摊余成本计量的金融负债',
            'AMORTIZE_COST_NCFINASSET': '非流动以摊余成本计量的金融资产',
            'AMORTIZE_COST_NCFINLIAB': '非流动以摊余成本计量的金融负债',
            'APPOINT_FVTPL_FINASSET': '指定为以公允价值计量且变动计入当期损益的金融资产',
            'APPOINT_FVTPL_FINLIAB': '指定为以公允价值计量且变动计入当期损益的金融负债',
            'ASSET_BALANCE': '资产合计',
            'ASSET_OTHER': '其他资产',
            'ASSIGN_CASH_DIVIDEND': '现金股利分配',
            'AVAILABLE_SALE_FINASSET': '可供出售金融资产',
            'BOND_PAYABLE': '应付债券',
            'BORROW_FUND': '借款资金',
            'BUY_RESALE_FINASSET': '买入返售金融资产',
            'CAPITAL_RESERVE': '资本公积',
            'CIP': '在建工程',
            'CONSUMPTIVE_BIOLOGICAL_ASSET': '消耗性生物资产',
            'CONTRACT_ASSET': '合同资产',
            'CONTRACT_LIAB': '合同负债',
            'CONVERT_DIFF': '折算差额',
            'CREDITOR_INVEST': '债权投资',
            'CURRENT_ASSET_BALANCE': '流动资产合计',
            'CURRENT_ASSET_OTHER': '其他流动资产',
            'CURRENT_LIAB_BALANCE': '流动负债合计',
            'CURRENT_LIAB_OTHER': '其他流动负债',
            'DEFER_INCOME': '递延收益',
            'DEFER_INCOME_1YEAR': '一年内到期的递延收益',
            'DEFER_TAX_ASSET': '递延所得税资产',
            'DEFER_TAX_LIAB': '递延所得税负债',
            'DERIVE_FINASSET': '衍生金融资产',
            'DERIVE_FINLIAB': '衍生金融负债',
            'DEVELOP_EXPENSE': '开发支出',
            'DIV_HOLDSALE_ASSET': '持有待售资产',
            'DIV_HOLDSALE_LIAB': '持有待售负债',
            'DIVIDEND_PAYABLE': '应付股利',
            'DIVIDEND_RECE': '应收股利',
            'EQUITY_BALANCE': '权益合计',
            'EQUITY_OTHER': '其他权益',
            'EXPORT_REFUND_RECE': '应收出口退税',
            'FEE_COMMISSION_PAYABLE': '应付手续费及佣金',
            'FIN_FUND': '融资基金',
            'FINANCE_RECE': '融资租赁应收款',
            'FIXED_ASSET': '固定资产',
            'FIXED_ASSET_DISPOSAL': '固定资产清理',
            'FVTOCI_FINASSET': '以公允价值计量且变动计入其他综合收益的金融资产',
            'FVTOCI_NCFINASSET': '非流动以公允价值计量且变动计入其他综合收益的金融资产',
            'FVTPL_FINASSET': '以公允价值计量且变动计入当期损益的金融资产',
            'FVTPL_FINLIAB': '以公允价值计量且变动计入当期损益的金融负债',
            'GENERAL_RISK_RESERVE': '一般风险准备',
            'GOODWILL': '商誉',
            'HOLD_MATURITY_INVEST': '持有至到期投资',
            'HOLDSALE_ASSET': '持有待售资产',
            'HOLDSALE_LIAB': '持有待售负债',
            'INSURANCE_CONTRACT_RESERVE': '保险合同准备金',
            'INTANGIBLE_ASSET': '无形资产',
            'INTEREST_PAYABLE': '应付利息',
            'INTEREST_RECE': '应收利息',
            'INTERNAL_PAYABLE': '内部应付款',
            'INTERNAL_RECE': '内部应收款',
            'INVENTORY': '存货',
            'INVEST_REALESTATE': '投资性房地产',
            'LEASE_LIAB': '租赁负债',
            'LEND_FUND': '借出资金',
            'LIAB_BALANCE': '负债合计',
            'LIAB_EQUITY_BALANCE': '负债和权益总计',
            'LIAB_EQUITY_OTHER': '其他负债和权益',
            'LIAB_OTHER': '其他负债',
            'LOAN_ADVANCE': '贷款和垫款',
            'LOAN_PBC': '向中央银行借款',
            'LONG_EQUITY_INVEST': '长期股权投资',
            'LONG_LOAN': '长期借款',
            'LONG_PAYABLE': '长期应付款',
            'LONG_PREPAID_EXPENSE': '长期待摊费用',
            'LONG_RECE': '长期应收款',
            'LONG_STAFFSALARY_PAYABLE': '长期职工薪酬应付',
            'MINORITY_EQUITY': '少数股东权益',
            'MONETARYFUNDS': '货币资金',
            'NONCURRENT_ASSET_1YEAR': '一年内到期的非流动资产',
            'NONCURRENT_ASSET_BALANCE': '非流动资产合计',
            'NONCURRENT_ASSET_OTHER': '其他非流动资产',
            'NONCURRENT_LIAB_1YEAR': '一年内到期的非流动负债',
            'NONCURRENT_LIAB_BALANCE': '非流动负债合计',
            'NONCURRENT_LIAB_OTHER': '其他非流动负债',
            'NOTE_ACCOUNTS_PAYABLE': '应付票据及账款',
            'NOTE_ACCOUNTS_RECE': '应收票据及账款',
            'NOTE_PAYABLE': '应付票据',
            'NOTE_RECE': '应收票据',
            'OIL_GAS_ASSET': '油气资产',
            'OTHER_COMPRE_INCOME': '其他综合收益',
            'OTHER_CREDITOR_INVEST': '其他债权投资',
            'OTHER_CURRENT_ASSET': '其他流动资产',
            'OTHER_CURRENT_LIAB': '其他流动负债',
            'OTHER_EQUITY_INVEST': '其他权益工具投资',
            'OTHER_EQUITY_OTHER': '其他权益项目',
            'OTHER_EQUITY_TOOL': '其他权益工具',
            'OTHER_NONCURRENT_ASSET': '其他非流动资产',
            'OTHER_NONCURRENT_FINASSET': '其他非流动金融资产',
            'OTHER_NONCURRENT_LIAB': '其他非流动负债',
            'OTHER_PAYABLE': '其他应付款',
            'OTHER_RECE': '其他应收款',
            'PARENT_EQUITY_BALANCE': '归属于母公司所有者权益合计',
            'PARENT_EQUITY_OTHER': '归属于母公司的其他权益',
            'PERPETUAL_BOND': '永续债',
            'PERPETUAL_BOND_PAYBALE': '应付永续债',
            'PREDICT_CURRENT_LIAB': '预计流动负债',
            'PREDICT_LIAB': '预计负债',
            'PREFERRED_SHARES': '优先股',
            'PREFERRED_SHARES_PAYBALE': '应付优先股',
            'PREMIUM_RECE': '应收保费',
            'PREPAYMENT': '预付款项',
            'PRODUCTIVE_BIOLOGY_ASSET': '生产性生物资产',
            'PROJECT_MATERIAL': '工程物资',
            'RC_RESERVE_RECE': '储备金应收款',
            'REINSURE_PAYABLE': '应付再保险款',
            'REINSURE_RECE': '应收再保险款',
            'SELL_REPO_FINASSET': '卖出回购金融资产',
            'SETTLE_EXCESS_RESERVE': '结算备付金',
            'SHARE_CAPITAL': '股本',
            'SHORT_BOND_PAYABLE': '短期应付债券',
            'SHORT_FIN_PAYABLE': '短期融资应付',
            'SHORT_LOAN': '短期借款',
            'SPECIAL_PAYABLE': '专项应付款',
            'SPECIAL_RESERVE': '特种准备金',
            'STAFF_SALARY_PAYABLE': '应付职工薪酬',
            'SUBSIDY_RECE': '应收补贴款',
            'SURPLUS_RESERVE': '盈余公积',
            'TAX_PAYABLE': '应交税费',
            'TOTAL_ASSETS': '总资产',
            'TOTAL_CURRENT_ASSETS': '流动资产总额',
            'TOTAL_CURRENT_LIAB': '流动负债总额',
            'TOTAL_EQUITY': '净资产',
            'TOTAL_LIAB_EQUITY': '负债和权益总额',
            'TOTAL_LIABILITIES': '总负债',
            'TOTAL_NONCURRENT_ASSETS': '非流动资产总额',
            'TOTAL_NONCURRENT_LIAB': '非流动负债总额',
            'TOTAL_OTHER_PAYABLE': '其他应付款总额',
            'TOTAL_OTHER_RECE': '其他应收款总额',
            'TOTAL_PARENT_EQUITY': '归属于母公司所有者权益总额',
            'TRADE_FINASSET': '交易性金融资产',
            'TRADE_FINASSET_NOTFVTPL': '交易性金融资产（不含FVTPL）',
            'TRADE_FINLIAB': '交易性金融负债',
            'TRADE_FINLIAB_NOTFVTPL': '交易性金融负债（不含FVTPL）',
            'TREASURY_SHARES': '库存股',
            'UNASSIGN_RPOFIT': '未分配利润',
            'UNCONFIRM_INVEST_LOSS': '未确认的投资损失',
            'USERIGHT_ASSET': '使用权资产',
            'ACCEPT_DEPOSIT_INTERBANK_YOY': '同业存放款项同比增长',
            'ACCOUNTS_PAYABLE_YOY': '应付账款同比增长',
            'ACCOUNTS_RECE_YOY': '应收账款同比增长',
            'ACCRUED_EXPENSE_YOY': '应计费用同比增长',
            'ADVANCE_RECEIVABLES_YOY': '预收账款同比增长',
            'AGENT_TRADE_SECURITY_YOY': '代理买卖证券同比增长',
            'AGENT_UNDERWRITE_SECURITY_YOY': '代理承销证券同比增长',
            'AMORTIZE_COST_FINASSET_YOY': '以摊余成本计量的金融资产同比增长',
            'AMORTIZE_COST_FINLIAB_YOY': '以摊余成本计量的金融负债同比增长',
            'AMORTIZE_COST_NCFINASSET_YOY': '非流动以摊余成本计量的金融资产同比增长',
            'AMORTIZE_COST_NCFINLIAB_YOY': '非流动以摊余成本计量的金融负债同比增长',
            'APPOINT_FVTPL_FINASSET_YOY': '指定为以公允价值计量且变动计入当期损益的金融资产同比增长',
            'APPOINT_FVTPL_FINLIAB_YOY': '指定为以公允价值计量且变动计入当期损益的金融负债同比增长',
            'ASSET_BALANCE_YOY': '资产合计同比增长',
            'ASSET_OTHER_YOY': '其他资产同比增长',
            'ASSIGN_CASH_DIVIDEND_YOY': '现金股利分配同比增长',
            'AVAILABLE_SALE_FINASSET_YOY': '可供出售金融资产同比增长',
            'BOND_PAYABLE_YOY': '应付债券同比增长',
            'BORROW_FUND_YOY': '借款资金同比增长',
            'BUY_RESALE_FINASSET_YOY': '买入返售金融资产同比增长',
            'CAPITAL_RESERVE_YOY': '资本公积同比增长',
            'CIP_YOY': '在建工程同比增长',
            'CONSUMPTIVE_BIOLOGICAL_ASSET_YOY': '消耗性生物资产同比增长',
            'CONTRACT_ASSET_YOY': '合同资产同比增长',
            'CONTRACT_LIAB_YOY': '合同负债同比增长',
            'CONVERT_DIFF_YOY': '折算差额同比增长',
            'CREDITOR_INVEST_YOY': '债权投资同比增长',
            'CURRENT_ASSET_BALANCE_YOY': '流动资产合计同比增长',
            'CURRENT_ASSET_OTHER_YOY': '其他流动资产同比增长',
            'CURRENT_LIAB_BALANCE_YOY': '流动负债合计同比增长',
            'CURRENT_LIAB_OTHER_YOY': '其他流动负债同比增长',
            'DEFER_INCOME_1YEAR_YOY': '一年内到期的递延收益同比增长',
            'DEFER_INCOME_YOY': '递延收益同比增长',
            'DEFER_TAX_ASSET_YOY': '递延所得税资产同比增长',
            'DEFER_TAX_LIAB_YOY': '递延所得税负债同比增长',
            'DERIVE_FINASSET_YOY': '衍生金融资产同比增长',
            'DERIVE_FINLIAB_YOY': '衍生金融负债同比增长',
            'DEVELOP_EXPENSE_YOY': '开发支出同比增长',
            'DIV_HOLDSALE_ASSET_YOY': '持有待售资产同比增长',
            'DIV_HOLDSALE_LIAB_YOY': '持有待售负债同比增长',
            'DIVIDEND_PAYABLE_YOY': '应付股利同比增长',
            'DIVIDEND_RECE_YOY': '应收股利同比增长',
            'EQUITY_BALANCE_YOY': '权益合计同比增长',
            'EQUITY_OTHER_YOY': '其他权益同比增长',
            'EXPORT_REFUND_RECE_YOY': '应收出口退税同比增长',
            'FEE_COMMISSION_PAYABLE_YOY': '应付手续费及佣金同比增长',
            'FIN_FUND_YOY': '融资基金同比增长',
            'FINANCE_RECE_YOY': '融资租赁应收款同比增长',
            'FIXED_ASSET_DISPOSAL_YOY': '固定资产清理同比增长',
            'FIXED_ASSET_YOY': '固定资产同比增长',
            'FVTOCI_FINASSET_YOY': '以公允价值计量且变动计入其他综合收益的金融资产同比增长',
            'FVTOCI_NCFINASSET_YOY': '非流动以公允价值计量且变动计入其他综合收益的金融资产同比增长',
            'FVTPL_FINASSET_YOY': '以公允价值计量且变动计入当期损益的金融资产同比增长',
            'FVTPL_FINLIAB_YOY': '以公允价值计量且变动计入当期损益的金融负债同比增长',
            'GENERAL_RISK_RESERVE_YOY': '一般风险准备同比增长',
            'GOODWILL_YOY': '商誉同比增长',
            'HOLD_MATURITY_INVEST_YOY': '持有至到期投资同比增长',
            'HOLDSALE_ASSET_YOY': '持有待售资产同比增长',
            'HOLDSALE_LIAB_YOY': '持有待售负债同比增长',
            'INSURANCE_CONTRACT_RESERVE_YOY': '保险合同准备金同比增长',
            'INTANGIBLE_ASSET_YOY': '无形资产同比增长',
            'INTEREST_PAYABLE_YOY': '应付利息同比增长',
            'INTEREST_RECE_YOY': '应收利息同比增长',
            'INTERNAL_PAYABLE_YOY': '内部应付款同比增长',
            'INTERNAL_RECE_YOY': '内部应收款同比增长',
            'INVENTORY_YOY': '存货同比增长',
            'INVEST_REALESTATE_YOY': '投资性房地产同比增长',
            'LEASE_LIAB_YOY': '租赁负债同比增长',
            'LEND_FUND_YOY': '借出资金同比增长',
            'LIAB_BALANCE_YOY': '负债合计同比增长',
            'LIAB_EQUITY_BALANCE_YOY': '负债和权益总计同比增长',
            'LIAB_EQUITY_OTHER_YOY': '其他负债和权益同比增长',
            'LIAB_OTHER_YOY': '其他负债同比增长',
            'LOAN_ADVANCE_YOY': '贷款和垫款同比增长',
            'LOAN_PBC_YOY': '向中央银行借款同比增长',
            'LONG_EQUITY_INVEST_YOY': '长期股权投资同比增长',
            'LONG_LOAN_YOY': '长期借款同比增长',
            'LONG_PAYABLE_YOY': '长期应付款同比增长',
            'LONG_PREPAID_EXPENSE_YOY': '长期待摊费用同比增长',
            'LONG_RECE_YOY': '长期应收款同比增长',
            'LONG_STAFFSALARY_PAYABLE_YOY': '长期职工薪酬应付同比增长',
            'MINORITY_EQUITY_YOY': '少数股东权益同比增长',
            'MONETARYFUNDS_YOY': '货币资金同比增长',
            'NONCURRENT_ASSET_1YEAR_YOY': '一年内到期的非流动资产同比增长',
            'NONCURRENT_ASSET_BALANCE_YOY': '非流动资产合计同比增长',
            'NONCURRENT_ASSET_OTHER_YOY': '其他非流动资产同比增长',
            'NONCURRENT_LIAB_1YEAR_YOY': '一年内到期的非流动负债同比增长',
            'NONCURRENT_LIAB_BALANCE_YOY': '非流动负债合计同比增长',
            'NONCURRENT_LIAB_OTHER_YOY': '其他非流动负债同比增长',
            'NOTE_ACCOUNTS_PAYABLE_YOY': '应付票据及账款同比增长',
            'NOTE_ACCOUNTS_RECE_YOY': '应收票据及账款同比增长',
            'NOTE_PAYABLE_YOY': '应付票据同比增长',
            'NOTE_RECE_YOY': '应收票据同比增长',
            'OIL_GAS_ASSET_YOY': '油气资产同比增长',
            'OTHER_COMPRE_INCOME_YOY': '其他综合收益同比增长',
            'OTHER_CREDITOR_INVEST_YOY': '其他债权投资同比增长',
            'OTHER_CURRENT_ASSET_YOY': '其他流动资产同比增长',
            'OTHER_CURRENT_LIAB_YOY': '其他流动负债同比增长',
            'OTHER_EQUITY_INVEST_YOY': '其他权益工具投资同比增长',
            'OTHER_EQUITY_OTHER_YOY': '其他权益项目同比增长',
            'OTHER_EQUITY_TOOL_YOY': '其他权益工具同比增长',
            'OTHER_NONCURRENT_ASSET_YOY': '其他非流动资产同比增长',
            'OTHER_NONCURRENT_FINASSET_YOY': '其他非流动金融资产同比增长',
            'OTHER_NONCURRENT_LIAB_YOY': '其他非流动负债同比增长',
            'OTHER_PAYABLE_YOY': '其他应付款同比增长',
            'OTHER_RECE_YOY': '其他应收款同比增长',
            'PARENT_EQUITY_BALANCE_YOY': '归属于母公司所有者权益合计同比增长',
            'PARENT_EQUITY_OTHER_YOY': '归属于母公司的其他权益同比增长',
            'PERPETUAL_BOND_PAYBALE_YOY': '应付永续债同比增长',
            'PERPETUAL_BOND_YOY': '永续债同比增长',
            'PREDICT_CURRENT_LIAB_YOY': '预计流动负债同比增长',
            'PREDICT_LIAB_YOY': '预计负债同比增长',
            'PREFERRED_SHARES_PAYBALE_YOY': '应付优先股同比增长',
            'PREFERRED_SHARES_YOY': '优先股同比增长',
            'PREMIUM_RECE_YOY': '应收保费同比增长',
            'PREPAYMENT_YOY': '预付款项同比增长',
            'PRODUCTIVE_BIOLOGY_ASSET_YOY': '生产性生物资产同比增长',
            'PROJECT_MATERIAL_YOY': '工程物资同比增长',
            'RC_RESERVE_RECE_YOY': '储备金应收款同比增长',
            'REINSURE_PAYABLE_YOY': '应付再保险款同比增长',
            'REINSURE_RECE_YOY': '应收再保险款同比增长',
            'SELL_REPO_FINASSET_YOY': '卖出回购金融资产同比增长',
            'SETTLE_EXCESS_RESERVE_YOY': '结算备付金同比增长',
            'SHARE_CAPITAL_YOY': '股本同比增长',
            'SHORT_BOND_PAYABLE_YOY': '短期应付债券同比增长',
            'SHORT_FIN_PAYABLE_YOY': '短期融资应付同比增长',
            'SHORT_LOAN_YOY': '短期借款同比增长',
            'SPECIAL_PAYABLE_YOY': '专项应付款同比增长',
            'SPECIAL_RESERVE_YOY': '特种准备金同比增长',
            'STAFF_SALARY_PAYABLE_YOY': '应付职工薪酬同比增长',
            'SUBSIDY_RECE_YOY': '应收补贴款同比增长',
            'SURPLUS_RESERVE_YOY': '盈余公积同比增长',
            'TAX_PAYABLE_YOY': '应交税费同比增长',
            'TOTAL_ASSETS_YOY': '总资产同比增长',
            'TOTAL_CURRENT_ASSETS_YOY': '流动资产总额同比增长',
            'TOTAL_CURRENT_LIAB_YOY': '流动负债总额同比增长',
            'TOTAL_EQUITY_YOY': '净资产同比增长',
            'TOTAL_LIAB_EQUITY_YOY': '负债和权益总额同比增长',
            'TOTAL_LIABILITIES_YOY': '总负债同比增长',
            'TOTAL_NONCURRENT_ASSETS_YOY': '非流动资产总额同比增长',
            'TOTAL_NONCURRENT_LIAB_YOY': '非流动负债总额同比增长',
            'TOTAL_OTHER_PAYABLE_YOY': '其他应付款总额同比增长',
            'TOTAL_OTHER_RECE_YOY': '其他应收款总额同比增长',
            'TOTAL_PARENT_EQUITY_YOY': '归属于母公司所有者权益总额同比增长',
            'TRADE_FINASSET_NOTFVTPL_YOY': '交易性金融资产（不含FVTPL）同比增长',
            'TRADE_FINASSET_YOY': '交易性金融资产同比增长',
            'TRADE_FINLIAB_NOTFVTPL_YOY': '交易性金融负债（不含FVTPL）同比增长',
            'TRADE_FINLIAB_YOY': '交易性金融负债同比增长',
            'TREASURY_SHARES_YOY': '库存股同比增长',
            'UNASSIGN_RPOFIT_YOY': '未分配利润同比增长',
            'UNCONFIRM_INVEST_LOSS_YOY': '未确认的投资损失同比增长',
            'USERIGHT_ASSET_YOY': '使用权资产同比增长',
            'OPINION_TYPE': '审计意见类型',
            'OSOPINION_TYPE': '境外审计意见类型',
            'LISTING_STATE': '上市状态'
        }

    try:
        response = requests.get(base_url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        json_data = response.json()
        data = json_data.get("result", {}).get("data", [])
        df = pd.DataFrame(data)
        df.rename(columns=colmap, inplace=True)
        df.报告日 = df.报告日.apply(lambda x: pd.to_datetime(x).strftime('%Y%m%d'))
        return df
    except Exception as e:
        print(f"请求失败：{e}")
        return pd.DataFrame()

def 现金流量表(code: str, report_dates: list = None, page_size: int = 5) -> pd.DataFrame:
    """
    获取东方财富网指定股票的现金流量表数据，返回DataFrame。

    参数:
        code (str): 股票代码（如 '600176'）
        report_dates (list): 报告期列表（如 ['2025-03-31', '2024-12-31']），不传则默认近5期
        page_size (int): 返回条数，默认5

    返回:
        pd.DataFrame: 现金流量表数据，失败返回空DataFrame
    """
    # 动态获取行业类型
    industry_type = 获取行业类型(code)

    # 构造 type 和 sty 的前缀
    report_prefix = {
        '保险': 'I',
        '银行': 'B',
        '证券': 'S',
        '其他非银行金融':'S',
    }.get(industry_type, 'G')  # 默认为G


    code = encode(code)
    base_url = "https://datacenter.eastmoney.com/securities/api/data/get"

    if report_dates is None:
        # 默认近5期
        report_dates = pd.date_range(end=pd.Timestamp.today(), periods=5, freq="QE").strftime("%Y-%m-%d").tolist()
    # 构造 filter 字符串
    report_dates_str = ",".join([f"'{d}'" for d in report_dates])
    filter_str = f'(SECUCODE="{code}")(REPORT_DATE in ({report_dates_str}))'


    params = {
        "type": f"RPT_F10_FINANCE_{report_prefix}CASHFLOW",
        "sty": f"APP_F10_{report_prefix}CASHFLOW",
        "filter": filter_str,
        "p": 1,
        "ps": page_size,
        "sr": -1,
        "st": "REPORT_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    colmap = {
            'SECUCODE': '证券代码',
            'SECURITY_CODE': '证券代码',
            'SECURITY_NAME_ABBR': '证券简称',
            'ORG_CODE': '机构代码',
            'ORG_TYPE': '机构类型',
            'REPORT_DATE': '报告日',
            'REPORT_TYPE': '报告类型',
            'REPORT_DATE_NAME': '报告期名称',
            'SECURITY_TYPE_CODE': '证券类型代码',
            'NOTICE_DATE': '公告日期',
            'UPDATE_DATE': '更新日期',
            'CURRENCY': '货币',
            'SALES_SERVICES': '销售服务收到的现金',
            'DEPOSIT_INTERBANK_ADD': '同业存放款项增加额',
            'LOAN_PBC_ADD': '向中央银行借款增加额',
            'OFI_BF_ADD': '拆入资金增加额',
            'RECEIVE_ORIGIC_PREMIUM': '收到原保险保费',
            'RECEIVE_REINSURE_NET': '收到再保险净款',
            'INSURED_INVEST_ADD': '投保人投资新增',
            'DISPOSAL_TFA_ADD': '处置交易性金融资产增加额',
            'RECEIVE_INTEREST_COMMISSION': '收到利息和佣金',
            'BORROW_FUND_ADD': '借款资金增加额',
            'LOAN_ADVANCE_REDUCE': '贷款及垫款减少额',
            'REPO_BUSINESS_ADD': '回购业务增加额',
            'RECEIVE_TAX_REFUND': '收到退税款',
            'RECEIVE_OTHER_OPERATE': '收到其他经营相关款项',
            'OPERATE_INFLOW_OTHER': '经营活动流入其他',
            'OPERATE_INFLOW_BALANCE': '经营活动现金流合计（流入）',
            'TOTAL_OPERATE_INFLOW': '经营活动现金流入总额',
            'BUY_SERVICES': '购买服务支付的现金',
            'LOAN_ADVANCE_ADD': '贷款及垫款增加额',
            'PBC_INTERBANK_ADD': '存放同业款项增加额',
            'PAY_ORIGIC_COMPENSATE': '支付原保险赔款',
            'PAY_INTEREST_COMMISSION': '支付利息和佣金',
            'PAY_POLICY_BONUS': '支付保单红利',
            'PAY_STAFF_CASH': '支付职工薪酬',
            'PAY_ALL_TAX': '支付各项税费',
            'PAY_OTHER_OPERATE': '支付其他经营相关款项',
            'OPERATE_OUTFLOW_OTHER': '经营活动流出其他',
            'OPERATE_OUTFLOW_BALANCE': '经营活动现金流合计（流出）',
            'TOTAL_OPERATE_OUTFLOW': '经营活动现金流出总额',
            'OPERATE_NETCASH_OTHER': '经营活动净现金流其他',
            'OPERATE_NETCASH_BALANCE': '经营活动净现金流合计',
            'NETCASH_OPERATE': '经营活动产生的现金流量净额',
            'WITHDRAW_INVEST': '收回投资收到的现金',
            'RECEIVE_INVEST_INCOME': '取得投资收益收到的现金',
            'DISPOSAL_LONG_ASSET': '处置长期资产收到的现金',
            'DISPOSAL_SUBSIDIARY_OTHER': '处置子公司及其他营业单位收到的现金',
            'REDUCE_PLEDGE_TIMEDEPOSITS': '减少质押定期存款',
            'RECEIVE_OTHER_INVEST': '收到其他投资相关现金',
            'INVEST_INFLOW_OTHER': '投资活动流入其他',
            'INVEST_INFLOW_BALANCE': '投资活动现金流合计（流入）',
            'TOTAL_INVEST_INFLOW': '投资活动现金流入总额',
            'CONSTRUCT_LONG_ASSET': '构建长期资产支付的现金',
            'INVEST_PAY_CASH': '投资支付的现金',
            'PLEDGE_LOAN_ADD': '质押贷款增加额',
            'OBTAIN_SUBSIDIARY_OTHER': '取得子公司及其他营业单位支付的现金',
            'ADD_PLEDGE_TIMEDEPOSITS': '增加质押定期存款',
            'PAY_OTHER_INVEST': '支付其他投资相关款项',
            'INVEST_OUTFLOW_OTHER': '投资活动流出其他',
            'INVEST_OUTFLOW_BALANCE': '投资活动现金流合计（流出）',
            'TOTAL_INVEST_OUTFLOW': '投资活动现金流出总额',
            'INVEST_NETCASH_OTHER': '投资活动净现金流其他',
            'INVEST_NETCASH_BALANCE': '投资活动净现金流合计',
            'NETCASH_INVEST': '投资活动产生的现金流量净额',
            'ACCEPT_INVEST_CASH': '吸收投资收到的现金',
            'SUBSIDIARY_ACCEPT_INVEST': '子公司接受投资收到的现金',
            'RECEIVE_LOAN_CASH': '取得借款收到的现金',
            'ISSUE_BOND': '发行债券收到的现金',
            'RECEIVE_OTHER_FINANCE': '收到其他筹资相关款项',
            'FINANCE_INFLOW_OTHER': '筹资活动流入其他',
            'FINANCE_INFLOW_BALANCE': '筹资活动现金流合计（流入）',
            'TOTAL_FINANCE_INFLOW': '筹资活动现金流入总额',
            'PAY_DEBT_CASH': '偿还债务支付的现金',
            'ASSIGN_DIVIDEND_PORFIT': '分配股利或利润支付的现金',
            'SUBSIDIARY_PAY_DIVIDEND': '子公司支付股利',
            'BUY_SUBSIDIARY_EQUITY': '购买子公司股权支付的现金',
            'PAY_OTHER_FINANCE': '支付其他筹资相关款项',
            'SUBSIDIARY_REDUCE_CASH': '子公司减少现金',
            'FINANCE_OUTFLOW_OTHER': '筹资活动流出其他',
            'FINANCE_OUTFLOW_BALANCE': '筹资活动现金流合计（流出）',
            'TOTAL_FINANCE_OUTFLOW': '筹资活动现金流出总额',
            'FINANCE_NETCASH_OTHER': '筹资活动净现金流其他',
            'FINANCE_NETCASH_BALANCE': '筹资活动净现金流合计',
            'NETCASH_FINANCE': '筹资活动产生的现金流量净额',
            'RATE_CHANGE_EFFECT': '汇率变动影响',
            'CCE_ADD_OTHER': '现金及等价物增加其他',
            'CCE_ADD_BALANCE': '现金及等价物净增加额',
            'CCE_ADD': '现金及等价物净增加额',
            'BEGIN_CCE': '期初现金及等价物余额',
            'END_CCE_OTHER': '期末现金及等价物余额（其他）',
            'END_CCE_BALANCE': '期末现金及等价物余额合计',
            'END_CCE': '期末现金及等价物余额',
            'NETPROFIT': '净利润',
            'ASSET_IMPAIRMENT': '资产减值损失',
            'FA_IR_DEPR': '固定资产折旧',
            'OILGAS_BIOLOGY_DEPR': '油气生物资产折旧',
            'IR_DEPR': '无形资产摊销',
            'IA_AMORTIZE': '无形资产摊销',
            'LPE_AMORTIZE': '长期待摊费用摊销',
            'DEFER_INCOME_AMORTIZE': '递延收益摊销',
            'PREPAID_EXPENSE_REDUCE': '预付费用减少',
            'ACCRUED_EXPENSE_ADD': '应计费用增加',
            'DISPOSAL_LONGASSET_LOSS': '处置长期资产损失',
            'FA_SCRAP_LOSS': '固定资产报废损失',
            'FAIRVALUE_CHANGE_LOSS': '公允价值变动损失',
            'FINANCE_EXPENSE': '财务费用',
            'INVEST_LOSS': '投资损失',
            'DEFER_TAX': '递延所得税调整',
            'DT_ASSET_REDUCE': '递延所得税资产减少',
            'DT_LIAB_ADD': '递延所得税负债增加',
            'PREDICT_LIAB_ADD': '预计负债增加',
            'INVENTORY_REDUCE': '存货减少',
            'OPERATE_RECE_REDUCE': '应收账款减少',
            'OPERATE_PAYABLE_ADD': '应付账款增加',
            'OTHER': '其他',
            'OPERATE_NETCASH_OTHERNOTE': '经营活动净现金流其他说明',
            'OPERATE_NETCASH_BALANCENOTE': '经营活动净现金流合计说明',
            'NETCASH_OPERATENOTE': '经营活动现金流量净额说明',
            'DEBT_TRANSFER_CAPITAL': '债务转资本',
            'CONVERT_BOND_1YEAR': '一年内到期的可转换债券',
            'FINLEASE_OBTAIN_FA': '融资租赁取得固定资产',
            'UNINVOLVE_INVESTFIN_OTHER': '不涉及投资和融资的其他项目',
            'END_CASH': '期末现金余额',
            'BEGIN_CASH': '期初现金余额',
            'END_CASH_EQUIVALENTS': '期末现金等价物余额',
            'BEGIN_CASH_EQUIVALENTS': '期初现金等价物余额',
            'CCE_ADD_OTHERNOTE': '现金及等价物增加其他说明',
            'CCE_ADD_BALANCENOTE': '现金及等价物净增加额说明',
            'CCE_ADDNOTE': '现金及等价物净增加额说明',
            'SALES_SERVICES_YOY': '销售服务收到的现金同比增长',
            'DEPOSIT_INTERBANK_ADD_YOY': '同业存放款项增加额同比增长',
            'LOAN_PBC_ADD_YOY': '向中央银行借款增加额同比增长',
            'OFI_BF_ADD_YOY': '拆入资金增加额同比增长',
            'RECEIVE_ORIGIC_PREMIUM_YOY': '收到原保险保费同比增长',
            'RECEIVE_REINSURE_NET_YOY': '收到再保险净款同比增长',
            'INSURED_INVEST_ADD_YOY': '投保人投资新增同比增长',
            'DISPOSAL_TFA_ADD_YOY': '处置交易性金融资产增加额同比增长',
            'RECEIVE_INTEREST_COMMISSION_YOY': '收到利息和佣金同比增长',
            'BORROW_FUND_ADD_YOY': '借款资金增加额同比增长',
            'LOAN_ADVANCE_REDUCE_YOY': '贷款及垫款减少额同比增长',
            'REPO_BUSINESS_ADD_YOY': '回购业务增加额同比增长',
            'RECEIVE_TAX_REFUND_YOY': '收到退税款同比增长',
            'RECEIVE_OTHER_OPERATE_YOY': '收到其他经营相关款项同比增长',
            'OPERATE_INFLOW_OTHER_YOY': '经营活动流入其他同比增长',
            'OPERATE_INFLOW_BALANCE_YOY': '经营活动现金流合计（流入）同比增长',
            'TOTAL_OPERATE_INFLOW_YOY': '经营活动现金流入总额同比增长',
            'BUY_SERVICES_YOY': '购买服务支付的现金同比增长',
            'LOAN_ADVANCE_ADD_YOY': '贷款及垫款增加额同比增长',
            'PBC_INTERBANK_ADD_YOY': '存放同业款项增加额同比增长',
            'PAY_ORIGIC_COMPENSATE_YOY': '支付原保险赔款同比增长',
            'PAY_INTEREST_COMMISSION_YOY': '支付利息和佣金同比增长',
            'PAY_POLICY_BONUS_YOY': '支付保单红利同比增长',
            'PAY_STAFF_CASH_YOY': '支付职工薪酬同比增长',
            'PAY_ALL_TAX_YOY': '支付各项税费同比增长',
            'PAY_OTHER_OPERATE_YOY': '支付其他经营相关款项同比增长',
            'OPERATE_OUTFLOW_OTHER_YOY': '经营活动流出其他同比增长',
            'OPERATE_OUTFLOW_BALANCE_YOY': '经营活动现金流合计（流出）同比增长',
            'TOTAL_OPERATE_OUTFLOW_YOY': '经营活动现金流出总额同比增长',
            'OPERATE_NETCASH_OTHER_YOY': '经营活动净现金流其他同比增长',
            'OPERATE_NETCASH_BALANCE_YOY': '经营活动净现金流合计同比增长',
            'NETCASH_OPERATE_YOY': '经营活动产生的现金流量净额同比增长',
            'WITHDRAW_INVEST_YOY': '收回投资收到的现金同比增长',
            'RECEIVE_INVEST_INCOME_YOY': '取得投资收益收到的现金同比增长',
            'DISPOSAL_LONG_ASSET_YOY': '处置长期资产收到的现金同比增长',
            'DISPOSAL_SUBSIDIARY_OTHER_YOY': '处置子公司及其他营业单位收到的现金同比增长',
            'REDUCE_PLEDGE_TIMEDEPOSITS_YOY': '减少质押定期存款同比增长',
            'RECEIVE_OTHER_INVEST_YOY': '收到其他投资相关现金同比增长',
            'INVEST_INFLOW_OTHER_YOY': '投资活动流入其他同比增长',
            'INVEST_INFLOW_BALANCE_YOY': '投资活动现金流合计（流入）同比增长',
            'TOTAL_INVEST_INFLOW_YOY': '投资活动现金流入总额同比增长',
            'CONSTRUCT_LONG_ASSET_YOY': '构建长期资产支付的现金同比增长',
            'INVEST_PAY_CASH_YOY': '投资支付的现金同比增长',
            'PLEDGE_LOAN_ADD_YOY': '质押贷款增加额同比增长',
            'OBTAIN_SUBSIDIARY_OTHER_YOY': '取得子公司及其他营业单位支付的现金同比增长',
            'ADD_PLEDGE_TIMEDEPOSITS_YOY': '增加质押定期存款同比增长',
            'PAY_OTHER_INVEST_YOY': '支付其他投资相关款项同比增长',
            'INVEST_OUTFLOW_OTHER_YOY': '投资活动流出其他同比增长',
            'INVEST_OUTFLOW_BALANCE_YOY': '投资活动现金流合计（流出）同比增长',
            'TOTAL_INVEST_OUTFLOW_YOY': '投资活动现金流出总额同比增长',
            'INVEST_NETCASH_OTHER_YOY': '投资活动净现金流其他同比增长',
            'INVEST_NETCASH_BALANCE_YOY': '投资活动净现金流合计同比增长',
            'NETCASH_INVEST_YOY': '投资活动产生的现金流量净额同比增长',
            'ACCEPT_INVEST_CASH_YOY': '吸收投资收到的现金同比增长',
            'SUBSIDIARY_ACCEPT_INVEST_YOY': '子公司接受投资收到的现金同比增长',
            'RECEIVE_LOAN_CASH_YOY': '取得借款收到的现金同比增长',
            'ISSUE_BOND_YOY': '发行债券收到的现金同比增长',
            'RECEIVE_OTHER_FINANCE_YOY': '收到其他筹资相关款项同比增长',
            'FINANCE_INFLOW_OTHER_YOY': '筹资活动流入其他同比增长',
            'FINANCE_INFLOW_BALANCE_YOY': '筹资活动现金流合计（流入）同比增长',
            'TOTAL_FINANCE_INFLOW_YOY': '筹资活动现金流入总额同比增长',
            'PAY_DEBT_CASH_YOY': '偿还债务支付的现金同比增长',
            'ASSIGN_DIVIDEND_PORFIT_YOY': '分配股利或利润支付的现金同比增长',
            'SUBSIDIARY_PAY_DIVIDEND_YOY': '子公司支付股利同比增长',
            'BUY_SUBSIDIARY_EQUITY_YOY': '购买子公司股权支付的现金同比增长',
            'PAY_OTHER_FINANCE_YOY': '支付其他筹资相关款项同比增长',
            'SUBSIDIARY_REDUCE_CASH_YOY': '子公司减少现金同比增长',
            'FINANCE_OUTFLOW_OTHER_YOY': '筹资活动流出其他同比增长',
            'FINANCE_OUTFLOW_BALANCE_YOY': '筹资活动现金流合计（流出）同比增长',
            'TOTAL_FINANCE_OUTFLOW_YOY': '筹资活动现金流出总额同比增长',
            'FINANCE_NETCASH_OTHER_YOY': '筹资活动净现金流其他同比增长',
            'FINANCE_NETCASH_BALANCE_YOY': '筹资活动净现金流合计同比增长',
            'NETCASH_FINANCE_YOY': '筹资活动产生的现金流量净额同比增长',
            'RATE_CHANGE_EFFECT_YOY': '汇率变动影响同比增长',
            'CCE_ADD_OTHER_YOY': '现金及等价物增加其他同比增长',
            'CCE_ADD_BALANCE_YOY': '现金及等价物净增加额同比增长',
            'CCE_ADD_YOY': '现金及等价物净增加额同比增长',
            'BEGIN_CCE_YOY': '期初现金及等价物余额同比增长',
            'END_CCE_OTHER_YOY': '期末现金及等价物余额（其他）同比增长',
            'END_CCE_BALANCE_YOY': '期末现金及等价物余额合计同比增长',
            'END_CCE_YOY': '期末现金及等价物余额同比增长',
            'NETPROFIT_YOY': '净利润同比增长',
            'ASSET_IMPAIRMENT_YOY': '资产减值损失同比增长',
            'FA_IR_DEPR_YOY': '固定资产折旧同比增长',
            'OILGAS_BIOLOGY_DEPR_YOY': '油气生物资产折旧同比增长',
            'IR_DEPR_YOY': '无形资产摊销同比增长',
            'IA_AMORTIZE_YOY': '无形资产摊销同比增长',
            'LPE_AMORTIZE_YOY': '长期待摊费用摊销同比增长',
            'DEFER_INCOME_AMORTIZE_YOY': '递延收益摊销同比增长',
            'PREPAID_EXPENSE_REDUCE_YOY': '预付费用减少同比增长',
            'ACCRUED_EXPENSE_ADD_YOY': '应计费用增加同比增长',
            'DISPOSAL_LONGASSET_LOSS_YOY': '处置长期资产损失同比增长',
            'FA_SCRAP_LOSS_YOY': '固定资产报废损失同比增长',
            'FAIRVALUE_CHANGE_LOSS_YOY': '公允价值变动损失同比增长',
            'FINANCE_EXPENSE_YOY': '财务费用同比增长',
            'INVEST_LOSS_YOY': '投资损失同比增长',
            'DEFER_TAX_YOY': '递延所得税调整同比增长',
            'DT_ASSET_REDUCE_YOY': '递延所得税资产减少同比增长',
            'DT_LIAB_ADD_YOY': '递延所得税负债增加同比增长',
            'PREDICT_LIAB_ADD_YOY': '预计负债增加同比增长',
            'INVENTORY_REDUCE_YOY': '存货减少同比增长',
            'OPERATE_RECE_REDUCE_YOY': '应收账款减少同比增长',
            'OPERATE_PAYABLE_ADD_YOY': '应付账款增加同比增长',
            'OTHER_YOY': '其他同比增长',
            'OPERATE_NETCASH_OTHERNOTE_YOY': '经营活动净现金流其他说明同比增长',
            'OPERATE_NETCASH_BALANCENOTE_YOY': '经营活动净现金流合计说明同比增长',
            'NETCASH_OPERATENOTE_YOY': '经营活动现金流量净额说明同比增长',
            'DEBT_TRANSFER_CAPITAL_YOY': '债务转资本同比增长',
            'CONVERT_BOND_1YEAR_YOY': '一年内到期的可转换债券同比增长',
            'FINLEASE_OBTAIN_FA_YOY': '融资租赁取得固定资产同比增长',
            'UNINVOLVE_INVESTFIN_OTHER_YOY': '不涉及投资和融资的其他项目同比增长',
            'END_CASH_YOY': '期末现金余额同比增长',
            'BEGIN_CASH_YOY': '期初现金余额同比增长',
            'END_CASH_EQUIVALENTS_YOY': '期末现金等价物余额同比增长',
            'BEGIN_CASH_EQUIVALENTS_YOY': '期初现金等价物余额同比增长',
            'CCE_ADD_OTHERNOTE_YOY': '现金及等价物增加其他说明同比增长',
            'CCE_ADD_BALANCENOTE_YOY': '现金及等价物净增加额说明同比增长',
            'CCE_ADDNOTE_YOY': '现金及等价物净增加额说明同比增长',
            'OPINION_TYPE': '审计意见类型',
            'OSOPINION_TYPE': '境外审计意见类型',
            'MINORITY_INTEREST': '少数股东权益',
            'MINORITY_INTEREST_YOY': '少数股东权益同比增长',
            'USERIGHT_ASSET_AMORTIZE': '使用权资产摊销',
            'USERIGHT_ASSET_AMORTIZE_YOY': '使用权资产摊销同比增长'
        }

    try:
        response = requests.get(base_url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        json_data = response.json()
        data = json_data.get("result", {}).get("data", [])
        df = pd.DataFrame(data)
        df.rename(columns=colmap, inplace=True)
        df.报告日 = df.报告日.apply(lambda x: pd.to_datetime(x).strftime('%Y%m%d'))
        return df
    except Exception as e:
        print(f"请求失败：{e}")
        return pd.DataFrame()

def 现金流量表_单季(code: str, report_dates: list = None, page_size: int = 5) -> pd.DataFrame:
    """
    获取东方财富网指定股票的单季现金流量表数据，返回DataFrame。

    参数:
        code (str): 股票代码（如 '600176'）
        report_dates (list): 报告期列表（如 ['2025-03-31', '2024-12-31']），不传则默认近5期
        page_size (int): 返回条数，默认5

    返回:
        pd.DataFrame: 单季现金流量表数据，失败返回空DataFrame
    """
    # 动态获取行业类型
    industry_type = 获取行业类型(code)

    # 构造 type 和 sty 的前缀
    report_prefix = {
        '保险': 'I',
        '银行': 'B',
        '证券': 'S',
        '其他非银行金融':'S',
    }.get(industry_type, 'G')  # 默认为G

    code = encode(code)
    base_url = "https://datacenter.eastmoney.com/securities/api/data/get"

    if report_dates is None:
        # 默认近5期
        report_dates = pd.date_range(end=pd.Timestamp.today(), periods=5, freq="QE").strftime("%Y-%m-%d").tolist()
    # 构造 filter 字符串
    report_dates_str = ",".join([f"'{d}'" for d in report_dates])
    filter_str = f'(SECUCODE="{code}")(REPORT_DATE in ({report_dates_str}))'

    params = {
        "type": f"RPT_F10_FINANCE_{report_prefix}CASHFLOWQC",
        "sty": f"PC_F10_{report_prefix}CASHFLOWQC",
        "filter": filter_str,
        "p": 1,
        "ps": page_size,
        "sr": -1,
        "st": "REPORT_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    colmap = {
            'SECUCODE': '证券代码',
            'SECURITY_CODE': '证券代码',
            'SECURITY_NAME_ABBR': '证券简称',
            'ORG_CODE': '机构代码',
            'ORG_TYPE': '机构类型',
            'REPORT_DATE': '报告日',
            'REPORT_TYPE': '报告类型',
            'REPORT_DATE_NAME': '报告期名称',
            'SECURITY_TYPE_CODE': '证券类型代码',
            'NOTICE_DATE': '公告日期',
            'UPDATE_DATE': '更新日期',
            'CURRENCY': '货币',
            'SALES_SERVICES': '销售服务收到的现金',
            'DEPOSIT_INTERBANK_ADD': '同业存放款项增加额',
            'LOAN_PBC_ADD': '向中央银行借款增加额',
            'OFI_BF_ADD': '拆入资金增加额',
            'RECEIVE_ORIGIC_PREMIUM': '收到原保险保费',
            'RECEIVE_REINSURE_NET': '收到再保险净款',
            'INSURED_INVEST_ADD': '投保人投资新增',
            'DISPOSAL_TFA_ADD': '处置交易性金融资产增加额',
            'RECEIVE_INTEREST_COMMISSION': '收到利息和佣金',
            'BORROW_FUND_ADD': '借款资金增加额',
            'LOAN_ADVANCE_REDUCE': '贷款及垫款减少额',
            'REPO_BUSINESS_ADD': '回购业务增加额',
            'RECEIVE_TAX_REFUND': '收到退税款',
            'RECEIVE_OTHER_OPERATE': '收到其他经营相关款项',
            'OPERATE_INFLOW_OTHER': '经营活动流入其他',
            'OPERATE_INFLOW_BALANCE': '经营活动现金流合计（流入）',
            'TOTAL_OPERATE_INFLOW': '经营活动现金流入总额',
            'BUY_SERVICES': '购买服务支付的现金',
            'LOAN_ADVANCE_ADD': '贷款及垫款增加额',
            'PBC_INTERBANK_ADD': '存放同业款项增加额',
            'PAY_ORIGIC_COMPENSATE': '支付原保险赔款',
            'PAY_INTEREST_COMMISSION': '支付利息和佣金',
            'PAY_POLICY_BONUS': '支付保单红利',
            'PAY_STAFF_CASH': '支付职工薪酬',
            'PAY_ALL_TAX': '支付各项税费',
            'PAY_OTHER_OPERATE': '支付其他经营相关款项',
            'OPERATE_OUTFLOW_OTHER': '经营活动流出其他',
            'OPERATE_OUTFLOW_BALANCE': '经营活动现金流合计（流出）',
            'TOTAL_OPERATE_OUTFLOW': '经营活动现金流出总额',
            'OPERATE_NETCASH_OTHER': '经营活动净现金流其他',
            'OPERATE_NETCASH_BALANCE': '经营活动净现金流合计',
            'NETCASH_OPERATE': '经营活动产生的现金流量净额',
            'WITHDRAW_INVEST': '收回投资收到的现金',
            'RECEIVE_INVEST_INCOME': '取得投资收益收到的现金',
            'DISPOSAL_LONG_ASSET': '处置长期资产收到的现金',
            'DISPOSAL_SUBSIDIARY_OTHER': '处置子公司及其他营业单位收到的现金',
            'REDUCE_PLEDGE_TIMEDEPOSITS': '减少质押定期存款',
            'RECEIVE_OTHER_INVEST': '收到其他投资相关现金',
            'INVEST_INFLOW_OTHER': '投资活动流入其他',
            'INVEST_INFLOW_BALANCE': '投资活动现金流合计（流入）',
            'TOTAL_INVEST_INFLOW': '投资活动现金流入总额',
            'CONSTRUCT_LONG_ASSET': '构建长期资产支付的现金',
            'INVEST_PAY_CASH': '投资支付的现金',
            'PLEDGE_LOAN_ADD': '质押贷款增加额',
            'OBTAIN_SUBSIDIARY_OTHER': '取得子公司及其他营业单位支付的现金',
            'ADD_PLEDGE_TIMEDEPOSITS': '增加质押定期存款',
            'PAY_OTHER_INVEST': '支付其他投资相关款项',
            'INVEST_OUTFLOW_OTHER': '投资活动流出其他',
            'INVEST_OUTFLOW_BALANCE': '投资活动现金流合计（流出）',
            'TOTAL_INVEST_OUTFLOW': '投资活动现金流出总额',
            'INVEST_NETCASH_OTHER': '投资活动净现金流其他',
            'INVEST_NETCASH_BALANCE': '投资活动净现金流合计',
            'NETCASH_INVEST': '投资活动产生的现金流量净额',
            'ACCEPT_INVEST_CASH': '吸收投资收到的现金',
            'SUBSIDIARY_ACCEPT_INVEST': '子公司接受投资收到的现金',
            'RECEIVE_LOAN_CASH': '取得借款收到的现金',
            'ISSUE_BOND': '发行债券收到的现金',
            'RECEIVE_OTHER_FINANCE': '收到其他筹资相关款项',
            'FINANCE_INFLOW_OTHER': '筹资活动流入其他',
            'FINANCE_INFLOW_BALANCE': '筹资活动现金流合计（流入）',
            'TOTAL_FINANCE_INFLOW': '筹资活动现金流入总额',
            'PAY_DEBT_CASH': '偿还债务支付的现金',
            'ASSIGN_DIVIDEND_PORFIT': '分配股利或利润支付的现金',
            'SUBSIDIARY_PAY_DIVIDEND': '子公司支付股利',
            'BUY_SUBSIDIARY_EQUITY': '购买子公司股权支付的现金',
            'PAY_OTHER_FINANCE': '支付其他筹资相关款项',
            'SUBSIDIARY_REDUCE_CASH': '子公司减少现金',
            'FINANCE_OUTFLOW_OTHER': '筹资活动流出其他',
            'FINANCE_OUTFLOW_BALANCE': '筹资活动现金流合计（流出）',
            'TOTAL_FINANCE_OUTFLOW': '筹资活动现金流出总额',
            'FINANCE_NETCASH_OTHER': '筹资活动净现金流其他',
            'FINANCE_NETCASH_BALANCE': '筹资活动净现金流合计',
            'NETCASH_FINANCE': '筹资活动产生的现金流量净额',
            'RATE_CHANGE_EFFECT': '汇率变动影响',
            'CCE_ADD_OTHER': '现金及等价物增加其他',
            'CCE_ADD_BALANCE': '现金及等价物净增加额',
            'CCE_ADD': '现金及等价物净增加额',
            'BEGIN_CCE': '期初现金及等价物余额',
            'END_CCE_OTHER': '期末现金及等价物余额（其他）',
            'END_CCE_BALANCE': '期末现金及等价物余额合计',
            'END_CCE': '期末现金及等价物余额',
            
            # QOQ (环比) 字段
            'SALES_SERVICES_QOQ': '销售服务收到的现金环比',
            'DEPOSIT_INTERBANK_ADD_QOQ': '同业存放款项增加额环比',
            'LOAN_PBC_ADD_QOQ': '向中央银行借款增加额环比',
            'OFI_BF_ADD_QOQ': '拆入资金增加额环比',
            'RECEIVE_ORIGIC_PREMIUM_QOQ': '收到原保险保费环比',
            'RECEIVE_REINSURE_NET_QOQ': '收到再保险净款环比',
            'INSURED_INVEST_ADD_QOQ': '投保人投资新增环比',
            'DISPOSAL_TFA_ADD_QOQ': '处置交易性金融资产增加额环比',
            'RECEIVE_INTEREST_COMMISSION_QOQ': '收到利息和佣金环比',
            'BORROW_FUND_ADD_QOQ': '借款资金增加额环比',
            'LOAN_ADVANCE_REDUCE_QOQ': '贷款及垫款减少额环比',
            'REPO_BUSINESS_ADD_QOQ': '回购业务增加额环比',
            'RECEIVE_TAX_REFUND_QOQ': '收到退税款环比',
            'RECEIVE_OTHER_OPERATE_QOQ': '收到其他经营相关款项环比',
            'OPERATE_INFLOW_OTHER_QOQ': '经营活动流入其他环比',
            'OPERATE_INFLOW_BALANCE_QOQ': '经营活动现金流合计（流入）环比',
            'TOTAL_OPERATE_INFLOW_QOQ': '经营活动现金流入总额环比',
            'BUY_SERVICES_QOQ': '购买服务支付的现金环比',
            'LOAN_ADVANCE_ADD_QOQ': '贷款及垫款增加额环比',
            'PBC_INTERBANK_ADD_QOQ': '存放同业款项增加额环比',
            'PAY_ORIGIC_COMPENSATE_QOQ': '支付原保险赔款环比',
            'PAY_INTEREST_COMMISSION_QOQ': '支付利息和佣金环比',
            'PAY_POLICY_BONUS_QOQ': '支付保单红利环比',
            'PAY_STAFF_CASH_QOQ': '支付职工薪酬环比',
            'PAY_ALL_TAX_QOQ': '支付各项税费环比',
            'PAY_OTHER_OPERATE_QOQ': '支付其他经营相关款项环比',
            'OPERATE_OUTFLOW_OTHER_QOQ': '经营活动流出其他环比',
            'OPERATE_OUTFLOW_BALANCE_QOQ': '经营活动现金流合计（流出）环比',
            'TOTAL_OPERATE_OUTFLOW_QOQ': '经营活动现金流出总额环比',
            'OPERATE_NETCASH_OTHER_QOQ': '经营活动净现金流其他环比',
            'OPERATE_NETCASH_BALANCE_QOQ': '经营活动净现金流合计环比',
            'NETCASH_OPERATE_QOQ': '经营活动产生的现金流量净额环比',
            'WITHDRAW_INVEST_QOQ': '收回投资收到的现金环比',
            'RECEIVE_INVEST_INCOME_QOQ': '取得投资收益收到的现金环比',
            'DISPOSAL_LONG_ASSET_QOQ': '处置长期资产收到的现金环比',
            'DISPOSAL_SUBSIDIARY_OTHER_QOQ': '处置子公司及其他营业单位收到的现金环比',
            'REDUCE_PLEDGE_TIMEDEPOSITS_QOQ': '减少质押定期存款环比',
            'RECEIVE_OTHER_INVEST_QOQ': '收到其他投资相关现金环比',
            'INVEST_INFLOW_OTHER_QOQ': '投资活动流入其他环比',
            'INVEST_INFLOW_BALANCE_QOQ': '投资活动现金流合计（流入）环比',
            'TOTAL_INVEST_INFLOW_QOQ': '投资活动现金流入总额环比',
            'CONSTRUCT_LONG_ASSET_QOQ': '构建长期资产支付的现金环比',
            'INVEST_PAY_CASH_QOQ': '投资支付的现金环比',
            'PLEDGE_LOAN_ADD_QOQ': '质押贷款增加额环比',
            'OBTAIN_SUBSIDIARY_OTHER_QOQ': '取得子公司及其他营业单位支付的现金环比',
            'ADD_PLEDGE_TIMEDEPOSITS_QOQ': '增加质押定期存款环比',
            'PAY_OTHER_INVEST_QOQ': '支付其他投资相关款项环比',
            'INVEST_OUTFLOW_OTHER_QOQ': '投资活动流出其他环比',
            'INVEST_OUTFLOW_BALANCE_QOQ': '投资活动现金流合计（流出）环比',
            'TOTAL_INVEST_OUTFLOW_QOQ': '投资活动现金流出总额环比',
            'INVEST_NETCASH_OTHER_QOQ': '投资活动净现金流其他环比',
            'INVEST_NETCASH_BALANCE_QOQ': '投资活动净现金流合计环比',
            'NETCASH_INVEST_QOQ': '投资活动产生的现金流量净额环比',
            'ACCEPT_INVEST_CASH_QOQ': '吸收投资收到的现金环比',
            'SUBSIDIARY_ACCEPT_INVEST_QOQ': '子公司接受投资收到的现金环比',
            'RECEIVE_LOAN_CASH_QOQ': '取得借款收到的现金环比',
            'ISSUE_BOND_QOQ': '发行债券收到的现金环比',
            'RECEIVE_OTHER_FINANCE_QOQ': '收到其他筹资相关款项环比',
            'FINANCE_INFLOW_OTHER_QOQ': '筹资活动流入其他环比',
            'FINANCE_INFLOW_BALANCE_QOQ': '筹资活动现金流合计（流入）环比',
            'TOTAL_FINANCE_INFLOW_QOQ': '筹资活动现金流入总额环比',
            'PAY_DEBT_CASH_QOQ': '偿还债务支付的现金环比',
            'ASSIGN_DIVIDEND_PORFIT_QOQ': '分配股利或利润支付的现金环比',
            'SUBSIDIARY_PAY_DIVIDEND_QOQ': '子公司支付股利环比',
            'BUY_SUBSIDIARY_EQUITY_QOQ': '购买子公司股权支付的现金环比',
            'PAY_OTHER_FINANCE_QOQ': '支付其他筹资相关款项环比',
            'SUBSIDIARY_REDUCE_CASH_QOQ': '子公司减少现金环比',
            'FINANCE_OUTFLOW_OTHER_QOQ': '筹资活动流出其他环比',
            'FINANCE_OUTFLOW_BALANCE_QOQ': '筹资活动现金流合计（流出）环比',
            'TOTAL_FINANCE_OUTFLOW_QOQ': '筹资活动现金流出总额环比',
            'FINANCE_NETCASH_OTHER_QOQ': '筹资活动净现金流其他环比',
            'FINANCE_NETCASH_BALANCE_QOQ': '筹资活动净现金流合计环比',
            'NETCASH_FINANCE_QOQ': '筹资活动产生的现金流量净额环比',
            'RATE_CHANGE_EFFECT_QOQ': '汇率变动影响环比',
            'CCE_ADD_OTHER_QOQ': '现金及等价物增加其他环比',
            'CCE_ADD_BALANCE_QOQ': '现金及等价物净增加额环比',
            'CCE_ADD_QOQ': '现金及等价物净增加额环比',
            'BEGIN_CCE_QOQ': '期初现金及等价物余额环比',
            'END_CCE_OTHER_QOQ': '期末现金及等价物余额（其他）环比',
            'END_CCE_BALANCE_QOQ': '期末现金及等价物余额合计环比',
            'END_CCE_QOQ': '期末现金及等价物余额环比',
            
            # 利润表相关
            'NETPROFIT': '净利润',
            'ASSET_IMPAIRMENT': '资产减值损失',
            'FA_IR_DEPR': '固定资产折旧',
            'OILGAS_BIOLOGY_DEPR': '油气生物资产折旧',
            'IR_DEPR': '无形资产摊销',
            'IA_AMORTIZE': '无形资产摊销',
            'LPE_AMORTIZE': '长期待摊费用摊销',
            'DEFER_INCOME_AMORTIZE': '递延收益摊销',
            'PREPAID_EXPENSE_REDUCE': '预付费用减少',
            'ACCRUED_EXPENSE_ADD': '应计费用增加',
            'DISPOSAL_LONGASSET_LOSS': '处置长期资产损失',
            'FA_SCRAP_LOSS': '固定资产报废损失',
            'FAIRVALUE_CHANGE_LOSS': '公允价值变动损失',
            'FINANCE_EXPENSE': '财务费用',
            'INVEST_LOSS': '投资损失',
            'DEFER_TAX': '递延所得税调整',
            'DT_ASSET_REDUCE': '递延所得税资产减少',
            'DT_LIAB_ADD': '递延所得税负债增加',
            'PREDICT_LIAB_ADD': '预计负债增加',
            'INVENTORY_REDUCE': '存货减少',
            'OPERATE_RECE_REDUCE': '应收账款减少',
            'OPERATE_PAYABLE_ADD': '应付账款增加',
            'OTHER': '其他',
            'OPERATE_NETCASH_OTHERNOTE': '经营活动净现金流其他说明',
            'OPERATE_NETCASH_BALANCENOTE': '经营活动净现金流合计说明',
            'NETCASH_OPERATENOTE': '经营活动现金流量净额说明',
            'DEBT_TRANSFER_CAPITAL': '债务转资本',
            'CONVERT_BOND_1YEAR': '一年内到期的可转换债券',
            'FINLEASE_OBTAIN_FA': '融资租赁取得固定资产',
            'UNINVOLVE_INVESTFIN_OTHER': '不涉及投资和融资的其他项目',
            'END_CASH': '期末现金余额',
            'BEGIN_CASH': '期初现金余额',
            'END_CASH_EQUIVALENTS': '期末现金等价物余额',
            'BEGIN_CASH_EQUIVALENTS': '期初现金等价物余额',
            'CCE_ADD_OTHERNOTE': '现金及等价物增加其他说明',
            'CCE_ADD_BALANCENOTE': '现金及等价物净增加额说明',
            'CCE_ADDNOTE': '现金及等价物净增加额说明',
            'MINORITY_INTEREST': '少数股东损益',
            'OPINION_TYPE': '审计意见类型',
            'OSOPINION_TYPE': '境外审计意见类型',
            'LISTING_STATE': '上市状态',
            
            # YOY (同比) 补充字段
            'SALES_SERVICES_YOY': '销售服务收到的现金同比增长',
            'DEPOSIT_INTERBANK_ADD_YOY': '同业存放款项增加额同比增长',
            'LOAN_PBC_ADD_YOY': '向中央银行借款增加额同比增长',
            'OFI_BF_ADD_YOY': '拆入资金增加额同比增长',
            'RECEIVE_ORIGIC_PREMIUM_YOY': '收到原保险保费同比增长',
            'RECEIVE_REINSURE_NET_YOY': '收到再保险净款同比增长',
            'INSURED_INVEST_ADD_YOY': '投保人投资新增同比增长',
            'DISPOSAL_TFA_ADD_YOY': '处置交易性金融资产增加额同比增长',
            'RECEIVE_INTEREST_COMMISSION_YOY': '收到利息和佣金同比增长',
            'BORROW_FUND_ADD_YOY': '借款资金增加额同比增长',
            'LOAN_ADVANCE_REDUCE_YOY': '贷款及垫款减少额同比增长',
            'REPO_BUSINESS_ADD_YOY': '回购业务增加额同比增长',
            'RECEIVE_TAX_REFUND_YOY': '收到退税款同比增长',
            'RECEIVE_OTHER_OPERATE_YOY': '收到其他经营相关款项同比增长',
            'OPERATE_INFLOW_OTHER_YOY': '经营活动流入其他同比增长',
            'OPERATE_INFLOW_BALANCE_YOY': '经营活动现金流合计（流入）同比增长',
            'TOTAL_OPERATE_INFLOW_YOY': '经营活动现金流入总额同比增长',
            'BUY_SERVICES_YOY': '购买服务支付的现金同比增长',
            'LOAN_ADVANCE_ADD_YOY': '贷款及垫款增加额同比增长',
            'PBC_INTERBANK_ADD_YOY': '存放同业款项增加额同比增长',
            'PAY_ORIGIC_COMPENSATE_YOY': '支付原保险赔款同比增长',
            'PAY_INTEREST_COMMISSION_YOY': '支付利息和佣金同比增长',
            'PAY_POLICY_BONUS_YOY': '支付保单红利同比增长',
            'PAY_STAFF_CASH_YOY': '支付职工薪酬同比增长',
            'PAY_ALL_TAX_YOY': '支付各项税费同比增长',
            'PAY_OTHER_OPERATE_YOY': '支付其他经营相关款项同比增长',
            'OPERATE_OUTFLOW_OTHER_YOY': '经营活动流出其他同比增长',
            'OPERATE_OUTFLOW_BALANCE_YOY': '经营活动现金流合计（流出）同比增长',
            'TOTAL_OPERATE_OUTFLOW_YOY': '经营活动现金流出总额同比增长',
            'OPERATE_NETCASH_OTHER_YOY': '经营活动净现金流其他同比增长',
            'OPERATE_NETCASH_BALANCE_YOY': '经营活动净现金流合计同比增长',
            'NETCASH_OPERATE_YOY': '经营活动产生的现金流量净额同比增长',
            'WITHDRAW_INVEST_YOY': '收回投资收到的现金同比增长',
            'RECEIVE_INVEST_INCOME_YOY': '取得投资收益收到的现金同比增长',
            'DISPOSAL_LONG_ASSET_YOY': '处置长期资产收到的现金同比增长',
            'DISPOSAL_SUBSIDIARY_OTHER_YOY': '处置子公司及其他营业单位收到的现金同比增长',
            'REDUCE_PLEDGE_TIMEDEPOSITS_YOY': '减少质押定期存款同比增长',
            'RECEIVE_OTHER_INVEST_YOY': '收到其他投资相关现金同比增长',
            'INVEST_INFLOW_OTHER_YOY': '投资活动流入其他同比增长',
            'INVEST_INFLOW_BALANCE_YOY': '投资活动现金流合计（流入）同比增长',
            'TOTAL_INVEST_INFLOW_YOY': '投资活动现金流入总额同比增长',
            'CONSTRUCT_LONG_ASSET_YOY': '构建长期资产支付的现金同比增长',
            'INVEST_PAY_CASH_YOY': '投资支付的现金同比增长',
            'PLEDGE_LOAN_ADD_YOY': '质押贷款增加额同比增长',
            'OBTAIN_SUBSIDIARY_OTHER_YOY': '取得子公司及其他营业单位支付的现金同比增长',
            'ADD_PLEDGE_TIMEDEPOSITS_YOY': '增加质押定期存款同比增长',
            'PAY_OTHER_INVEST_YOY': '支付其他投资相关款项同比增长',
            'INVEST_OUTFLOW_OTHER_YOY': '投资活动流出其他同比增长',
            'INVEST_OUTFLOW_BALANCE_YOY': '投资活动现金流合计（流出）同比增长',
            'TOTAL_INVEST_OUTFLOW_YOY': '投资活动现金流出总额同比增长',
            'INVEST_NETCASH_OTHER_YOY': '投资活动净现金流其他同比增长',
            'INVEST_NETCASH_BALANCE_YOY': '投资活动净现金流合计同比增长',
            'NETCASH_INVEST_YOY': '投资活动产生的现金流量净额同比增长',
            'ACCEPT_INVEST_CASH_YOY': '吸收投资收到的现金同比增长',
            'SUBSIDIARY_ACCEPT_INVEST_YOY': '子公司接受投资收到的现金同比增长',
            'RECEIVE_LOAN_CASH_YOY': '取得借款收到的现金同比增长',
            'ISSUE_BOND_YOY': '发行债券收到的现金同比增长',
            'RECEIVE_OTHER_FINANCE_YOY': '收到其他筹资相关款项同比增长',
            'FINANCE_INFLOW_OTHER_YOY': '筹资活动流入其他同比增长',
            'FINANCE_INFLOW_BALANCE_YOY': '筹资活动现金流合计（流入）同比增长',
            'TOTAL_FINANCE_INFLOW_YOY': '筹资活动现金流入总额同比增长',
            'PAY_DEBT_CASH_YOY': '偿还债务支付的现金同比增长',
            'ASSIGN_DIVIDEND_PORFIT_YOY': '分配股利或利润支付的现金同比增长',
            'SUBSIDIARY_PAY_DIVIDEND_YOY': '子公司支付股利同比增长',
            'BUY_SUBSIDIARY_EQUITY_YOY': '购买子公司股权支付的现金同比增长',
            'PAY_OTHER_FINANCE_YOY': '支付其他筹资相关款项同比增长',
            'SUBSIDIARY_REDUCE_CASH_YOY': '子公司减少现金同比增长',
            'FINANCE_OUTFLOW_OTHER_YOY': '筹资活动流出其他同比增长',
            'FINANCE_OUTFLOW_BALANCE_YOY': '筹资活动现金流合计（流出）同比增长',
            'TOTAL_FINANCE_OUTFLOW_YOY': '筹资活动现金流出总额同比增长',
            'FINANCE_NETCASH_OTHER_YOY': '筹资活动净现金流其他同比增长',
            'FINANCE_NETCASH_BALANCE_YOY': '筹资活动净现金流合计同比增长',
            'NETCASH_FINANCE_YOY': '筹资活动产生的现金流量净额同比增长',
            'RATE_CHANGE_EFFECT_YOY': '汇率变动影响同比增长',
            'CCE_ADD_OTHER_YOY': '现金及等价物增加其他同比增长',
            'CCE_ADD_BALANCE_YOY': '现金及等价物净增加额同比增长',
            'CCE_ADD_YOY': '现金及等价物净增加额同比增长',
            'BEGIN_CCE_YOY': '期初现金及等价物余额同比增长',
            'END_CCE_OTHER_YOY': '期末现金及等价物余额（其他）同比增长',
            'END_CCE_BALANCE_YOY': '期末现金及等价物余额合计同比增长',
            'END_CCE_YOY': '期末现金及等价物余额同比增长',
            'NETPROFIT_YOY': '净利润同比增长',
            'ASSET_IMPAIRMENT_YOY': '资产减值损失同比增长',
            'FA_IR_DEPR_YOY': '固定资产折旧同比增长',
            'OILGAS_BIOLOGY_DEPR_YOY': '油气生物资产折旧同比增长',
            'IR_DEPR_YOY': '无形资产摊销同比增长',
            'IA_AMORTIZE_YOY': '无形资产摊销同比增长',
            'LPE_AMORTIZE_YOY': '长期待摊费用摊销同比增长',
            'DEFER_INCOME_AMORTIZE_YOY': '递延收益摊销同比增长',
            'PREPAID_EXPENSE_REDUCE_YOY': '预付费用减少同比增长',
            'ACCRUED_EXPENSE_ADD_YOY': '应计费用增加同比增长',
            'DISPOSAL_LONGASSET_LOSS_YOY': '处置长期资产损失同比增长',
            'FA_SCRAP_LOSS_YOY': '固定资产报废损失同比增长',
            'FAIRVALUE_CHANGE_LOSS_YOY': '公允价值变动损失同比增长',
            'FINANCE_EXPENSE_YOY': '财务费用同比增长',
            'INVEST_LOSS_YOY': '投资损失同比增长',
            'DEFER_TAX_YOY': '递延所得税调整同比增长',
            'DT_ASSET_REDUCE_YOY': '递延所得税资产减少同比增长',
            'DT_LIAB_ADD_YOY': '递延所得税负债增加同比增长',
            'PREDICT_LIAB_ADD_YOY': '预计负债增加同比增长',
            'INVENTORY_REDUCE_YOY': '存货减少同比增长',
            'OPERATE_RECE_REDUCE_YOY': '应收账款减少同比增长',
            'OPERATE_PAYABLE_ADD_YOY': '应付账款增加同比增长',
            'OTHER_YOY': '其他同比增长',
            'OPERATE_NETCASH_OTHERNOTE_YOY': '经营活动净现金流其他说明同比增长',
            'OPERATE_NETCASH_BALANCENOTE_YOY': '经营活动净现金流合计说明同比增长',
            'NETCASH_OPERATENOTE_YOY': '经营活动现金流量净额说明同比增长',
            'DEBT_TRANSFER_CAPITAL_YOY': '债务转资本同比增长',
            'CONVERT_BOND_1YEAR_YOY': '一年内到期的可转换债券同比增长',
            'FINLEASE_OBTAIN_FA_YOY': '融资租赁取得固定资产同比增长',
            'UNINVOLVE_INVESTFIN_OTHER_YOY': '不涉及投资和融资的其他项目同比增长',
            'END_CASH_YOY': '期末现金余额同比增长',
            'BEGIN_CASH_YOY': '期初现金余额同比增长',
            'END_CASH_EQUIVALENTS_YOY': '期末现金等价物余额同比增长',
            'BEGIN_CASH_EQUIVALENTS_YOY': '期初现金等价物余额同比增长',
            'CCE_ADD_OTHERNOTE_YOY': '现金及等价物增加其他说明同比增长',
            'CCE_ADD_BALANCENOTE_YOY': '现金及等价物净增加额说明同比增长',
            'CCE_ADDNOTE_YOY': '现金及等价物净增加额说明同比增长',
            'MINORITY_INTEREST_YOY': '少数股东损益同比增长'
        }

    try:
        response = requests.get(base_url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        json_data = response.json()
        data = json_data.get("result", {}).get("data", [])
        df = pd.DataFrame(data)
        df.rename(columns=colmap, inplace=True)
        df.报告日 = df.报告日.apply(lambda x: pd.to_datetime(x).strftime('%Y%m%d'))
        return df
    except Exception as e:
        print(f"请求失败：{e}")
        return pd.DataFrame()

def 控股参股(code: str, page_size: int = 200) -> pd.DataFrame:
    """
    获取东方财富网指定股票的控股、参股公司信息。

    参数:
        code (str): 股票代码（如 '002432'）
        page_size (int): 返回条数，默认10

    返回:
        pd.DataFrame: 控股、参股公司信息，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_PUBLIC_OP_HOLDINGORG",
        "columns": "SECUCODE,SECURITY_CODE,HOLD_ORG_NAME,REG_CAPITAL,ORG_HOLD_RATIO",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": 1,
        "sortColumns": "ORG_RANK",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                colmap = {
                    'SECUCODE': '证券代码',
                    'SECURITY_CODE': '股票代码',
                    'HOLD_ORG_NAME': '控股参股机构名称',
                    'REG_CAPITAL': '注册资本',
                    'ORG_HOLD_RATIO': '持股比例'
                }
                df.rename(columns=colmap, inplace=True)
                df = df[['控股参股机构名称', '注册资本', '持股比例']]
                df["注册资本_元人民币"] = df["注册资本"].apply(parse_capital)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 分红融资概览(code: str, page_size: int = 50) -> pd.DataFrame:
    """
    获取东方财富网指定股票的分红融资概览信息。

    参数:
        code (str): 股票代码（如 '002401'）
        page_size (int): 返回条数，默认50

    返回:
        pd.DataFrame: 分红融资概览数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_DIVIDENDNEW_PROFILE",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": "",
        "sortColumns": "",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                # 字段映射（可根据实际返回字段补充/调整）
                # ...existing code...
                colmap = {
                    "SECUCODE": "证券代码",
                    "SECURITY_CODE": "股票代码",
                    "SECURITY_NAME_ABBR": "股票简称",
                    "TOTAL_DIVIDEND": "累计分红总额",
                    "TOTAL_RAISE_FUND": "累计融资总额",
                    "DIVIDEND_NUM": "累计派现次数",
                    "TOTAL_NUM": "累计融资次数",
                    "DIVIDEND_RATIO": "股息率",
                    "DIVIDEND_PAY_RATIO": "股息支付率",
                    "DIVIDEND_FINANCE_RATIO": "派现融资比",
                    "IPO_NUM": "IPO次数",
                    "IPO_RAISE_FUND": "IPO融资额",
                    "SEO_NUM": "增发次数",
                    "SEO_RAISE_FUND": "增发融资额",
                    "ALLOTMENT_NUM": "配股次数",
                    "ALLOTMENT_RAISE_FUND": "配股融资额",
                    "PREFERRED_NUM": "优先股次数",
                    "PREFERRED_RAISE_FUND": "优先股融资额",
                    "BOND_NUM": "可转债次数",
                    "BOND_RAISE_FUND": "可转债融资额",
                    "RF_NUM": "再融资次数",
                    "RF_RAISE_FUND": "再融资总额",
                    "DIVIDEND_RATIO_TTB": "分红率(TTB)",
                    "TOTAL_DIVIDEND_A": "A股累计分红"
                }
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 分红提示(code: str, page_size: int = 50) -> pd.DataFrame:
    """
    获取东方财富网指定股票的分红提示信息。

    参数:
        code (str): 股票代码（如 '002401'）
        page_size (int): 返回条数，默认50

    返回:
        pd.DataFrame: 分红提示数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_DIVIDENDNEW_LITY",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": "",
        "sortColumns": "",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                # 字段映射（可根据实际返回字段补充/调整）
                colmap = {
                    "SECUCODE": "证券代码",
                    "SECURITY_CODE": "股票代码",
                    "SECURITY_NAME_ABBR": "股票简称",
                    "DIVIDEND_LEVEL": "潜在派现概率",
                    "SCORE": "分红评分",
                    "REPORT_TYPE": "报告类型",
                    "BASIC_EPS": "每股收益",
                    "PER_UNASSIGN_PROFIT": "每股未分配利润",
                    "PER_NETCASH_OPERATE": "每股经营现金流",
                    "REPORT_YEAR_TYPE": "报告年度类型",
                    "PER_DIVIDEND": "每股分红",
                    "REPORT_MID_TYPE": "报告中期类型",
                    "IS_DIVIDEND": "是否分红",
                    "PUBLISH_INFO": "公告信息",
                    "IMPL_PLAN_PROFILE": "实施方案简介",
                    "IS_LXWFH": "是否连续未分红",
                    "LXWFH_MARK": "连续未分红标记",
                    "DIVIDEND_SUM_2Y": "近2年累计分红派现次数",
                    "IS_LISTING_5Y": "是否上市5年",
                    "DISCOUNT": "折价率",
                    "LXWFH_NUM": "连续未分红年数",
                    "DIVIDEND_SUM_5Y": "近5年累计分红派现次数"
                }
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return

def 分红明细(code: str, page_size: int = 100) -> pd.DataFrame:
    """
    获取东方财富网指定股票的分红明细信息。

    参数:
        code (str): 股票代码（如 '002401'）
        page_size (int): 返回条数，默认10

    返回:
        pd.DataFrame: 分红明细数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_DIVIDEND_MAIN",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": -1,
        "sortColumns": "NOTICE_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                colmap = {
                    'SECUCODE': '证券代码',
                    'SECURITY_CODE': '股票代码',
                    'SECURITY_NAME_ABBR': '股票简称',
                    'NOTICE_DATE': '公告日期',
                    'IMPL_PLAN_PROFILE': '实施方案简介',
                    'ASSIGN_PROGRESS': '分红进度',
                    'EQUITY_RECORD_DATE': '股权登记日',
                    'EX_DIVIDEND_DATE': '除权除息日',
                    'PAY_CASH_DATE': '派息日',
                    'IS_UNASSIGN': '是否未分配',
                    'REPORT_DATE': '报告期',
                    'ASSIGN_OBJECT': '分红对象',
                    'IMPL_PLAN_NEWPROFILE': '新实施方案简介',
                    'NEW_PROFILE': '新方案摘要',
                    'GMDECISION_NOTICE_DATE': '股东大会决议公告日',
                    'INFO_CODE': '信息代码',
                    'DAT_YAGGR': '股东大会日期',
                    'TOTAL_DIVIDEND': '分红总额',
                    'TOTAL_DIVIDEND_A': 'A股分红总额',
                    'REPORT_TIME': '报告时间',
                    'DAT_YAGGR_TODAY': '今日股东大会日期',
                    'NOTICE_TODAY': '今日公告',
                    'GMDECISION_TODAY': '今日股东大会决议',
                    'DIRECTORSUPERVISOR_TODAY': '今日董事监事会',
                    'EQUITY_TODAY': '今日股权登记',
                    'EX_DIVIDEND_TODAY': '今日除权除息',
                    'PAYCASH_TODAY': '今日派息',
                    'IS_PAYCASH': '是否派息',
                    'IS_EQUITY_RECENT': '是否近期股权登记',
                    'LAST_TRADE_DATE': '最后交易日'
                }
                df.rename(columns=colmap, inplace=True)
                # 删除所有值为0的列
                df = df.iloc[:,:20]
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")

def 历年分红融资(code: str, page_size: int = 100) -> pd.DataFrame:
    """
    获取东方财富网指定股票的历年分红融资信息。

    参数:
        code (str): 股票代码（如 '000725'）
        page_size (int): 返回条数，默认6

    返回:
        pd.DataFrame: 历年分红融资数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_DIVIDEND_ALLCOMPRE",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": -1,
        "sortColumns": "STATISTICS_YEAR",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        'SECUCODE': '证券代码',
        'SECURITY_CODE': '股票代码',
        'SECURITY_NAME_ABBR': '股票简称',
        'STATISTICS_YEAR': '统计年度',
        'TOTAL_DIVIDEND': '分红总额',
        'SEO_NUM': '增发数量（股）',
        'ALLOTMENT_NUM': '配股数量（股）',
        'IPO_NUM': 'IPO数量（股）',
        'TOTAL_DIVIDEND_REPO': '回购分红总额',
        'REPO_AMT': '回购金额',
        'TOTAL_DIVIDEND_HYA': '分红总额',
        'TOTAL_DIVIDEND_HYAREPO': '回购+分红+再融资总额'
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 增发明细(code: str, page_size: int = 100) -> pd.DataFrame:
    """
    获取东方财富网指定股票的融资明细信息。

    参数:
        code (str): 股票代码（如 '000725'）
        page_size (int): 返回条数，默认100

    返回:
        pd.DataFrame: 融资明细数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_DIVIDEND_SEO",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": -1,
        "sortColumns": "NOTICE_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        'SECUCODE': '证券代码',
        'SECURITY_CODE': '股票代码',
        'SECURITY_NAME_ABBR': '股票简称',
        'NOTICE_DATE': '发行日期',
        'ISSUE_NUM': '发行数量',
        'NET_RAISE_FUNDS': '募集资金净额',
        'ISSUE_PRICE': '发行价格',
        'LISTING_STATE': '上市状态',
        'ISSUE_WAY_EXPLAIN': '发行方式说明',
        'REG_DATE': '核准日期',
        'LISTING_DATE': '上市日期',
        'RECEIVE_DATE': '到账日期',
        'SEO_PURPOSE': '增发用途',
        'TOTAL_RAISE_FUNDS': '募集资金总额'
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            if result is None:
                print("返回数据为空")
                return pd.DataFrame()
            result_data = result.get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 发债明细(code: str, page_size: int = 100) -> pd.DataFrame:
    """
    获取东方财富网指定股票的发债明细信息。

    参数:
        code (str): 股票代码（如 '000725'）
        page_size (int): 返回条数，默认100

    返回:
        pd.DataFrame: 发债明细数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_DIVIDEND_BOND",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": -1,
        "sortColumns": "NOTICE_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        'SECUCODE': '证券代码',
        'SECURITY_CODE': '股票代码',
        'SECURITY_NAME_ABBR': '股票简称',
        'BOND_COMBINE_CODE': '债券合并代码',
        'BOND_NAME_ABBR': '债券简称',
        'BOND_TYPE': '债券类型',
        'BOND_TYPE_CODE': '债券类型代码',
        'NOTICE_DATE': '公告日期',
        'VALUE_DATE': '起息日',
        'EXPIRE_DATE': '到期日',
        'PAR_VALUE': '面值',
        'ISSUE_PRICE': '发行价格',
        'ISSUE_COUPON_IR': '票面利率',
        'BOND_EXPIRE': '债券期限',
        'ISSUE_SCALE': '发行规模',
        'RESIDUAL_EXPIRE': '剩余期限',
        'TRANSFER_START_DATE': '转股起始日',
        'TRANSFER_END_DATE': '转股截止日',
        'INITIAL_TRANSFER_PRICE': '初始转股价格',
        'INITIAL_TRANSFER_RATIO': '初始转股比例',
        'PURPOSE': '募集资金用途',
        'LISTING_STATE': '上市状态',
        'LISTING_DATE': '上市日期'
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            if result is None:
                print("返回数据为空")
                return pd.DataFrame()
            result_data = result.get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 配股明细(code: str, page_size: int = 100) -> pd.DataFrame:
    """
    获取东方财富网指定股票的配股明细信息。

    参数:
        code (str): 股票代码（如 '000001'）
        page_size (int): 返回条数，默认100

    返回:
        pd.DataFrame: 配股明细数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_DIVIDEND_ALLOTMENT",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": -1,
        "sortColumns": "NOTICE_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        'SECUCODE': '证券代码',
        'SECURITY_CODE': '股票代码',
        'SECURITY_NAME_ABBR': '股票简称',
        'NOTICE_DATE': '公告日期',
        'ISSUE_NUM': '发行数量',
        'TOTAL_RAISE_FUNDS': '募集资金总额',
        'ISSUE_PRICE': '发行价格',
        'EQUITY_RECORD_DATE': '股权登记日',
        'EX_DIVIDEND_DATEE': '除权除息日',
        'EVENT_EXPLAIN': '配股方案'
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            if result is None:
                print("返回数据为空")
                return pd.DataFrame()
            result_data = result.get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 优先股明细(code: str, page_size: int = 100) -> pd.DataFrame:
    """
    获取东方财富网指定股票的优先股明细信息。

    参数:
        code (str): 股票代码（如 '000001'）
        page_size (int): 返回条数，默认100

    返回:
        pd.DataFrame: 优先股明细数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_DIVIDEND_PRESHARES",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": -1,
        "sortColumns": "START_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        'SECUCODE': '证券代码',
        'SECURITY_CODE': '股票代码',
        'SECURITY_NAME_ABBR': '股票简称',
        'CORRE_SECUCODE': '相关证券代码',
        'CORRE_SECURITY_CODE': '相关股票代码',
        'CORRE_SECURITY_NAME': '相关股票简称',
        'START_DATE': '发行起始日',
        'TRANSFER_DATE': '开始转让日',
        'ACTUAL_ISSUE_NUM': '实际发行数量',
        'ACTUAL_RAISE_FUNDS': '实际募集资金',
        'ISSUE_PRICE': '发行价格',
        'COUPON_DIVIDEND_RATE': '票面利率',
        'PURPOSE': '募集资金用途'
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            if result is None:
                print("返回数据为空")
                return pd.DataFrame()
            result_data = result.get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 经营描述(code: str, page_size: int = 100) -> pd.DataFrame:
    """
    获取东方财富网指定股票的经营描述（经营分析/业务综述）。

    参数:
        code (str): 股票代码（如 '000001'）
        page_size (int): 返回条数，默认1

    返回:
        pd.DataFrame: 经营描述数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_OP_BUSINESSANALYSIS",
        "columns": (
            "SECUCODE,SECURITY_CODE,REPORT_DATE,BUSINESS_REVIEW,"
                    "REPORT_NAME,FUTURE_EXPECT"
        ),
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": "",
        "sortColumns": "",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        "SECUCODE": "证券代码",
        "SECURITY_CODE": "股票代码",
        "REPORT_DATE": "报告期",
        "BUSINESS_REVIEW": "经营描述",
        "FUTURE_EXPECT": "未来展望",
        "REPORT_NAME": "报告期名称"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 营收构成(code: str, report_date: str = None, page_size: int = 200) -> pd.DataFrame:
    """
    获取东方财富网指定股票的营收构成（主营业务构成）信息。

    参数:
        code (str): 股票代码（如 '000001'）
        report_date (str): 报告期（如 '2024-12-31'）
        page_size (int): 返回条数，默认200

    返回:
        pd.DataFrame: 营收构成数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    if report_date is None:
        filter_str = f'(SECUCODE="{code}")'
    else:
        # 构造 filter 字符串
        report_dates_str = ",".join([f"'{d}'" for d in report_date])
        filter_str = f'(SECUCODE="{code}")(REPORT_DATE in ({report_dates_str}))'

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_FN_MAINOP",
        "columns": (
            "SECUCODE,SECURITY_CODE,REPORT_DATE,MAINOP_TYPE,"
            "ITEM_NAME,MAIN_BUSINESS_INCOME,MBI_RATIO,MAIN_BUSINESS_COST,"
            "MBC_RATIO,MAIN_BUSINESS_RPOFIT,MBR_RATIO,GROSS_RPOFIT_RATIO,RANK"
            ),

        "quoteColumns": "",
        "filter": filter_str,
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": "1,1",
        "sortColumns": "MAINOP_TYPE,RANK",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        "SECUCODE": "证券代码",
        "SECURITY_CODE": "股票代码",
        "REPORT_DATE": "报告期",
        "MAINOP_TYPE": "构成类型",
        "ITEM_NAME": "项目名称",
        "MAIN_BUSINESS_INCOME": "主营业务收入",
        "MBI_RATIO": "主营业务收入占比",
        "MAIN_BUSINESS_COST": "主营业务成本",
        "MBC_RATIO": "主营业务成本占比",
        "MAIN_BUSINESS_RPOFIT": "主营业务利润",
        "MBR_RATIO": "主营业务利润占比",
        "GROSS_RPOFIT_RATIO": "毛利率",
        "RANK": "排序"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 股东人数(code: str, page_size: int = 12) -> pd.DataFrame:
    """
    获取东方财富网指定股票的股东人数信息。

    参数:
        code (str): 股票代码（如 '000001'）
        page_size (int): 返回条数，默认8

    返回:
        pd.DataFrame: 股东人数数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_EH_HOLDERNUM",
        #换不同的数据列
        "columns": ("SECUCODE,SECURITY_CODE,END_DATE,HOLDER_TOTAL_NUM,"
                "TOTAL_NUM_RATIO,AVG_FREE_SHARES,AVG_FREESHARES_RATIO,HOLD_FOCUS,"
            "PRICE,AVG_HOLD_AMT,HOLD_RATIO_TOTAL,FREEHOLD_RATIO_TOTAL"
            ),
        #"columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": -1,
        "sortColumns": "END_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        "SECUCODE": "证券代码",
        "SECURITY_CODE": "股票代码",
        "END_DATE": "截止日期",
        "HOLDER_TOTAL_NUM": "股东总人数",
        "TOTAL_NUM_RATIO": "股东人数变动比例",
        "AVG_FREE_SHARES": "户均流通股",
        "AVG_FREESHARES_RATIO": "户均流通股变动比例",
        "HOLD_FOCUS": "持股集中度",
        "PRICE": "期末收盘价",
        "AVG_HOLD_AMT": "户均持股市值",
        "HOLD_RATIO_TOTAL": "持股总比例",
        "FREEHOLD_RATIO_TOTAL": "流通持股总比例"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return

def 实控人(code: str, page_size: int = 10) -> pd.DataFrame:
    """
    获取东方财富网指定股票的实际控制人信息。

    参数:
        code (str): 股票代码（如 '601012'）
        page_size (int): 返回条数，默认10

    返回:
        pd.DataFrame: 实际控制人数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_EH_RELATION",
        "columns": "SECUCODE,SECURITY_CODE,HOLDER_NAME,HOLD_RATIO",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")(RELATED_RELATION="实际控制人")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": "",
        "sortColumns": "",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        "SECUCODE": "证券代码",
        "SECURITY_CODE": "股票代码",
        "HOLDER_NAME": "实际控制人名称",
        "HOLD_RATIO": "持股比例"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            if result is None:
                print("返回数据为空")
                return pd.DataFrame()
            result_data = result.get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 十大股东持股变动(code: str, page_size: int = 100) -> pd.DataFrame:
    """
    获取东方财富网指定股票的十大股东持股变动信息。

    参数:
        code (str): 股票代码（如 '000333'）
        page_size (int): 返回条数，默认100

    返回:
        pd.DataFrame: 十大股东持股变动数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_SHAREHOLDER_CHANGE",
        "columns": "END_DATE,HOLDER_RANK,HOLDER_NAME,SHARES_TYPE,HOLD_NUM,HOLD_NUM_RATIO,HOLD_CHANGE,CHANGE_RATIO,CHANGE_REASON",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": "-1,1",
        "sortColumns": "END_DATE,HOLDER_RANK",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        "END_DATE": "截止日期",
        "HOLDER_RANK": "股东排名",
        "HOLDER_NAME": "股东名称",
        "SHARES_TYPE": "股份类型",
        "HOLD_NUM": "持股数量",
        "HOLD_NUM_RATIO": "持股比例",
        "HOLD_CHANGE": "持股变动",
        "CHANGE_RATIO": "变动比例",
        "CHANGE_REASON": "变动原因"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            if result is None:
                print("返回数据为空")
                return pd.DataFrame()
            result_data = result.get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")

def 限售股解禁(code: str, page_size: int = 200) -> pd.DataFrame:
    """
    获取东方财富网指定股票的限售股解禁信息。

    参数:
        code (str): 股票代码（如 '000333'）
        page_size (int): 返回条数，默认200

    返回:
        pd.DataFrame: 限售股解禁数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPTA_APP_LIFTFUTURE",
        "columns": "SECUCODE,SECURITY_CODE,LIFT_DATE,LIFT_NUM,TOTAL_SHARES_RATIO,UNLIMITED_A_SHARES_RATIO,LIFT_TYPE",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": 1,
        "sortColumns": "LIFT_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        "SECUCODE": "证券代码",
        "SECURITY_CODE": "股票代码",
        "LIFT_DATE": "解禁日期",
        "LIFT_NUM": "解禁数量",
        "TOTAL_SHARES_RATIO": "占总股本比例",
        "UNLIMITED_A_SHARES_RATIO": "占流通A股比例",
        "LIFT_TYPE": "解禁类型"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            if result is None:
                print("返回数据为空")
                return None
            result_data = result.get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return

def 十大流通股东(code: str, end_date: str = None) -> pd.DataFrame:
    """
    获取东方财富网指定股票的十大流通股东信息。

    参数:
        code (str): 股票代码（如 '000333'）
        end_date (str): 截止日期（如 '2025-05-23'），可选
        page_size (int): 返回条数，默认100

    返回:
        pd.DataFrame: 十大流通股东数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    # 构造 filter 字符串
    if end_date:
        filter_str = f'(SECUCODE="{code}")(END_DATE=\'{end_date}\')'
    else:
        filter_str = f'(SECUCODE="{code}")'

    params = {
        "reportName": "RPT_F10_EH_FREEHOLDERS",
        "columns": "SECUCODE,SECURITY_CODE,END_DATE,HOLDER_RANK,HOLDER_NEW,HOLDER_NAME,HOLDER_TYPE,SHARES_TYPE,HOLD_NUM,FREE_HOLDNUM_RATIO,HOLD_NUM_CHANGE,CHANGE_RATIO",
        "quoteColumns": "",
        "filter": filter_str,
        "pageNumber": 1,
        "pageSize": "",
        "sortTypes": 1,
        "sortColumns": "HOLDER_RANK",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        "SECUCODE": "证券代码",
        "SECURITY_CODE": "股票代码",
        "END_DATE": "截止日期",
        "HOLDER_RANK": "股东排名",
        "HOLDER_NEW": "是否新进",
        "HOLDER_NAME": "股东名称",
        "HOLDER_TYPE": "股东类型",
        "SHARES_TYPE": "股份类型",
        "HOLD_NUM": "持股数量",
        "FREE_HOLDNUM_RATIO": "流通股占比",
        "HOLD_NUM_CHANGE": "持股变动",
        "CHANGE_RATIO": "变动比例"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            if result is None:
                print("返回数据为空")
                return pd.DataFrame()
            result_data = result.get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return

def 十大股东(code: str, end_date: str = None) -> pd.DataFrame:
    """
    获取东方财富网指定股票的十大股东信息。

    参数:
        code (str): 股票代码（如 '000333'）
        end_date (str): 截止日期（如 '2025-05-23'），可选

    返回:
        pd.DataFrame: 十大股东数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "no-cache",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "pragma": "no-cache",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    # 构造 filter 字符串
    if end_date:
        filter_str = f'(SECUCODE="{code}")(END_DATE=\'{end_date}\')'
    else:
        filter_str = f'(SECUCODE="{code}")'

    params = {
        "reportName": "RPT_F10_EH_HOLDERS",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": filter_str,
        "pageNumber": 1,
        "pageSize": "",
        "sortTypes": 1,
        "sortColumns": "HOLDER_RANK",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        "SECUCODE": "证券代码",
        "SECURITY_CODE": "股票代码",
        "END_DATE": "截止日期",
        "HOLDER_RANK": "股东排名",
        "HOLDER_NEW": "是否新进",
        "HOLDER_NAME": "股东名称",
        "HOLDER_TYPE": "股东类型",
        "SHARES_TYPE": "股份类型",
        "HOLD_NUM": "持股数量",
        "HOLD_NUM_RATIO": "持股比例",
        "HOLD_NUM_CHANGE": "持股变动",
        "CHANGE_RATIO": "变动比例"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            if result is None:
                print("返回数据为空")
                return pd.DataFrame()
            result_data = result.get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 实时行情(choice = '9'):
    """
    获取东方财富网实时行情数据并返回DataFrame
    参数:
        choice: str 选择市场
    
    返回:
        pandas.DataFrame: 实时行情数据
    """
    market_map = {
        '沪深京A股':'m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23,m:0+t:81+s:2048',
        '上证A股':'m:1+t:2,m:1+t:23',
        '深证A股':'m:0+t:6,m:0+t:80',
        '北证A股':'m:0+t:81+s:2048',
        '新股':'m:0+f:8,m:1+f:8',
        '创业板':'m:0+t:80',
        '科创板':'m:1+t:23',
        '风险警示股':'m:0+f:4,m:1+f:4',
        '沪深300':'b:bk0500+f:!50'
    }
    if choice == '1':
        market = market_map['沪深京A股']
        pages = 287
    elif choice == '2':
        market = market_map['上证A股']
        pages = 121
    elif choice == '3':
        market = market_map['深证A股']
        pages = 153
    elif choice == '4':
        market = market_map['北证A股']
        pages = 14
    elif choice == '5':
        market = market_map['新股']
        pages = 5
    elif choice == '6':
        market = market_map['创业板']
        pages = 71
    elif choice == '7':
        market = market_map['科创板']
        pages = 30
    elif choice == '8':
        market = market_map['风险警示股']
        pages = 9
    elif choice == '9':
        market = market_map['沪深300']
        pages = 15
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    headers = {
        "Accept": "*/*",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "Host": "push2.eastmoney.com",
        "Referer": "https://emweb.securities.eastmoney.com/",
        "Sec-Ch-Ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    }

    temp = []

    for page in range(1, pages + 1):
        params = {
            'np': '1',
            'fltt': '1',
            'invt': '2',
            'fs': market,
            'fields': 'f12,f14,f2,f4,f3,f5,f6,f7,f15,f18,f16,f17,f10,f8,f9,f23',
            'fid': 'f3',
            'pn': page,#页码
            'pz': '20',
            'po': '1',
            'dect': '1',
            'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
            'wbp2u': '|0|0|0|web',
            '_': '1753255656969'
        }
        try:
            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            json_data = response.json()
            
            # 提取数据
            data = json_data.get("data", {}).get("diff", [])
            if not data:
                print("返回数据为空")
                return pd.DataFrame()
            
            # 创建DataFrame
            df = pd.DataFrame(data)
            
            # 字段映射（中英文对照）
            colmap = {
                'f12': '代码',
                'f13': '市场',
                'f14': '名称',
                'f1': '代码类型',
                'f2': '最新价',
                'f4': '涨跌额',
                'f3': '涨跌幅(%)',
                'f152': '昨日收盘价',
                'f5': '成交量(手)',
                'f6': '成交额',
                'f7': '振幅(%)',
                'f15': '最高价',
                'f18': '昨收盘价',
                'f16': '最低价',
                'f17': '今开盘价',
                'f10': '量比',
                'f8': '换手率(%)',
                'f9': '市盈率(动态)',
                'f23': '市净率'
            }
            
            # 重命名列
            df.rename(columns=colmap, inplace=True)
            
            # 选择需要的列（如果存在）
            needed_columns = [col for col in colmap.values() if col in df.columns]
            df = df[needed_columns]
            #需要处理的列
            coldiv = [
                '涨跌幅(%)','最新价','涨跌额','振幅(%)',
                '昨收盘价','今开盘价','最低价','最高价',
                '市盈率(动态)','市净率','换手率(%)','量比'
                ]
            df[coldiv] = df[coldiv].apply(lambda col: pd.to_numeric(col, errors='coerce') / 100).round(2)
            temp.append(df)
            print('已经获得第{}页数据...'.format(page))
            # 等待一个介于0.3到2秒之间的随机时间
            delay = random.uniform(0.2, 2)  
            time.sleep(delay)
        
        except requests.RequestException as e:
            print(f"请求失败：{e}")
            return pd.DataFrame()
        except Exception as e:
            print(f"发生异常：{e}")
            return pd.DataFrame()
    result = pd.concat(temp)
    return result

def 估值(code: str, indicator_type: int = 2, date_type: int = 4, page_size: int = 200) -> pd.DataFrame:
    """
    获取东方财富网指定股票的估值数据（如市盈率,市净率,市销率,市现率等）。
    这个函数的作用最多用来制图，因为得不到每个交易日的数据。
    参数:
        code (str): 股票代码（如 '600895'）
        indicator_type (int): 指标类型，默认1
        1: 市盈率
        2: 市净率
        3: 市销率
        4: 市现率
        date_type (int): 日期类型，默认4
        1.1年内
        2.3年内
        3.5年内
        4.10年内
        page_size (int): 返回条数，默认200

    返回:
        pd.DataFrame: 估值数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
    if indicator_type == 1:
        typeg = "pe"
    elif indicator_type == 2:
        typeg = "pb"
    elif indicator_type == 3:
        typeg  = "ps"
    elif indicator_type == 4:
        typeg = "pcf"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_CUSTOM_DMSK_TREND",
        "columns": "ALL",
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")(INDICATORTYPE={indicator_type})(DATETYPE={date_type})',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": 1,
        "sortColumns": "TRADE_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                # 字段映射（可根据实际返回字段补充/调整）
                colmap = {
                    "SECUCODE": "证券代码",
                    "SECURITY_CODE": "股票代码",
                    "SECURITY_NAME_ABBR": "股票简称",
                    "TRADE_DATE": "交易日期",
                    "INDICATORTYPE": "指标类型",
                    "INDICATOR_VALUE": typeg,
                }
                df.rename(columns=colmap, inplace=True)
                df = df.drop(columns=['指标类型'])
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

def 股本变动(code: str, page_size: int = 500) -> pd.DataFrame:
    """
    获取东方财富网指定股票的股本变动明细信息。

    参数:
        code (str): 股票代码（如 '300059'）
        page_size (int): 返回条数，默认500,数字设置大一些可以获得全部

    返回:
        pd.DataFrame: 股本变动明细数据，失败返回空DataFrame
    """
    code = encode(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "connection": "keep-alive",
        "host": "datacenter.eastmoney.com",
        "origin": "https://emweb.securities.eastmoney.com",
        "referer": "https://emweb.securities.eastmoney.com/",
        "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    }

    params = {
        "reportName": "RPT_F10_EH_EQUITY",
        "columns": (
            "SECUCODE,SECURITY_CODE,END_DATE,TOTAL_SHARES,LIMITED_SHARES,"
        "LIMITED_OTHARS,LIMITED_DOMESTIC_NATURAL,LIMITED_STATE_LEGAL,LIMITED_OVERSEAS_NOSTATE,"
        "LIMITED_OVERSEAS_NATURAL,UNLIMITED_SHARES,LISTED_A_SHARES,B_FREE_SHARE,H_FREE_SHARE,"
        "FREE_SHARES,LIMITED_A_SHARES,NON_FREE_SHARES,LIMITED_B_SHARES,OTHER_FREE_SHARES,"
        "LIMITED_STATE_SHARES,LIMITED_DOMESTIC_NOSTATE,LOCK_SHARES,LIMITED_FOREIGN_SHARES,"
        "LIMITED_H_SHARES,SPONSOR_SHARES,STATE_SPONSOR_SHARES,SPONSOR_SOCIAL_SHARES,RAISE_SHARES,"
        "RAISE_STATE_SHARES,RAISE_DOMESTIC_SHARES,RAISE_OVERSEAS_SHARES,CHANGE_REASON",
        ),
        "quoteColumns": "",
        "filter": f'(SECUCODE="{code}")',
        "pageNumber": 1,
        "pageSize": page_size,
        "sortTypes": -1,
        "sortColumns": "END_DATE",
        "source": "HSF10",
        "client": "PC",
        "v": str(int(time.time() * 1000))
    }

    colmap = {
        "SECUCODE": "证券代码",
        "SECURITY_CODE": "股票代码",
        "END_DATE": "日期",
        "TOTAL_SHARES": "总股本",
        "LIMITED_SHARES": "受限股份",
        "LIMITED_OTHARS": "其他受限股份",
        "LIMITED_DOMESTIC_NATURAL": "境内自然人受限股份",
        "LIMITED_STATE_LEGAL": "国家及国有法人受限股份",
        "LIMITED_OVERSEAS_NOSTATE": "境外非国有法人受限股份",
        "LIMITED_OVERSEAS_NATURAL": "境外自然人受限股份",
        "UNLIMITED_SHARES": "无限售流通股份",
        "LISTED_A_SHARES": "A股流通股份",
        "B_FREE_SHARE": "B股流通股份",
        "H_FREE_SHARE": "H股流通股份",
        "FREE_SHARES": "流通股份",
        "LIMITED_A_SHARES": "A股受限股份",
        "NON_FREE_SHARES": "非流通股份",
        "LIMITED_B_SHARES": "B股受限股份",
        "OTHER_FREE_SHARES": "其他流通股份",
        "LIMITED_STATE_SHARES": "国家股受限股份",
        "LIMITED_DOMESTIC_NOSTATE": "境内非国有法人受限股份",
        "LOCK_SHARES": "锁定股份",
        "LIMITED_FOREIGN_SHARES": "境外法人受限股份",
        "LIMITED_H_SHARES": "H股受限股份",
        "SPONSOR_SHARES": "发起人股份",
        "STATE_SPONSOR_SHARES": "国家发起人股份",
        "SPONSOR_SOCIAL_SHARES": "社会法人发起人股份",
        "RAISE_SHARES": "募集法人股份",
        "RAISE_STATE_SHARES": "国家募集法人股份",
        "RAISE_DOMESTIC_SHARES": "境内募集法人股份",
        "RAISE_OVERSEAS_SHARES": "境外募集法人股份",
        "CHANGE_REASON": "变动原因"
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            result_data = data.get("result", {}).get("data", [])
            if result_data:
                df = pd.DataFrame(result_data)
                df.rename(columns=colmap, inplace=True)
                return df
            else:
                print("返回数据为空")
                return pd.DataFrame()
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"发生异常: {e}")
        return pd.DataFrame()

# if __name__ == "__main__":
#     code = '000333'  # 示例股票代码
#     # df = 分红明细(code)
#     df = 日K线(code,指数=False)
#     # df = 股本变动(code)
#     # df = 实时行情()
#     # df = df[['实施方案简介','报告期']]
#     print(df.columns)

# 可选择测试函数
if __name__ == "__main__":
    import sys
    import inspect

    # 获取当前模块中所有函数，排除前两个
    funcs = [
        (name, obj)
        for i, (name, obj) in enumerate(inspect.getmembers(sys.modules[__name__], inspect.isfunction))
        if i >= 2 and obj.__module__ == __name__
    ]

    print("请选择要调用的函数：")
    for idx, (name, _) in enumerate(funcs):
        print(f"{idx}: {name}")

    try:
        func_idx = int(input("输入函数编号: "))
        code = input("请输入股票代码: ").strip()
        func = funcs[func_idx][1]
        # 判断函数参数数量
        params = inspect.signature(func).parameters
        if len(params) == 1:
            df = func(code)
        else:
            # 只传code和默认参数
            df = func(code)
        print(df.head())
    except Exception as e:
        print(f"发生错误: {e}")