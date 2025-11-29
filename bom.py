import pandas as pd
import os
from dzsc import lcsc_self,hqsc_self,lcsc_order, hqsc_order,hqsc_sql_get,cis_self
from cis import DatabaseViewer


    # 定义合规值
valid_voltages = ['4V','6.3V','10V','16V','25V','35V','50V','100V','200V','250V','400V','500V','630V','1KV','2KV']
valid_tolerances = ['','0.01%','0.02%','0.05%','0.1%','0.25%','0.5%','1%','2%','5%','10%','20%','30%']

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
    first_two_chars = val[:2].upper()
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
    if first_two_chars in ['FB']:
        return float(val[2:])
    # 如果有单位字符，提取前面的数字部分*单位字符对应的倍数
    if  char_len:
        value = float(val[:-char_len]) * val_times
    else:
        value = float(val) * val_times
    # 根据值的大小进行不同的处理return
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
            return str_value[:2] + '0'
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
def resister_get_pn_yageo(value, size,tolerance):
    #rating：有 General---RC Industry---AT Automotive---AC
    pn='RC'
    # prefix = {'General': 'RC', 'Industry': 'AT', 'Automotive': 'AC'}.get(rating, '')
    # if prefix:
    #     pn += prefix
    pn+=size
    prefix = {'0.1%': 'B', '0.25%': 'C', '0.5%': 'D', '1%': 'F', '5%': 'J'}.get(tolerance, '')
    if prefix:
        pn += prefix
    pn+='R-07'
    prefix = val_to_RKM(value)
    if prefix:
        pn += prefix
    pn+='L'  
    return pn  
def cap_get_pn_yageo(value, size,tolerance,Voltage,Dielectric=None):
    #rating：有 General---RC Industry---AT Automotive---AC
    pn='CC'
    # prefix = {'General': 'RC', 'Industry': 'AT', 'Automotive': 'AC'}.get(rating, '')
    # if prefix:
    #     pn += prefix
    pn+=size
     # 根据值的大小进行不同的处理
    val=str_to_val(value)
    if val <= 4.7:
        prefix = 'B'
    elif val <= 10 and val > 4.7:
        prefix = 'C'
    else:
        prefix = {'1%': 'F', '5%': 'J', '10%': 'K', '20%': 'M','80%': 'Z'}.get(tolerance, '')
    if prefix:
        pn += prefix
    #
    pn+='R'
    if Dielectric == 'C0G':
        Dielectric = 'NPO'
    pn+=str(Dielectric)
    prefix = {'6.3V': '5', '10V': '6', '16V': '7', '25V': '8', '50V': '9', '100V': '0', '200V': 'A', '250V': 'Y'}.get(Voltage, '')
    if prefix:
        pn += prefix
    prefix={'NPO': 'BN','X7R':'BB','X5R':'BB'}.get(Dielectric, '')
    if prefix:
        pn += prefix
    pn += str(val_to_3bit(value))
    return pn  
def bean_get_pn_fh(value, size):
    pn='CBW'
    prefix = {'0201': '060303', '0402': '100505', '0603': '160808', '0805': '201209', '1206': '321609', '1210': '322513', '1812': '451616', '2010': '453215'}.get(size, '')
    if prefix:
        pn += prefix    
    pn+='U'
    pn+=str(val_to_3bit(value))
    pn+='T'
    return pn
#根据Value的值判断PartType size
def Value_to_PartType(value):
    parttype=None
    value=value.upper()
    # 检查电容格式：以'PF', 'NF', 'UF', 'U', 'P'结尾
    if any(value.endswith(suffix) for suffix in ['PF', 'NF', 'UF', 'U', 'P']):
        base_value = value[:-2] if value.endswith('PF') or value.endswith('NF') or value.endswith('UF') else value[:-1]
        # 检查剩余字符是否为数字或点
        if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
            parttype='电容'
    # 检查电阻格式：以'K', 'M', 'R'结尾或整个单元格只含数字和'.'
    if any(value.endswith(suffix) for suffix in ['K', 'M', 'R']):
        base_value = value[:-1]
        # 检查剩余字符是否为数字或点
        if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
            parttype='电阻'
    elif any(value.endswith(suffix) for suffix in ['UH', 'NH','MH']):
        base_value = value[:-2]
        # 检查剩余字符是否为数字或点
        if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
            parttype='电感'
    #以FB开头的是磁珠
    elif any(value.startswith(suffix) for suffix in ['FB']):
        base_value = value[2:]
        # 检查剩余字符是否为数字或点
        if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
            parttype='磁珠'       
    elif value.replace('.', '', 1).isdigit():
        # 检查整个单元格是否只含数字和'.'
        parttype='电阻'
    return parttype

def check_endwith_str(value,dict):
    #把value转换为字符串和大写
    value=str(value).upper()
    #把dict的所有字符转换为大写
    dict=[str(x).upper() for x in dict]
    for suffix in dict:
        if value.endswith(suffix):
            #提取剩余的字符串
            base_value=value[:-(len(suffix))]
            # 检查剩余字符是否为数字或点
            if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                return True
    return False

def bom_Footprint(df,online):
    # 定义需要匹配的 BOM_Footprint 封装尺寸
    smd_footprints = ['0201', '0402', '0603', '0805', '0806', '1008', '1206', '1210', '1812', '2010', '2512',
                      '1005', '1608', '2012', '2016', '3216', '3225', '4832', '5025', '6432']
    #cis_self, lcsc_self, hqsc_self,lcsc_order, hqsc_order, hqsc_sql_get
    def dzsc_to_df(row_index,dzsc_df,df):
        # 筛选dzsc_df的匹配顺序和筛选
        # 1.如果df中的'型号'能和df.at[row_index, 'Value']完全匹配
        # 2.df.at[row_index, 'Value']有“电容、电阻、磁珠”其中之一的关键字 则判断df中的'描述'能包含df.at[row_index, 'Value'],df.at[row_index, 'Tolerance'],df.at[row_index, 'Voltage'],df.at[row_index, 'BOM_Footprint'] BOM_Footprint需要用空格隔开多个字符串去匹配
        # 3.如果df中的'型号'能包含df.at[row_index, 'Value']

        def safe_str(val):
            return str(val).replace(' ', '').upper() if pd.notnull(val) else ''

        value = safe_str(df.at[row_index, 'Value'])
        tolerance = safe_str(df.at[row_index, 'Tolerance'])
        voltage = safe_str(df.at[row_index, 'Voltage'])
        bom_fp = str(df.at[row_index, 'BOM_Footprint']).upper() if pd.notnull(df.at[row_index, 'BOM_Footprint']) else ''
        fp_list = [fp for fp in bom_fp.split() if fp]
        parttype = str(df.at[row_index, 'PartType']) if pd.notnull(df.at[row_index, 'PartType']) else ''

        def calc_match(row):
            mfrpn = safe_str(row.get('型号', ''))
            desc = safe_str(row.get('描述', ''))
            # 1. 型号完全匹配
            if value and value == mfrpn:
                return 3
            # 2. 电容/电阻/磁珠，描述包含全部关键字段
            if any(x in parttype for x in ['电容', '电阻', '磁珠']):
                conds = [value in desc] if value else []
                if tolerance:
                    conds.append(tolerance in desc)
                if voltage:
                    conds.append(voltage in desc)
                if fp_list:
                    conds.extend([fp in desc for fp in fp_list])
                if conds and all(conds):
                    return 2
            # 3. 型号包含value
            if value and value in mfrpn:
                return 1
            return 0

        dzsc_df = dzsc_df.copy()
        dzsc_df['__match_score__'] = dzsc_df.apply(calc_match, axis=1)
        dzsc_df = dzsc_df.sort_values('__match_score__', ascending=False).drop(columns='__match_score__')

        # 只取匹配度最高的那一行
        #PartType---类目 ManufacturerPN---型号 Description---描述 Manufacturer---品牌 Price---价格 Distributor---来源 DistributorPN---编号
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
        PassiveComp = False
        PartType=None
        cap_val=None
        cap_tol=None
        cap_dielectric=None 
        # 检查Value是否符合电容或电阻的格式
        if row['Value'] and isinstance(row['Value'], str):
            value = row['Value'].strip().upper()
            PartType = Value_to_PartType(value)
            df.at[row_index, 'PartType']= PartType
            if PartType not in [None, '']:
                PassiveComp = True

        if row['PCB Footprint'] is not None:  # 检查row.iloc[0]是否为None
            # 查找匹配的封装尺寸
            for size in smd_footprints:
                if size in str(row['PCB Footprint']).upper():
                    if PassiveComp:#电容、电阻、磁珠  自动匹配BOM 封装
                        df.at[row_index, 'BOM_Footprint'] = size#匹配到封装尺寸到BOM_Footprint列
                        
        if PassiveComp and size:
            if PartType=='电容'  and size: 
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
                # 检查Voltage列是否符合有效电压值
                if str(row['Voltage']).upper() not in valid_voltages:
                    df.at[row_index, 'Voltage'] = '25V'
                #填充ManufacturerPN和Manufacturer列
                df.at[row_index, 'ManufacturerPN'] = cap_get_pn_yageo(df.at[row_index, 'Value'], df.at[row_index, 'BOM_Footprint'], cap_tol,df.at[row_index, 'Voltage'],cap_dielectric)
                df.at[row_index, 'Manufacturer']= 'YAGEO国巨'
                #更改Tolerance列
                df.at[row_index, 'Tolerance'] =  cap_tol
            if PartType=='电阻'  and size: 
                #检查Tolerance列是否符合有效公差值
                if str(row['Tolerance']).upper() not in valid_tolerances:
                    df.at[row_index, 'Tolerance'] = '1%'
                #如果电阻的Tolerance为空，默认5%
                if row['Tolerance'] is None or (isinstance(row['Tolerance'], str) and row['Tolerance'].strip().upper()=='') :
                    df.at[row_index, 'Tolerance'] = '5%'
                #填充ManufacturerPN和Manufacturer列
                df.at[row_index, 'ManufacturerPN'] = resister_get_pn_yageo(df.at[row_index, 'Value'], df.at[row_index, 'BOM_Footprint'], df.at[row_index, 'Tolerance'])
                df.at[row_index, 'Manufacturer']= 'YAGEO国巨'                
                # 如果电阻的Value最后一个字符是R/r，则去掉最后一个字符
                val = row['Value']
                if isinstance(val, str) and val and val[-1] in ['R', 'r']:
                    val = val[:-1]
                # 将Value转换为大写，并加上Ω
                df.at[row_index, 'Value'] = val.upper() + 'Ω'

            if PartType=='磁珠'  and size:  
                #填充ManufacturerPN和Manufacturer列
                df.at[row_index, 'ManufacturerPN'] = bean_get_pn_fh(row['Value'], df.at[row_index, 'BOM_Footprint'])
                df.at[row_index, 'Manufacturer']= 'FH风华'
                # 处理数值，去除无意义小数点
                val = str_to_val(row['Value'])
                if isinstance(val, float) and val.is_integer():
                    val_str = str(int(val))
                else:
                    val_str = str(val)
                #Value列后添加单位
                df.at[row_index, 'Value'] = val_str + 'Ω@100MHz'
            #电感过于复杂 建议忽略 直接用原厂PN码 普通屏蔽：风华PRS 顺络SWPA 一体成型：顺络WPN
            if PartType=='电感'  and size:
                # 填充ManufacturerPN和Manufacturer列
                # df.at[row_index, 'ManufacturerPN'] = bean_get_pn_fh(row['Value'], df.at[row_index, 'BOM_Footprint'])
                df.at[row_index, 'Manufacturer']= 'Sunlord顺络'
            keyword = f"{df.at[row_index, 'PartType']} {df.at[row_index, 'Value'] or ''} {df.at[row_index, 'BOM_Footprint'] or ''} {df.at[row_index, 'Tolerance'] or ''}".strip() 
            if PartType=='电容' and size:  
                keyword+=' '+ (df.at[row_index, 'Voltage'] if df.at[row_index, 'Voltage'] else '')+' '+(cap_dielectric)
            # print(keyword)
            if online:
                dzsc_df=lcsc_self(keyword)
                if dzsc_df is not None and not dzsc_df.empty:
                    dzsc_to_df(row_index,dzsc_df,df)
            else:#离线自动填充Description ManufacturerPN Manufacturer
                df.at[row_index, 'Description'] ='贴片'+keyword
            continue
        keyword = f"{df.at[row_index, 'Value'] or ''}".strip()
        # print(keyword)
        dzsc_df=cis_self(keyword,CIS_PATH)
        if online:
            if dzsc_df is  None or  dzsc_df.empty:
                dzsc_df = lcsc_self(keyword)
        if dzsc_df is not None and not dzsc_df.empty:
            dzsc_to_df(row_index,dzsc_df,df) 
    
    # 把 'Value','BOM_Footprint', 'Tolerance', 'Voltage' 相同的列合并为一列
    # 合并后的列：'Part Reference' 为所有相同列用',' 连接起来;其他列取第一个
    # 按照 'Value', 'BOM_Footprint', 'Tolerance', 'Voltage' 分组
    group_cols = ['BOM_Footprint', 'Value', 'Tolerance', 'Voltage']
    
    if not df.empty and all(col in df.columns for col in group_cols):
        # 定义聚合函数
        agg_dict = {}
        for col in df.columns:
            if col == 'Part Reference':
                # Part Reference 用逗号连接
                agg_dict[col] = lambda x: ','.join(x.dropna().astype(str).unique())
            elif col == 'Quantity':
                # Quantity 求和
                agg_dict[col] = lambda x: str(sum(pd.to_numeric(x.dropna(), errors='coerce')))
            elif col in group_cols:
                # 分组列保持不变
                agg_dict[col] = 'first'
            else:
                # 其他列取第一个非空值
                agg_dict[col] = lambda x: x.dropna().iloc[0] if not x.dropna().empty else ''
        
        # 执行分组聚合
        df = df.groupby(group_cols, as_index=False).agg(agg_dict)

    return df
#cis_path = 'D:/Hugo/code/py/bom/cis.db'
CIS_PATH = 'cis.xlsx'
# 新增全局变量
DF_ORDER = ['Item Number', 'Part Reference', 'PCB Footprint', 'BOM_Footprint', 'Value', 'Tolerance', 'Voltage', 'Quantity']
resister_mfr = ['YAGEO','UNI-ROYAL','RALEC','FH','FOJAN','HKR']
capacitor_mfr = ['YAGEO','SAMSUNG','muRata','FH','Walsin']

def read_bom_file(file_path):
    """读取bom.bom文件到DataFrame"""
    if os.path.exists(file_path):
        try:
            # 读取文件时指定所有列作为字符串类型
            df = pd.read_csv(file_path, sep='\t', encoding='utf-8', dtype=str)
        except UnicodeDecodeError:
            try:
                df = pd.read_csv(file_path, sep='\t', encoding='gb2312', dtype=str)
            except UnicodeDecodeError:
                df = pd.read_csv(file_path, sep='\t', encoding='latin1', dtype=str)
        print(f'读取bom.bom文件成功，行数: {len(df)}')
        # Nan值用空字符串替换
        df = df.fillna('')
        # 所有列以的格式需要统一为文本方式
        df = df.map(lambda x: str(x))  # 替换 applymap 为 map
        # 重新排列列顺序并保留原始数据中的所有列
        cols = DF_ORDER + [col for col in df.columns if col not in DF_ORDER]
        # 只保留存在的列
        cols = [col for col in cols if col in df.columns]
        return df[cols]
    else:
        print("bom.bom文件不存在")
        return pd.DataFrame(columns=DF_ORDER)
    
def match_analysis(matched_df):
    # 匹配分析:定义匹配度  match列为COMPLETE部分匹配 match列为PARTIAL部分匹配 match列为NONE无匹配
    def safe_str(val):
        return str(val).replace(' ', '').upper() if pd.notnull(val) else ''
    for idx, row in matched_df.iterrows():
        value = safe_str(row.get('Value', ''))
        tolerance = safe_str(row.get('Tolerance', ''))
        voltage = safe_str(row.get('Voltage', ''))
        parttype = safe_str(row.get('PartType', ''))
        # 注意：BOM_Footprint不能去除空格
        bom_fp = str(row.get('BOM_Footprint', '')).upper() if pd.notnull(row.get('BOM_Footprint', '')) else ''
        manufacturerpn = safe_str(row.get('ManufacturerPN', ''))
        description = safe_str(row.get('Description', ''))
        match_result = 'NONE'
        # 完全匹配：Value和ManufacturerPN完全一样
        if value and value == manufacturerpn:
            match_result = 'COMPLETE'
        else:
            fp_list = bom_fp.split() if bom_fp else []
            # 电容
            if '电容' in parttype:
                if (value and value in description and
                    all(fp in description for fp in fp_list if fp) and
                    (not tolerance or tolerance in description) and
                    (not voltage or voltage in description)):
                    match_result = 'COMPLETE'
                elif value and (value in manufacturerpn or value in description):
                    match_result = 'PARTIAL'
            # 电阻
            elif '电阻' in parttype:
                if (value and value in description and
                    all(fp in description for fp in fp_list if fp) and
                    (not tolerance or tolerance in description)):
                    match_result = 'COMPLETE'
                elif value and (value in manufacturerpn or value in description):
                    match_result = 'PARTIAL'
            # 电感或磁珠
            elif '电感' in parttype or '磁珠' in parttype:
                if (value and value in description and
                    all(fp in description for fp in fp_list if fp) and
                    (not tolerance or tolerance in description)):
                    match_result = 'COMPLETE'
                elif value and (value in manufacturerpn or value in description):
                    match_result = 'PARTIAL'
            else:
                if value and (value in manufacturerpn or value in description):
                    match_result = 'PARTIAL'
        matched_df.at[idx, 'match'] = match_result
    return matched_df
#df行的按照指定规则排列的函数，输出参数df
# res_df存放PartType中含有'电阻'的行
# cap_df存放PartType中含有'电容'的行
# bean_df存放PartType中含有'磁珠'的行
# indu_df存放PartType中含有'电感'的行
# osc_df存放PartType中含有'晶振'、'振荡器'、'钟振'的行
# discrete _df存放PartType中含有'二极管'、'三极管''效应管''晶体管''整流''晶闸管''放电管''达林顿''TVS''ESD''LED''MOSFET''JFET''IGBT'的行
# ic_df存放PartType中含有'芯片''CPU''IC'的行
# con_df存放PartType中含有'连接器''开关''排针''排母'的行;或以'座'结尾的行'
# other_df存放上述之外的行
def classify_and_sort_df(df):
    # 互斥分类，每一类只在剩余未分类行中查找
    remain = df.copy()
    res_df = remain[remain['PartType'].str.contains('电阻', na=False)]
    remain = remain.drop(res_df.index)
    cap_df = remain[remain['PartType'].str.contains('电容', na=False)]
    remain = remain.drop(cap_df.index)
    bean_df = remain[remain['PartType'].str.contains('磁珠', na=False)]
    remain = remain.drop(bean_df.index)
    indu_df = remain[remain['PartType'].str.contains('电感', na=False)]
    remain = remain.drop(indu_df.index)
    osc_df = remain[remain['PartType'].str.contains('晶振|振荡器|钟振', na=False)]
    remain = remain.drop(osc_df.index)
    discrete_df = remain[remain['PartType'].str.contains('二极管|三极管|效应管|晶体管|整流|晶闸管|放电管|达林顿|TVS|ESD|LED|MOSFET|JFET|IGBT', na=False)]
    remain = remain.drop(discrete_df.index)
    ic_df = remain[remain['PartType'].str.contains('芯片|CPU|IC|LDO|MCU|FLASH', na=False)]
    remain = remain.drop(ic_df.index)
    con_df = remain[remain['PartType'].str.contains('连接器|开关|排针|排母', na=False) | remain['PartType'].str.endswith('座', na=False)]
    remain = remain.drop(con_df.index)
    other_df = remain

    result_df = pd.concat([res_df, cap_df, bean_df, indu_df, osc_df, discrete_df, ic_df, con_df, other_df], ignore_index=True)
    # 自动添加PCB行（如果未存在且需要）
    def add_pcb_row_if_needed(df, file_path=None):
        # 检查是否已存在线路板行
        if 'PartType' in df.columns and (df['PartType'] == '线路板').any():
            return df
        # 仅在 file_path 存在时添加
        if file_path is not None:
            import os
            if file_path:
                base_name = os.path.basename(file_path)
                file_no_ext = os.path.splitext(base_name)[0]
            else:
                file_no_ext = '未知文件'
            pcb_row = {
                'PartType': '线路板',
                'Value': 'PCB',
                'Quantity': '1',
                'Description': f'PCB_{file_no_ext}'
            }
            # 补齐所有列，防止缺失
            for col in df.columns:
                if col not in pcb_row:
                    pcb_row[col] = ''
            df = pd.concat([df, pd.DataFrame([pcb_row], columns=df.columns)], ignore_index=True)
        return df

    # 返回时带上add_pcb_row_if_needed方法，方便外部调用
    return result_df, res_df, cap_df, bean_df, indu_df, osc_df, discrete_df, ic_df, con_df, other_df, add_pcb_row_if_needed
"""
QT5创建UI:
1. 创建一个QT5项目，并添加一个窗口。变量：all_df用于存储从文件读取的数据，bom_df用于存储处理NC后的数据,nc_df用于存储NC行数据
2. 第一行 添加一个QLabel(BOM文件：)，后面跟一个QLineEdit用于显示BOM文件路径。后面跟一个QPushButton，点击按钮时打开一个文件选择器，选择一个BOM文件。
3. 第二行 QRadioButton1让table_view显示all_df；QRadioButton2让table_view显示bom_df；QRadioButton3让table_view显示nc_df；QRadioButton4让table_view显示match_df；
4. 第三行 按钮-在线匹配：调用bom_Footprint接口返回的DF显示在table_view中；匹配分析按钮：调用match_analysis接口返回的DF显示在table_view中；
5. 最后一行 qt_table_view用于更新显示BOM数据
"""

from PyQt5.QtWidgets import (QApplication, QMainWindow, QLabel, QLineEdit, 
                            QPushButton, QVBoxLayout, QWidget, QFileDialog,
                            QTableView, QHBoxLayout, QRadioButton, QButtonGroup)
from PyQt5.QtCore import Qt
import sys

class BOMWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # 新增三个DataFrame变量
        self.all_df = pd.DataFrame()
        self.bom_df = pd.DataFrame()
        self.nc_df = pd.DataFrame()
        self.matched_df= pd.DataFrame()  # 用于存储在线匹配结果
        self.export_df= pd.DataFrame()  # 用于存储导出结果
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle('BOM文件处理')
        self.setGeometry(100, 100, 800, 600)
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout()
        
        # 第一行：文件选择部分
        file_row = QHBoxLayout()
        file_row.addWidget(QLabel('BOM 文件:'))
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setReadOnly(False)
        file_row.addWidget(self.file_path_edit)
        self.browse_button = QPushButton('浏览...')
        self.browse_button.clicked.connect(self.browse_file)
        file_row.addWidget(self.browse_button)
        self.refesh_file_button = QPushButton('刷新数据')
        self.refesh_file_button.clicked.connect(self.refesh_file_data)
        file_row.addWidget(self.refesh_file_button)
        
        # 第二行：四个单选框切换显示不同DataFrame
        radio_row = QHBoxLayout()
        self.radio_all = QRadioButton('显示全部')
        self.radio_bom = QRadioButton('显示BOM')
        self.radio_nc = QRadioButton('显示NC')
        self.radio_match = QRadioButton('显示匹配')
        self.radio_bom.setChecked(True)
        radio_row.addWidget(self.radio_all)
        radio_row.addWidget(self.radio_bom)
        radio_row.addWidget(self.radio_nc)
        radio_row.addWidget(self.radio_match)
        self.radio_group = QButtonGroup(self)
        self.radio_group.addButton(self.radio_all)
        self.radio_group.addButton(self.radio_bom)
        self.radio_group.addButton(self.radio_nc)
        self.radio_group.addButton(self.radio_match)
        self.radio_all.toggled.connect(lambda: self.show_all_df() if self.radio_all.isChecked() else None)
        self.radio_bom.toggled.connect(lambda: self.show_bom_df() if self.radio_bom.isChecked() else None)
        self.radio_nc.toggled.connect(lambda: self.show_nc_df() if self.radio_nc.isChecked() else None)
        self.radio_match.toggled.connect(lambda: self.show_match_df() if self.radio_match.isChecked() else None)

        # 第三行：在线匹配按钮和匹配分析按钮
        match_row = QHBoxLayout()
        self.match_on_btn = QPushButton('在线匹配')
        self.match_on_btn.clicked.connect(self.match_online)
        match_row.addWidget(self.match_on_btn)
        self.match_of_btn = QPushButton('离线匹配')
        self.match_of_btn.clicked.connect(self.match_offline)
        match_row.addWidget(self.match_of_btn)
        self.analysis_btn = QPushButton('匹配分析')
        self.analysis_btn.clicked.connect(self.match_analysis_btn)
        match_row.addWidget(self.analysis_btn)
        # 新增：保存选中行到CIS
        self.save_to_cis_btn = QPushButton('保存选中行到CIS')
        self.save_to_cis_btn.clicked.connect(self.save_selected_to_cis)
        match_row.addWidget(self.save_to_cis_btn)

        database_row = QHBoxLayout()
        database_row.addWidget(QLabel('本地数据:'))
        self.database_path_edit = QLineEdit()
        self.database_path_edit.setReadOnly(False)
        database_row.addWidget(self.database_path_edit)
        self.brouwse_cis_btn = QPushButton('浏览...')
        self.brouwse_cis_btn.clicked.connect(self.brouwse_cis_btn_clicked)
        database_row.addWidget(self.brouwse_cis_btn)
        self.open_cis_btn = QPushButton('编辑数据')
        self.open_cis_btn.clicked.connect(self.open_cis_window)
        database_row.addWidget(self.open_cis_btn)

        # 第四行：BOM导出
        export_row = QHBoxLayout()
        export_row.addWidget(QLabel('导出xlsx:'))
        self.export_path_edit = QLineEdit()
        self.export_path_edit.setReadOnly(False)
        export_row.addWidget(self.export_path_edit)
        self.export_button = QPushButton('浏览...')
        self.export_button.clicked.connect(self.export_file)
        export_row.addWidget(self.export_button)
        self.save_bom_button = QPushButton('保存BOM')
        self.save_bom_button.clicked.connect(self.save_bom_to_excel)
        export_row.addWidget(self.save_bom_button)

        # 表格视图
        self.table_view = QTableView()
        
        # 添加到主布局
        main_layout.addLayout(file_row)
        main_layout.addLayout(database_row)
        main_layout.addLayout(export_row)
        main_layout.addLayout(match_row)
        main_layout.addLayout(radio_row)
        main_layout.addWidget(self.table_view)
        main_widget.setLayout(main_layout)
    def loadfile_to_df(self, file_path):
        if file_path:
            try:
                df = read_bom_file(file_path)
                required_columns = ['match','Value','Description','Tolerance', 'Voltage', 'PCB Footprint', 'BOM_Footprint',
                                    'PartType', 'ManufacturerPN', 'Manufacturer',
                                    'Part Reference', 'Quantity', 'Item Number','Distributor', 'DistributorPN','Price']
                for col in required_columns:
                    if col not in df.columns:
                        df[col] = None
                #Nan值用空字符串替换
                df = df.fillna('')
                #所有列以的格式需要统一为文本方式
                df = df.astype(str)
                #df的列按照required_columns顺序排列
                df = df[required_columns]
                self.all_df = df
                nc_mask = nc_lines_find(df)
                self.nc_df = df[nc_mask].copy()
                self.bom_df = df[~nc_mask].copy()
                self.show_bom_df()
            except Exception as e:
                print(f"读取文件失败: {str(e)}")
    def browse_file(self):
        #默认输出文件名export_path默认为self.file_path_edit.text()的后缀.xxx更改成.xlsx
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择BOM文件', '', 'BOM Files (*.bom);;All Files (*)')
        print(f"选择的文件路径: {file_path}")
        if file_path:
            self.file_path_edit.setText(file_path)
            # 自动设置导出路径
            base, _ = os.path.splitext(file_path)
            export_path = base + '.xlsx'
            self.export_path_edit.setText(export_path)
        file_path = self.file_path_edit.text()
        self.loadfile_to_df(file_path)  # 调用方法加载文件到DataFrame
        # self.display_df(self.bom_df)  # 默认显示BOM数据
    def refesh_file_data(self):
        file_path = self.file_path_edit.text().strip()
        if file_path:
            self.loadfile_to_df(file_path)
    def bom_df_to_excel(self, export_path):
        if export_path:
            try:
                if self.matched_df.empty:
                    print("没有匹配结果，无法导出。")
                    return
                DF_EXPORT=['Item Number','PartType','Value','PCB Footprint','Part Reference','Quantity','Description','ManufacturerPN','Manufacturer']
                # export_df 只保留DF_EXPORT导出的列
                self.export_df = self.matched_df[DF_EXPORT].copy()
                self.export_df.to_excel(export_path, index=False)
                print(f"导出成功: {export_path}")
            except Exception as e:
                print(f"导出失败: {str(e)}")
    def export_file(self):
        export_path, _ = QFileDialog.getSaveFileName(
            self, '保存为Excel文件', '', 'Excel Files (*.xlsx);;All Files (*)')
        if export_path:
            self.export_path_edit.setText(export_path)
            self.bom_df_to_excel(export_path)

    def save_bom_to_excel(self):
        export_path = self.export_path_edit.text().strip()
        if not export_path:
            print("请先选择导出路径。")
            return
        self.bom_df_to_excel(export_path)
    def show_all_df(self):
        self.display_df(self.all_df)

    def show_bom_df(self):
        self.display_df(self.bom_df)

    def show_nc_df(self):
        self.display_df(self.nc_df)

    def show_match_df(self):
        self.display_df(self.matched_df)

    def match_online(self):
        if not self.bom_df.empty:
            self.matched_df = bom_Footprint(self.bom_df.copy(),online=True)
            # 分类排序，并可选自动添加PCB行
            file_path = self.file_path_edit.text().strip()
            result = classify_and_sort_df(self.matched_df)
            self.matched_df = result[0]
            # 如需添加PCB行，取消下行注释
            add_pcb_row_if_needed = result[-1]
            self.matched_df = add_pcb_row_if_needed(self.matched_df, file_path)
            #'Item Number'列重新编号  和行号一样
            self.matched_df ['Item Number'] = self.matched_df .index + 1
            self.radio_match.setChecked(True)
            self.display_df(self.matched_df)
        else:
            print("BOM数据为空，无法匹配。")
    def match_offline(self):
        if not self.bom_df.empty:
            self.matched_df = bom_Footprint(self.bom_df.copy(),online=False)
            # 分类排序，并自动添加PCB行
            file_path = self.file_path_edit.text().strip()
            result = classify_and_sort_df(self.matched_df)
            self.matched_df = result[0]
            add_pcb_row_if_needed = result[-1]
            self.matched_df = add_pcb_row_if_needed(self.matched_df, file_path)
            #'Item Number'列重新编号  和行号一样
            self.matched_df ['Item Number'] = self.matched_df .index + 1
            self.radio_match.setChecked(True)
            self.display_df(self.matched_df)
        else:
            print("BOM数据为空，无法匹配。")
    def match_analysis_btn(self):
        if not self.matched_df.empty:
            self.matched_df = match_analysis(self.matched_df.copy())
            self.radio_match.setChecked(True)
            self.display_df(self.matched_df)
        else:
            print("请先进行在线匹配。")
    def brouwse_cis_btn_clicked(self):
        database_path, _ = QFileDialog.getOpenFileName(
            self, '选择cis文件', 'cis.xlsx', 'BOM Files (*.xlsx);;All Files (*)')
        if database_path:
            self.database_path_edit.setText(database_path)
            CIS_PATH= database_path
    def display_df(self, df):
        from PyQt5.QtGui import QStandardItemModel, QStandardItem
        from PyQt5.QtGui import QColor, QBrush
        model = QStandardItemModel()
        if not df.empty:
            model.setHorizontalHeaderLabels(df.columns)
            

            
            # 定义土黄色背景
            warning_color = QColor(255, 255, 153)  # 土黄色
            
            for row_idx, row_data in df.iterrows():
                # 先处理Value来判断PartType
                part_type = Value_to_PartType(str(row_data.get('Value', ''))) if pd.notna(row_data.get('Value')) else None
                row_items = []
                #打印value 和 PartType
                for col_idx, (col_name, value) in enumerate(row_data.items()):
                    item = QStandardItem(str(value))
                    # 根据PartType检查合规性
                    if part_type == '电容' and col_name == 'Voltage':
                        cleaned_value = str(value).strip().upper() if pd.notna(value) else ''
                        if cleaned_value and cleaned_value not in [v.upper() for v in valid_voltages]:
                            brush = QBrush(warning_color)
                            brush.setStyle(Qt.SolidPattern)
                            item.setBackground(brush)
                
                    elif part_type == '电阻' and col_name == 'Tolerance':
                        cleaned_value = str(value).strip().upper() if pd.notna(value) else ''
                        if cleaned_value and cleaned_value not in [t.upper() for t in valid_tolerances]:
                            brush = QBrush(warning_color)
                            brush.setStyle(Qt.SolidPattern)
                            item.setBackground(brush)
                        
                    row_items.append(item)
                
                model.appendRow(row_items)
            
        self.table_view.setModel(model)
        self.table_view.resizeColumnsToContents()

    def open_cis_window(self):
        # 动态导入并打开cis.py中的DatabaseViewer窗口，并传递CIS_PATH

        cis_path = self.database_path_edit.text().strip() or "cis.xlsx"
        self.cis_viewer = DatabaseViewer(cis_path)
        self.cis_viewer.show()

    def save_selected_to_cis(self):
        # 获取当前选中的行
        selection = self.table_view.selectionModel().selectedRows()
        if not selection:
            print("未选择任何行")
            return
        # 取当前显示的DataFrame
        model = self.table_view.model()
        if model is None:
            print("无数据")
            return
        # 获取CIS路径
        cis_path = self.database_path_edit.text().strip() or "cis.xlsx"
        # 读取CIS文件
        if os.path.exists(cis_path):
            cis_df = pd.read_excel(cis_path)
        else:
            # 默认CIS列
            cis_df = pd.DataFrame(columns=['类目','型号','封装','描述','品牌','价格','来源','编号'])
        # 遍历选中行，按映射关系保存
        for index in selection:
            row_idx = index.row()
            row_data = {}
            # 映射关系
            mapping = {
                'PartType': '类目',
                'ManufacturerPN': '型号',
                'BOM_Footprint': '封装',
                'Description': '描述',
                'Manufacturer': '品牌',
                'Price': '价格',
                'Distributor': '来源',
                'DistributorPN': '编号'
            }
            # 直接用 DataFrame 获取数据，避免依赖 model._df
            # 获取当前显示的 DataFrame
            if hasattr(self, 'matched_df') and not self.matched_df.empty and self.radio_match.isChecked():
                df = self.matched_df
            elif hasattr(self, 'bom_df') and not self.bom_df.empty and self.radio_bom.isChecked():
                df = self.bom_df
            elif hasattr(self, 'all_df') and not self.all_df.empty and self.radio_all.isChecked():
                df = self.all_df
            elif hasattr(self, 'nc_df') and not self.nc_df.empty and self.radio_nc.isChecked():
                df = self.nc_df
            else:
                print("未找到可用数据")
                return
            # 行索引可能因排序等原因不同步，需用table_view的可见行号
            if row_idx >= len(df):
                print("行索引超出范围")
                continue
            for src, dst in mapping.items():
                value = df.iloc[row_idx][src] if src in df.columns else ''
                row_data[dst] = value
            cis_df = pd.concat([cis_df, pd.DataFrame([row_data])], ignore_index=True)
        cis_df = cis_df.drop_duplicates()
        cis_df.to_excel(cis_path, index=False)
        print(f"已保存到CIS: {cis_path}")

#main函数   
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BOMWindow()
    window.show()
    sys.exit(app.exec_())
    # window = BOMWindow()
    # window.show()
    # sys.exit(app.exec_())
