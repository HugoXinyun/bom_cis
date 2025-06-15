import sqlite3
import pandas as pd
import re
from dzsc import lcsc_self,hqsc_self,lcsc_order, hqsc_order,hqsc_sql_get
# 连接SQLite数据库
conn = sqlite3.connect('bom.db')
cur = conn.cursor()

# 查询需要的字段
# 使用双引号包裹列名以处理包含空格的列名
cur.execute("SELECT \"PCB Footprint\", Value, Tolerance, Voltage FROM bom")
rows = cur.fetchall()
# 过滤掉 Value 是 NC 或包含 NC/, /NC, NC-, -NC, NC_, _NC 的行（不区分大小写）
filtered_rows = [row for row in rows if not re.search(r'(\s|^)NC(\s|$)|NC/|/NC|NC-|-NC|NC_|_NC', row[1], re.IGNORECASE)]

# 定义需要匹配的 BOM_Footprint 封装尺寸
smd_footprints = ['0201', '0402', '0603', '0805', '1206', '1210', '1812', '2010', '2512',\
                          '1005', '1608', '2012', '3216', '3225', '4832', '5025', '6432']
ind_footprints = ['0201', '0402', '0603', '0805', '0806', '1008', '1206', '1210', '1812', '2010', '2512',\
                          '1005', '1608', '2012', '2016', '2520', '3216', '3225', '4832', '5025', '6432']
# 遍历每一行数据
for row_index, row in enumerate(filtered_rows):
    # 检查Value是否符合电容或电阻的格式
    is_capacitor = False
    is_resistor = False
    is_inductor = False
    is_bean = False
    
    if row[1] and isinstance(row[1], str):
        value = row[1].strip().upper()
        
        # 检查电容格式：以'PF', 'NF', 'UF', 'U', 'P'结尾
        if any(value.endswith(suffix) for suffix in ['PF', 'NF', 'UF', 'U', 'P']):
            base_value = value[:-2] if value.endswith('PF') or value.endswith('NF') or value.endswith('UF') else value[:-1]
            # 检查剩余字符是否为数字或点
            if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                is_capacitor = True
        
        # 检查电阻格式：以'K', 'M', 'R'结尾或整个单元格只含数字和'.'
        if any(value.endswith(suffix) for suffix in ['K', 'M', 'R']):
            base_value = value[:-1]
            # 检查剩余字符是否为数字或点
            if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                is_resistor = True
        elif any(value.endswith(suffix) for suffix in ['UH', 'NH','MH']):
            base_value = value[:-2]
            # 检查剩余字符是否为数字或点
            if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                is_inductor = True 
        elif any(value.endswith(suffix) for suffix in ['Ω']):
            base_value = value[:-1]
            # 检查剩余字符是否为数字或点
            if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                is_bean = True        
        elif value.replace('.', '', 1).isdigit():
            # 检查整个单元格是否只含数字和'.'
            is_resistor = True

    # 添加空值检查nduc
    footprint_contains_size = False
    if row[0] is not None:  # 检查row[0]是否为None
        footprint_contains_size = any(size in str(row[0]).upper() for size in smd_footprints)
    
    if (is_capacitor or is_resistor or is_inductor) and footprint_contains_size:
        print(f"匹配到贴片 {row_index + 1}: {row}")

    # # 拼接字符串
    # search_str = ' '.join(str(x) for x in row if x is not None)
    # 调用lcsc方法
    # print(f"正在搜索：{search_str}")
    # result_df_hqchip = lcsc_self(search_str)
    # if result_df_hqchip is  None or  result_df_hqchip.empty:
    #     result_df_hqchip = lcsc_order(search_str)
    # # 调用hqsc方法
    # result_df_lcsc = hqsc_self(search_str)
    # if result_df_lcsc is None or result_df_lcsc.empty:
    #     result_df_lcsc = hqsc_order(search_str)
    
    # # 判断并合并结果
    # if result_df_hqchip is not None and not result_df_hqchip.empty:
    #     if result_df_lcsc is not None and not result_df_lcsc.empty:
    #         result_df = pd.concat([result_df_hqchip, result_df_lcsc], ignore_index=True)
    #     else:
    #         result_df = result_df_hqchip
    # elif result_df_lcsc is not None and not result_df_lcsc.empty:
    #     result_df = result_df_lcsc
    # else:
    #     result_df = None

    # # 如果 hqchip_search 和 lcsc_search 都为空，则尝试 hqsc_search_v2
    # if result_df is None or result_df.empty:
    #     print("尝试使用 hqsc_sql_get 进行搜索...")
    #     result_df = hqsc_sql_get(search_str)

    # # 打印返回结果
    # if result_df is not None and not result_df.empty:
    #     print(f"搜索 {search_str} 的结果：")
    #     print(result_df)
    #     print("\n------------------------\n")
    # else:
    #     print(f"搜索 {search_str} 没有返回任何结果\n")

# 关闭数据库连接
conn.close()