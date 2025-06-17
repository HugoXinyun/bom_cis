import sqlite3
import pandas as pd
import re
from dzsc import lcsc_self,hqsc_self,lcsc_order, hqsc_order,hqsc_sql_get
def sqlite_to_df(db_path):
    """
    从SQLite数据库中执行查询并返回DataFrame。
    :param db_path: 数据库文件路径
    """
    # 连接SQLite数据库
    conn = sqlite3.connect(db_path)
    #将SQL查询结果转换为DataFrame
    query = "SELECT * FROM bom"
    df = pd.read_sql_query(query, conn)
    # 关闭数据库连接
    conn.close()
    return df  # 添加返回DataFrame的代码
def df_to_sqlite(df, db_path):
    """
    将DataFrame写入SQLite数据库。
    :param df: 要写入的DataFrame
    :param db_path: 数据库文件路径
    """
    # 连接SQLite数据库
    conn = sqlite3.connect(db_path)
    # 将DataFrame写入数据库
    df.to_sql('bom', conn, if_exists='replace', index=False)
    # 提交更改并关闭连接
    conn.commit()
    conn.close()
def nc_lines_find(df):    
    #Value以NC/ NC- NC_ 开头 
    startswith_nc=df['Value'].str.upper().str.startswith(('NC/', 'NC-', 'NC_'), na=False)
    #Value以/NC -NC _NC 结尾的行
    endswith_nc=df['Value'].str.upper().str.endswith(('/NC', '-NC', '_NC'), na=False)
    #Value以整个Value为NC的行
    exact_nc = df['Value'].str.upper() == 'NC'
    nc_mask=startswith_nc | endswith_nc | exact_nc
    return nc_mask
def bom_Footprint(df):
    # 定义需要匹配的 BOM_Footprint 封装尺寸
    # smd_footprints = ['0201', '0402', '0603', '0805', '1206', '1210', '1812', '2010', '2512',\
    #                         '1005', '1608', '2012', '3216', '3225', '4832', '5025', '6432']
    smd_footprints = ['0201', '0402', '0603', '0805', '0806', '1008', '1206', '1210', '1812', '2010', '2512',\
                            '1005', '1608', '2012', '2016', '2520', '3216', '3225', '4832', '5025', '6432']
    # 遍历每一行数据
    for row_index, row in df.iterrows():  # 使用 iterrows() 获取 Series
        # 检查Value是否符合电容或电阻的格式
        is_capacitor = False
        is_resistor = False
        is_inductor = False
        is_bean = False
        
        if row['Value'] and isinstance(row['Value'], str):
            value = row['Value'].strip().upper()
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

        # 添加空值检查
        footprint_contains_size = False
        found_footprint = None
        if row['PCB Footprint'] is not None:  # 检查row.iloc[0]是否为None
            # 查找匹配的封装尺寸
            for size in smd_footprints:
                if size in str(row['PCB Footprint']).upper():
                    found_footprint = size
                    footprint_contains_size = True
                    break

        # 更新df中的BOM_Footprint字段
        if found_footprint and (is_capacitor or is_resistor or is_inductor or is_bean):
            df.at[row_index, 'BOM_Footprint'] = found_footprint

        mount_type=''
        if footprint_contains_size:
            mount_type = '贴片'
        if is_capacitor  : 
            print(f"匹配到{mount_type}电容: 封装={row['PCB Footprint']}, 值={row['Value']}")
        if is_resistor : 
            print(f"匹配到{mount_type}电阻: 封装={row['PCB Footprint']}, 值={row['Value']}")
        if is_inductor : 
            print(f"匹配到{mount_type}电感: 封装={row['PCB Footprint']}, 值={row['Value']}")
    return df
def lcsc_search(search_str):

    # # 拼接字符串
    # search_str = ' '.join(str(x) for x in row if x is not None)
    # 调用lcsc方法
    print(f"正在搜索：{search_str}")
    result_df_hqchip = lcsc_self(search_str)
    if result_df_hqchip is  None or  result_df_hqchip.empty:
        result_df_hqchip = lcsc_order(search_str)
    # 调用hqsc方法
    result_df_lcsc = hqsc_self(search_str)
    if result_df_lcsc is None or result_df_lcsc.empty:
        result_df_lcsc = hqsc_order(search_str)
    
    # 判断并合并结果
    if result_df_hqchip is not None and not result_df_hqchip.empty:
        if result_df_lcsc is not None and not result_df_lcsc.empty:
            result_df = pd.concat([result_df_hqchip, result_df_lcsc], ignore_index=True)
        else:
            result_df = result_df_hqchip
    elif result_df_lcsc is not None and not result_df_lcsc.empty:
        result_df = result_df_lcsc
    else:
        result_df = None

    # 如果 hqchip_search 和 lcsc_search 都为空，则尝试 hqsc_search_v2
    if result_df is None or result_df.empty:
        print("尝试使用 hqsc_sql_get 进行搜索...")
        result_df = hqsc_sql_get(search_str)

    # 打印返回结果
    if result_df is not None and not result_df.empty:
        print(f"搜索 {search_str} 的结果：")
        print(result_df)
        print("\n------------------------\n")
    else:
        print(f"搜索 {search_str} 没有返回任何结果\n")

#main函数   
if __name__ == "__main__":
# 数据库文件路径
    df=sqlite_to_df('bom.db')
    nc_lines=nc_lines_find(df)
    # print(f'Total NC lines:{len(df[nc_lines])}')
    # print(f'Total BOM lines:{len(df[~nc_lines])}')
    df_nc = df[nc_lines]
    df_bom = df[~nc_lines]
    df_bom = bom_Footprint(df_bom)
    # print(df_bom['BOM_Footprint'])
    # 将合并后的数据写回数据库
    df_to_sqlite(df_bom, 'bom1.db')

