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
                    df.at[row_index, 'PartType']='电容'
            
            # 检查电阻格式：以'K', 'M', 'R'结尾或整个单元格只含数字和'.'
            if any(value.endswith(suffix) for suffix in ['K', 'M', 'R']):
                base_value = value[:-1]
                # 检查剩余字符是否为数字或点
                if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                    is_resistor = True
                    df.at[row_index, 'PartType']='电阻'
            elif any(value.endswith(suffix) for suffix in ['UH', 'NH','MH']):
                base_value = value[:-2]
                # 检查剩余字符是否为数字或点
                if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                    is_inductor = True 
                    df.at[row_index, 'PartType']='电感'
            elif any(value.endswith(suffix) for suffix in ['Ω']):
                base_value = value[:-1]
                # 检查剩余字符是否为数字或点
                if base_value.replace('.', '', 1).isdigit() or (len(base_value) == 0 and base_value != ''):
                    is_bean = True 
                    df.at[row_index, 'PartType']='磁珠'       
            elif value.replace('.', '', 1).isdigit():
                # 检查整个单元格是否只含数字和'.'
                is_resistor = True
                df.at[row_index, 'PartType']='电阻'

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
                        keyword = f"{df.at[row_index, 'Value'] or ''} {df.at[row_index, 'BOM_Footprint'] or ''} {df.at[row_index, 'Tolerance'] or ''} {df.at[row_index, 'Voltage'] or ''} {df.at[row_index, 'PartType']}".strip()
                    if is_resistor  and size: 
                        if row['Tolerance'] is None or (isinstance(row['Tolerance'], str) and row['Tolerance'].strip().upper()==''):
                            df.at[row_index, 'Tolerance'] = '5%'#如果电阻的Tolerance为空，默认5%
                    # if is_inductor  and size: 
                    #     if row['Tolerance'] is None or (isinstance(row['Tolerance'], str) and row['Tolerance'].strip().upper()==''):
                    #         df.at[row_index, 'Tolerance'] = '20%'#如果电感的Tolerance为空，默认20%

                    if auto_smd_print and not is_capacitor: 
                        keyword = f"{df.at[row_index, 'Value'] or ''} {df.at[row_index, 'BOM_Footprint'] or ''} {df.at[row_index, 'Tolerance'] or ''} {df.at[row_index, 'PartType']}".strip()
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
                dzsc_df=cis_self(keyword,CIS_PATH)
                #dzsc_df1 dzsc_df2 合并
                if dzsc_df is  None or  dzsc_df.empty:
                    dzsc_df = lcsc_self(keyword)
                if dzsc_df is not None and not dzsc_df.empty:
                    dzsc_to_df(row_index,dzsc_df,df)
                # break    
    # print(df) break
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

"""
QT5创建UI:
1. 创建一个QT5项目，并添加一个窗口。变量：all_df用于存储从文件读取的数据，bom_df用于存储处理NC后的数据,nc_df用于存储NC行数据
2. 第一行 添加一个QLabel(BOM文件：)，后面跟一个QLineEdit用于显示BOM文件路径。后面跟一个QPushButton，点击按钮时打开一个文件选择器，选择一个BOM文件。后面跟一个QPushButton，点击按钮时读取BOM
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
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle('BOM文件处理')
        self.setGeometry(100, 100, 800, 600)
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout()
        
        # 第一行：文件选择部分
        file_row = QHBoxLayout()
        file_row.addWidget(QLabel('BOM文件:'))
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setReadOnly(True)
        file_row.addWidget(self.file_path_edit)
        self.browse_button = QPushButton('浏览...')
        self.browse_button.clicked.connect(self.browse_file)
        file_row.addWidget(self.browse_button)
        self.load_button = QPushButton('读取BOM文件') 
        self.load_button.clicked.connect(self.load_bom_file)
        file_row.addWidget(self.load_button)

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
        self.match_btn = QPushButton('在线匹配')
        self.match_btn.clicked.connect(self.match_online)
        match_row.addWidget(self.match_btn)
        self.analysis_btn = QPushButton('匹配分析')
        self.analysis_btn.clicked.connect(self.match_analysis_btn)
        match_row.addWidget(self.analysis_btn)

        # 表格视图
        self.table_view = QTableView()
        
        # 添加到主布局
        main_layout.addLayout(file_row)
        main_layout.addLayout(radio_row)
        main_layout.addLayout(match_row)
        main_layout.addWidget(self.table_view)
        main_widget.setLayout(main_layout)

    def browse_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择BOM文件', '', 'BOM Files (*.bom);;All Files (*)')
        if file_path:
            self.file_path_edit.setText(file_path)
    
    def load_bom_file(self):
        file_path = self.file_path_edit.text()
        if file_path:
            try:
                df = read_bom_file(file_path)
                required_columns = ['Part Reference','PCB Footprint', 'Value', 'BOM_Footprint',
                                   'Tolerance', 'Voltage', 'Quantity',
                                    'PartType', 'Description', 'ManufacturerPN', 'Manufacturer', 
                                   'DistributorPN', 'Distributor', 'Price','match']
                for col in required_columns:
                    if col not in df.columns:
                        df[col] = None
                #Nan值用空字符串替换
                df = df.fillna('')
                #所有列以的格式需要统一为文本方式
                df = df.applymap(lambda x: str(x))
                self.all_df = df
                nc_mask = nc_lines_find(df)
                self.nc_df = df[nc_mask].copy()
                self.bom_df = df[~nc_mask].copy()
                self.show_bom_df()
            except Exception as e:
                print(f"读取文件失败: {str(e)}")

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
            self.matched_df = bom_Footprint(self.bom_df.copy())
            self.radio_match.setChecked(True)#更改选中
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

    def display_df(self, df):
        from PyQt5.QtGui import QStandardItemModel, QStandardItem
        model = QStandardItemModel()
        if not df.empty:
            model.setHorizontalHeaderLabels(df.columns)
            for row in df.values:
                items = [QStandardItem(str(item)) for item in row]
                model.appendRow(items)
        self.table_view.setModel(model)
        self.table_view.resizeColumnsToContents()

#main函数   
if __name__ == "__main__":
    # 添加QT应用
    app = QApplication(sys.argv)
    window = BOMWindow()
    window.show()
    # df_bom = bom_Footprint(df_bom)

    sys.exit(app.exec_())
