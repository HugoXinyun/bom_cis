import requests
from bs4 import BeautifulSoup

#定义一个pandas DataFrame来存储数据
import pandas as pd   
import urllib  # 添加缺失的urllib模块导入


def lcsc_search(keyword):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Referer': 'https://www.szlcsc.com/'
    }
    
    params = {
        'k': keyword,
        'hot-key': 'STM32'  # 可根据需要修改热键参数
    }

    try:
        response = requests.get(
            'https://so.szlcsc.com/global.html',
            headers=headers,
            params=params,
            timeout=10
        )
        #返回lcsc.com搜索结果的第一个器件内容
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            #/html/body/div[1]/main/div/div[1]/div/div/div/div[2]/div[1]
            #/html/body/div[1]/main/div/div[1]/div/div/div/div[2]/div[1]/div/section/div/div[1]/div[1]/div[2]
            #/html/body/div[1]/main/div/div[1]/div/div/div/div[2]/div[1]/div/section/div/div[1]/div[1]/div[3]
            #/html/body/div[1]/main/div/div[1]/div/div/div/div[2]/div[1]/div/section/div/div[3]/ul


            description_div_element1 = soup.select_one(
                'div > main > div > div:nth-of-type(1) > div > div > div > '
                'div:nth-of-type(2) > div:nth-of-type(1) > div > section > '
                'div > div:nth-of-type(1) > div:nth-of-type(1) > div:nth-of-type(2)'
            )
            if description_div_element1:
                # 提取 div 中所有的 dl 元素并整理为二维数组
                des1_dls = description_div_element1.select('dl')
                des1_data = []
                
                for dl in des1_dls:
                    dt = dl.select_one('dt')
                    dd = dl.select_one('dd')
                    
                    dl_data = [
                        dt.get_text(strip=True) if dt else None,
                        dd.get_text(strip=True) if dd else None
                    ]
                    des1_data.append(dl_data)
                
                # print(f"\n描述1：")
                # print(des1_data)
            else:
                print("未找到指定路径下的 div 元素")
                
            description_div_element2 = soup.select_one(
                'div > main > div > div:nth-of-type(1) > div > div > div > '
                'div:nth-of-type(2) > div:nth-of-type(1) > div > section > '
                'div > div:nth-of-type(1) > div:nth-of-type(1) > div:nth-of-type(3)'
            )
            
            if description_div_element2:
                # 提取 div 中所有的 dl 元素并整理为二维数组
                des2_dls = description_div_element2.select('dl')
                des2_data = []
                
                for dl in des2_dls:
                    dt = dl.select_one('dt')
                    dd = dl.select_one('dd')
                    
                    dl_data = [
                        dt.get_text(strip=True) if dt else None,
                        dd.get_text(strip=True) if dd else None
                    ]
                    des2_data.append(dl_data)
                
                # print(f"\n描述2：")
                # print(des2_data)
            else:
                print("未找到新指定路径下的 div 元素")

            # 查找并打印新指定路径的 ul 元素
            pirce_ul_element = soup.select_one(
                'div > main > div > div:nth-of-type(1) > div > div > div > '
                'div:nth-of-type(2) > div:nth-of-type(1) > div > section > '
                'div > div:nth-of-type(3) > ul'
            )
            
            if pirce_ul_element:
                # 提取 ul 中所有的 li 元素，并分别获取 label 文本、label 内的 span、以及价格 span
                li_elements = pirce_ul_element.select('li')
                price_data = []
                
                for index, li in enumerate(li_elements):
                    label_element = li.select_one('label')
                    inner_span = label_element.select_one('span') if label_element else None
                    price_span = li.select_one('span.flex-1')
                    
                    price_data.append([
                        label_element.get_text(strip=True).replace(inner_span.get_text(strip=True), '').replace('+', '') if label_element else None,
                        price_span.get_text(strip=True).replace('￥', '') if price_span else None
                    ])
                
                # print(f"\n价格：")
                # print(price_data)
            else:
                print("未找到指定路径下的 ul 元素")
            
            # 处理 des1_data 作为基本属性
            des1_dict = {item[0]: item[1] for item in des1_data} if des1_data else {}
            
            # 处理 des2_data 为“描述”列，合并所有参数为一个字符串
            des2_values = ','.join([item[1] for item in des2_data if len(item) > 1]) if des2_data else None
            des2_dict = {'描述': des2_values}
            
            # 处理 price_data 取最后一个价格
            lowest_price = price_data[-1][1] if price_data else None
            
            final_data = {
                **des1_dict,
                **des2_dict,
                '价格': lowest_price
            }

            # 创建 DataFrame
            df = pd.DataFrame([final_data])
            # 设置第一列列名为'PN'
            df.rename(columns={df.columns[0]: '型号'}, inplace=True)

            #将df 按照 列名排序[类目, 型号, 品牌, 封装,编号, 价格, 描述 ]
            df = df[['类目', '型号', '品牌', '封装',  '编号', '价格','描述']]
            
            return df
            
        else:
            print(f'请求失败，状态码：{response.status_code}')
            return None
            
    except Exception as e:
        print(f'请求异常：{str(e)}')
        return None
def hqchip_search(keyword):
    # 对关键词进行双重编码
    encoded_keyword = urllib.parse.quote(urllib.parse.quote(keyword))
    url = f'https://www.hqchip.com/search/{encoded_keyword}.html'
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Referer': 'https://www.hqchip.com/',
        'Host': 'www.hqchip.com'
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')

            des1_div = soup.select_one('body > div:nth-of-type(7) > div:nth-of-type(5) > div > div:nth-of-type(2) > div:nth-of-type(2)')
            if des1_div:
                # 提取型号
                model_link = des1_div.select_one('.col2 .c1 a')
                model_name = model_link.get_text(strip=True) if model_link else None
                
                # 提取类目（贴片电容（MLCC））
                category_link = des1_div.select_one('.col2 .c1 .p_name_type')
                category = category_link.get_text(strip=True) if category_link else None
                
                # 提取品牌
                brand_text = None
                for p in des1_div.select('.col2 .c1 p'):
                    if '品牌：' in p.get_text():
                        brand_link = p.select_one('a')
                        brand_text = brand_link.get_text(strip=True) if brand_link else None
                        break
                
                # 提取封装
                package_text = None
                for p in des1_div.select('.col2 .c1 p'):
                    if '封装：' in p.get_text():
                        package_span = p.select_one('span.tag')
                        package_text = p.get_text(strip=True).replace('封装：', '') if package_span else None
                        break
                
                # 提取描述
                description = des1_div.select_one('.col2 .desc')
                desc_text = description.get_text(strip=True) if description else None
                
                # 提取编号
                part_number_span = des1_div.select_one('.col2 .tag-describe + div > span')
                part_number = part_number_span.get_text(strip=True).replace('编号：', '') if part_number_span else None
                
                # 构建二维数组
                extracted_data = [
                    ['型号', model_name],
                    ['', category],
                    ['品牌', brand_text],
                    ['封装', package_text],
                    ['描述', desc_text],
                    ['编号', part_number]
                ]
                
                print(f"\n提取的数据二维数组：")
                print(extracted_data)
            else:
                print("未找到指定路径下的 div 元素")
            #price_div /html/body/div[7]/div[5]/div/div[2]/div[3]
            price_div = soup.select_one('body > div:nth-of-type(7) > div:nth-of-type(5) > div > div:nth-of-type(2) > div:nth-of-type(3)')
            if price_div:
                # 提取所有价格信息
                price_rows = price_div.select('.price_list_ctx .price_list tr')
                price_data = []
                
                for row in price_rows:
                    quantity = row.select_one('td.num')
                    price = row.select_one('td.price')
                    
                    if quantity and price:
                        quantity_text = quantity.get_text(strip=True)
                        price_text = price.get_text(strip=True).replace('￥', '')
                        price_data.append([quantity_text, price_text])
                
                print(f"\n价格数据二维数组：")
                print(price_data)
            else:
                print("未找到价格信息")

        else:
            print(f'请求失败，状态码：{response.status_code}')
            
    except Exception as e:
        print(f'请求异常：{str(e)}')


# 使用示例
if __name__ == '__main__':
    df = lcsc_search('MMBT3904 NPN')
    if df is not None:
        print("\n返回的 DataFrame：")
        print(df)
    hqchip_search('TPS54302 TI')
