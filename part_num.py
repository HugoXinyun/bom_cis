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

#定义一个参数DataFrame
import pandas as pd
df1 = pd.DataFrame(columns=['Reference','PCB Footprint','Value', 'Tolerance', 'Voltage', 'Description'])
def get_part_num(df1):
    
    pass


# 测试示例
# print(res_to_RKM("1.5M"))  # 输出: 100K
# print(res_to_RKM("100K"))  # 输出: 100K
# print(res_to_RKM("1.5K"))  # 输出: 1K5K
# print(res_to_RKM("100"))   # 输出: 100R
# print(res_to_RKM("1.5"))   # 输出: 1R5
# print(res_to_RKM("0.25"))   # 输出: 1R5

# print(val_to_4bit("4.7pF")) 
# print(val_to_4bit("6pF")) 
# print(val_to_4bit("0.7pF")) 
# print(val_to_4bit("100nF"))   
# print(val_to_4bit("22pF"))   
# print(val_to_4bit("4.7uF"))  
# print(val_to_4bit("0.1uF"))  
# print(val_to_4bit("1.5M"))
# print(val_to_4bit("100K"))# 输出: 100K
# print(val_to_4bit("1.5K"))# 输出: 152
# print(val_to_4bit("100"))#输出: 101
# print(val_to_4bit("56"))
# print(val_to_4bit("36.5"))
# print(val_to_4bit("10"))#输出: 10R


