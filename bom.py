import sqlite3
import pandas as pd
from dzsc import lcsc_self,hqsc_self,lcsc_order, hqsc_order,hqsc_sql_get,cis_self
import os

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
#yageo 命名规则
def val_to_RKM(resistance):
    # 获取输入字符串的最后一位字符（不区分大小写）
    last_char = resistance[-1].upper()
    
    # 判断最后一位是否为 'K' 或 'M'
    if last_char in ['K', 'M']:
        # 检查剩余字符中是否有 '.'
        if '.' in resistance[:-1]:
            # 用最后一位字符替换 '.'
            return resistance[:-1].replace('.', last_char)
        else:
            # 直接输出原来的字符串
            return resistance
    else:
        # 最后一位不是 'K' 或 'M'
        if '.' in resistance:
            # 用 'R' 替换 '.'
            return resistance.replace('.', 'R')
        else:
            # 在原字符串后加上 'R'
            return resistance + 'R'

def str_to_val(val):
    # 获取输入字符串的最后1个字符（不区分大小写）
    last_two_chars = val[-2:].upper()
    last_one_chars = val[-1:].upper()
    char_len = 0
    val_times = 1
    value = 0
    if last_one_chars in ['K', 'M', 'P','N','U']:
        char_len=1
        if last_one_chars in ['K','N']:
            val_times=1000
        elif last_one_chars in ['M','U']:
            val_times=1000000
        elif last_one_chars in ['P']:
            val_times=1
    if last_two_chars in ['PF', 'NF','UF', 'NH', 'UH']:
        char_len=2
        if last_two_chars in ['NF']:
            val_times=1000
        elif last_two_chars in ['UF']:
            val_times=1000000
        elif last_two_chars in ['PF','UH']:
            val_times=1
        elif last_two_chars in ['NH']:
            val_times=0.001

    # 如果有单位字符，提取前面的数字部分*单位字符对应的倍数
    if  char_len:
        value = float(val[:-char_len]) * val_times
    else:
        value = float(val) * val_times
    # 根据值的大小进行不同的处理
    return value
def val_to_3bit(str_val):
    value=str_to_val(str_val)
    if value < 1:
        print("val_to_e24: less than 1 value not allowed")
        return value
    try:
        if value < 10:
            # 小于10时，保留一位小数并用'R'替换小数点
            return f"{value:.1f}".replace('.', 'R')
        elif value < 100:
            str_value = str(int(value))
            return str_value[:2] + 'R'
        else:
            str_value = str(int(value))
            return str_value[:2] + str(len(str_value) - 2)
    except ValueError:
        print("val_to_3bit: Invalid input")
        return value
def val_to_4bit(str_val):
    value=str_to_val(str_val)
    try:
        if value < 10:
            # 小于10时，保留2位小数并用'R'替换小数点
            return f"{value:.2f}".replace('.', 'R')
        elif value < 100:
            # 小于100时，保留1位小数并用'R'替换小数点
            return f"{value:.1f}".replace('.', 'R')
        else:
            str_value = str(int(value))
            return str_value[:3] + str(len(str_value) - 3)
    except ValueError:
        print("val_to_4bit: Invalid input")
        return value

def bom_Footprint(df):
    # 定义需要匹配的 BOM_Footprint 封装尺寸
    smd_footprints = ['0201', '0402', '0603', '0805', '0806', '1008', '1206', '1210', '1812', '2010', '2512',
                      '1005', '1608', '2012', '2016', '2520', '3216', '3225', '4832', '5025', '6432']
    #cis_self, lcsc_self, hqsc_self,lcsc_order, hqsc_order, hqsc_sql_get
    def dzsc_to_df(row_index,dzsc_df,df):
        #把dzsc_df第一行数据 按照对应映射到df中  类目---PartType 型号---ManufacturerPN 描述---Description 品牌---Manufacturer 价格---Price 来源---Distributor 编号---DistributorPN
        if isinstance(dzsc_df, pd.DataFrame) and not dzsc_df.empty:
            df.at[row_index, 'PartType'] = dzsc_df.iloc[0]['类目']
            df.at[row_index, 'ManufacturerPN'] = dzsc_df.iloc[0]['型号']
            df.at[row_index, 'Description'] = dzsc_df.iloc[0]['描述']
            df.at[row_index, 'Manufacturer'] = dzsc_df.iloc[0]['品牌']
            df.at[row_index, 'Price'] = dzsc_df.iloc[0]['价格']
            df.at[row_index, 'Distributor'] = dzsc_df.iloc[0]['来源']
            df.at[row_index, 'DistributorPN'] = dzsc_df.iloc[0]['编号'] 
            
    for row_index, row in df.iterrows():
        # 检查Value是否符合电容或电阻的格式
        is_capacitor = False
        is_resistor = False
        is_inductor = False
        is_bean = False
        PartType=None
        cap_val=None
        cap_tol=None
        cap_dielectric=None  
        auto_process = False

        
        if row['Value'] and isinstance(row['Value'], str):
            value = row['Value'].strip().upper()
            # 检查电容格式：以'PF', 'NF', 'UF', 'U', 'P'结尾
            if any(value.endswith(suffix) for suffix in ['PF', 'NF', 'UF', 'U', 'P']):
                base_value = value[:-2] if value.endswith('PF') or value.endswith('NF') or value.endswith('UF') else value[:-1]
                # 检查剩余字符是否为数字或点
                if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                    is_capacitor = True
                    PartType='电容'
            
            # 检查电阻格式：以'K', 'M', 'R'结尾或整个单元格只含数字和'.'
            if any(value.endswith(suffix) for suffix in ['K', 'M', 'R']):
                base_value = value[:-1]
                # 检查剩余字符是否为数字或点
                if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                    is_resistor = True
                    PartType='电阻'
            elif any(value.endswith(suffix) for suffix in ['UH', 'NH','MH']):
                base_value = value[:-2]
                # 检查剩余字符是否为数字或点
                if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                    is_inductor = True 
                    PartType='电感'
            elif any(value.endswith(suffix) for suffix in ['Ω']):
                base_value = value[:-1]
                # 检查剩余字符是否为数字或点
                if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                    is_bean = True 
                    PartType='磁珠'       
            elif value.replace('.', '', 1).isdigit():
                # 检查整个单元格是否只含数字和'.'
                is_resistor = True
                PartType='电阻'

        auto_smd_print = is_capacitor or is_resistor or is_bean or is_inductor
        if row['PCB Footprint'] is not None:  # 检查row.iloc[0]是否为None
            # 查找匹配的封装尺寸
            for size in smd_footprints:
                auto_process = False
                if size in str(row['PCB Footprint']).upper():
                    if auto_smd_print:#电容、电阻、磁珠  自动匹配BOM 封装
                        df.at[row_index, 'BOM_Footprint'] = size#匹配到封装尺寸到BOM_Footprint列
                    if is_capacitor  and size: 
                        cap_val=str_to_val(row['Value'])
                        #Dielectric: # 0<val<1000:为C0G # 1000<val<=100000:为X7R # val>100000:为X5R 
                        # tolerance: # val<10:为'' # val>=10,val<1000:为5% # val>=1000,val<1000000:为10% # val>1000000:为20%
                        if cap_val<10:
                            cap_tol = ''
                        elif cap_val>=10 and cap_val<1000:
                            cap_tol = '5%'
                        elif cap_val>=1000 and cap_val<1000000:
                            cap_tol = '10%'
                        elif cap_val>=1000000:
                            cap_tol = '20%' 
                        if cap_val<1000:
                            cap_dielectric = 'C0G'
                        elif cap_val>=1000 and cap_val<=100000: 
                            cap_dielectric = 'X7R'
                        elif cap_val>100000: 
                            cap_dielectric = 'X5R' 
                        df.at[row_index, 'BOM_Footprint'] +=' '+cap_dielectric#在BOM_Footprint列后面添加电容的 Dielectric
                        df.at[row_index, 'Tolerance'] =  cap_tol
                        keyword = f"{df.at[row_index, 'Value'] or ''} {df.at[row_index, 'BOM_Footprint'] or ''} {df.at[row_index, 'Tolerance'] or ''} {df.at[row_index, 'Voltage'] or ''} {PartType}".strip()
                    if is_resistor  and size: 
                        if row['Tolerance'] is None or (isinstance(row['Tolerance'], str) and row['Tolerance'].strip().upper()==''):
                            df.at[row_index, 'Tolerance'] = '5%'#如果电阻的Tolerance为空，默认5%
                    # if is_inductor  and size: 
                    #     if row['Tolerance'] is None or (isinstance(row['Tolerance'], str) and row['Tolerance'].strip().upper()==''):
                    #         df.at[row_index, 'Tolerance'] = '20%'#如果电感的Tolerance为空，默认20%

                    if auto_smd_print and not is_capacitor: 
                        keyword = f"{df.at[row_index, 'Value'] or ''} {df.at[row_index, 'BOM_Footprint'] or ''} {df.at[row_index, 'Tolerance'] or ''} {PartType}".strip()
                    if auto_smd_print:    
                        print(keyword)
                        dzsc_df=lcsc_self(keyword)
                        if dzsc_df is not None and not dzsc_df.empty:
                            dzsc_to_df(row_index,dzsc_df,df)
                        auto_process = True
                        break
            if not auto_process:
                keyword = f"{df.at[row_index, 'Value'] or ''} {df.at[row_index, 'BOM_Footprint'] or ''}".strip()
                print(keyword)
                dzsc_df=cis_self(keyword, CIS_PATH) 
                if dzsc_df is not None and not dzsc_df.empty:
                    dzsc_to_df(row_index,dzsc_df,df)
                # break    
    # print(df) break
    return df

#cis_path = 'D:/Hugo/code/py/bom/cis.db'
CIS_PATH = 'cis.xlsx'
# 新增全局变量
DF_ORDER = ['Item Number', 'Part Reference', 'PCB Footprint', 'BOM_Footprint', 'Value', 'Tolerance', 'Voltage', 'Quantity']

def read_bom_file():
    """读取bom.bom文件到DataFrame"""
    if os.path.exists('bom.bom'):
        try:
            # 读取文件时指定所有列作为字符串类型
            df = pd.read_csv('bom.bom', sep='\t', encoding='utf-8', dtype=str)
        except UnicodeDecodeError:
            try:
                df = pd.read_csv('bom.bom', sep='\t', encoding='gb2312', dtype=str)
            except UnicodeDecodeError:
                df = pd.read_csv('bom.bom', sep='\t', encoding='latin1', dtype=str)
        print(f'读取bom.bom文件成功，行数: {len(df)}')
        #Nan值用空字符串替换
        df = df.fillna('')
        #所有列以的格式需要统一为文本方式
        df = df.applymap(lambda x: str(x))
        # 重新排列列顺序并保留原始数据中的所有列
        cols = DF_ORDER + [col for col in df.columns if col not in DF_ORDER]
        # 只保留存在的列
        cols = [col for col in cols if col in df.columns]
        return df[cols]
    else:
        print("bom.bom文件不存在")
        return pd.DataFrame(columns=DF_ORDER)

#main函数   
if __name__ == "__main__":
    # 数据库文件路径
    df = read_bom_file()
    # print(df)
    # # 检查并添加缺失的列
    required_columns = ['Part Reference','PCB Footprint', 'Value', 'BOM_Footprint',
                       'Tolerance', 'Voltage', 'Quantity',
                        'PartType', 'Description', 'ManufacturerPN', 'Manufacturer', 
                       'DistributorPN', 'Distributor', 'Price']
    for col in required_columns:
        if col not in df.columns:
            df[col] = None

    nc_lines=nc_lines_find(df)
    # print(f'Total NC lines:{len(df[nc_lines])}')
    # print(f'Total BOM lines:{len(df[~nc_lines])}')
    df_nc = df[nc_lines]
    df_bom = df[~nc_lines]
    df_bom = bom_Footprint(df_bom)

    # print(df_bom['BOM_Footprint'])
    # 将合并后的数据写回数据库
    df_to_sqlite(df_bom, 'bom1.db')

