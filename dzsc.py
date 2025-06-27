import requests
from bs4 import BeautifulSoup
import pandas as pd   
import urllib  # 添加缺失的urllib模块导入
import json
import traceback


def process_final_data(final_data):
    # 先检查并处理无效键（如None键）
    if None in final_data:
        if '型号' not in final_data or final_data['型号'] is None:
            final_data['型号'] = final_data.pop(None)
        else:
            final_data.pop(None)
    # 补全缺失的必要字段
    required_columns = ['类目','型号','封装','描述','品牌','价格','来源','编号']
    for col in required_columns:
        if col not in final_data:
            final_data[col] = None
    # 移除可能的重复字段
    final_data = {k: v for k, v in final_data.items() if k in required_columns}

def lcsc_self(keyword):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Referer': 'https://www.szlcsc.com/'
    }
    encoded_keyword = urllib.parse.quote(urllib.parse.quote(keyword))    
    params = {
        'k': encoded_keyword,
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
            # 保存 soup 到文件
            # with open('lcsc_self_soup.html', 'w', encoding='utf-8') as f:
            #     f.write(str(soup))
            #/html/body/div[1]/main/div/div[1]/div/div/div/div[2]/div[1]
            #/html/body/div[1]/main/div/div[1]/div/div/div/div[2]/div[1]/div/section/div/div[1]/div[1]/div[2]
            #/html/body/div[1]/main/div/div[1]/div/div/div/div[2]/div[1]/div/section/div/div[1]/div[1]/div[3]
            #/html/body/div[1]/main/div/div[1]/div/div/div/div[2]/div[1]/div/section/div/div[3]/ul

            # 查找并打印新指定路径的 ul 元素
            all_data = []  # 存储所有 div[x] 提取的数据
            x = 1
            while True:
                # 构建当前 div[x] 的 CSS 选择器
                base_element = (
                    'div > main > div > div:nth-of-type(1) > div > div > div > '
                    f'div:nth-of-type(2) > div:nth-of-type({x})'
                )

                if not soup.select_one(base_element):
                    break  # 如果当前 div[x] 不存在，则停止循环

                FindNone=soup.select_one('div > main > div > div > div > div:nth-of-type(1)').get_text(strip=True)
                if FindNone.startswith('没有找到'):
                    print("lcsc_self未找到相关商品")
                    return None
                
                # 提取路径1：/div/section/div/div[1]/div[1]/div[2]
                description_div_element1 = soup.select_one(
                    f'{base_element} > div > section > div > div:nth-of-type(1) > div:nth-of-type(1) > div:nth-of-type(2)'
                )

                des1_data = []
                if description_div_element1:
                    des1_dls = description_div_element1.select('dl')
                    for dl in des1_dls:
                        dt = dl.select_one('dt')
                        dd = dl.select_one('dd')
                        des1_data.append([
                            dt.get_text(strip=True) if dt else None,
                            dd.get_text(strip=True) if dd else None
                        ])
                # 提取路径2：/div/section/div/div[1]/div[1]/div[3]
                description_div_element2 = soup.select_one(
                    f'{base_element} > div > section > div > div:nth-of-type(1) > div:nth-of-type(1) > div:nth-of-type(3)'
                )
                des2_data = []
                if description_div_element2:
                    des2_dls = description_div_element2.select('dl')
                    for dl in des2_dls:
                        dt = dl.select_one('dt')
                        dd = dl.select_one('dd')
                        des2_data.append([
                            dt.get_text(strip=True) if dt else None,
                            dd.get_text(strip=True) if dd else None
                        ])

                # 提取路径3：/div/section/div/div[3]/ul
                pirce_ul_element =soup.select_one(
                    f'{base_element} > div > section > div > div:nth-of-type(3) > ul'
                )

                price_data = []
                if pirce_ul_element:
                    li_elements = pirce_ul_element.select('li')
                    for index, li in enumerate(li_elements):
                        label_element = li.select_one('label')
                        inner_span = label_element.select_one('span') if label_element else None
                        price_span = li.select_one('span.flex-1')
                        price_data.append([
                            label_element.get_text(strip=True).replace(inner_span.get_text(strip=True), '').replace('+', '') if label_element else None,
                            price_span.get_text(strip=True).replace('￥', '') if price_span else None
                        ])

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
                    '价格': lowest_price,
                    '来源': '立创现货'
                }
                # print(f"final_data: {final_data}")
                process_final_data(final_data)
                all_data.append(final_data)
                x += 1  # 继续下一个 div[x]

            # 创建 DataFrame
            if all_data:
                df = pd.DataFrame(all_data)
                # 确保所有必要列都存在
                for col in COLUMNS_ORDER:
                    if col not in df.columns:
                        df[col] = None
                # 检查并处理重复列名
                df = df.loc[:, ~df.columns.duplicated()]
                # 按照指定列排序
                try:
                    df = df[COLUMNS_ORDER]
                    #清理掉型号为None的行
                    df = df[df['型号'].notna()]
                except KeyError as e:
                    print(f"lcsc_self缺少必要列：{e}")
            else:
                df = None
                print("lcsc_self未提取到任何数据")

            return df
            
        else:
            print(f'lcsc_self请求失败，状态码：{response.status_code}')
            return None
            
    except Exception as e:
        print(f'{traceback.extract_stack(limit=2)[-2].name}{traceback.extract_stack(limit=2)[-2].lineno}请求异常：{str(e)}')
        return None


def hqsc_self(keyword):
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
            #保存soup到html文件中
            # 查找并打印新指定路径的 ul 元素
            all_data = []  # 存储所有 div[x] 提取的数据
            x = 2
            while True:
                # 构建当前 div[x] 的 CSS 选择器
                #/html/body/div[7]/div[5]/div/div[2]
                base_element = (
                    'body > div:nth-of-type(7) > div:nth-of-type(5) > div > '
                    f'div:nth-of-type({x})'
                )
                # 检查当前 div[x] 是否存在
                if not soup.select_one(base_element):
                    break  # 如果当前 div[x] 不存在，则停止循环
            
                #/html/body/div[7]/div[5]/div/div[2]/div[2]
                des1_div = soup.select_one(f'{base_element} > div:nth-of-type(2)')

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
                        ['类目', category],
                        ['品牌', brand_text],
                        ['封装', package_text],
                        ['描述', desc_text],
                        ['编号', part_number]
                    ]
                else:
                    print("未找到指定路径下的 div 元素")
                #price_div /html/body/div[7]/div[5]/div/div[2]/div[3]
                price_div = soup.select_one(f'{base_element} > div:nth-of-type(3)')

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
                    
                    # print(f"\n价格数据二维数组：")
                    # print(price_data)
                else:
                    print("hqsc_self未找到价格信息")

                # 创建DataFrame
                data_dict = {item[0]: item[1] for item in extracted_data}
                
                # 处理 price_data 取最后一个价格
                lowest_price = price_data[-1][1] if price_data else None

                final_data = {
                    **data_dict,
                    '价格': lowest_price,
                    '来源': '华秋现货'
                }
                process_final_data(final_data)
                all_data.append(final_data)
                x += 1  # 继续下一个 div[x]

            # 创建 DataFrame
            if all_data:
                df = pd.DataFrame(all_data)
                # 设置第一列列名为'型号'
                df.rename(columns={df.columns[0]: '型号'}, inplace=True)
                # 按照指定列排序
                try:
                    df = df[COLUMNS_ORDER]
                    #清理掉型号为None的行
                    df = df[df['型号'].notna()]
                except KeyError as e:
                    print(f"hqsc_self缺少必要列：{e}")
            else:
                df = None
                print("hqsc_self未提取到任何数据")  
            return df
        else:
            print(f'hqsc_self请求失败，状态码：{response.status_code}')
            
    except Exception as e:
        print(f'hqsc_self请求异常：{str(e)}')

def hqsc_get_html_nodes(url, div_selector):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36 Edg/137.0.0.0',
        'Accept': 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Referer': 'https://www.hqchip.com/',
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            # #保存 soup 到文件
            with open('soup_content.html', 'w', encoding='utf-8') as f:
                f.write(str(soup))
            target_div = soup.select_one(div_selector)
            if target_div:
                return target_div.get_text(strip=True)
            else:
                print(f"hqsc_get_html_nodes未找到匹配的 DIV：{div_selector}")
                return None
        else:
            print(f"hqsc_get_html_nodes请求失败，状态码：{response.status_code}")
            return None
    except Exception as e:
        print(f"hqsc_get_html_nodes请求异常：{str(e)}")
        return None

def hqsc_sql_get(keyword):
    url = 'https://search.hqchip.com/search/v1/goods'
    keyword = urllib.parse.quote(urllib.parse.quote(keyword))
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36 Edg/137.0.0.0',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Content-Type': 'application/json',
        'Origin': 'https://www.hqchip.com',
        'Referer': 'https://www.hqchip.com/',
        'Sec-Ch-Ua': '"Microsoft Edge";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-site'
    }

    payload = {
        'keyword': keyword
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            data=json.dumps(payload),
            timeout=10
        )

        if response.status_code == 200:
            result_data = response.json()
            #保存 result_data 到文件
            with open('result_data.json', 'w', encoding='utf-8') as f:
                json.dump(result_data, f, ensure_ascii=False, indent=4)
            # 解析 result/goodsList 数据
            all_data = []
            if 'result' in result_data and 'goodsList' in result_data['result']:
                goods_list = result_data['result']['goodsList']
                for item in goods_list:
                    brand_info = item.get('brand', {})
                    categoryName=hqsc_get_html_nodes(item.get('detailUrl'), 'body > div:nth-of-type(1) > div:nth-of-type(1) > div:nth-of-type(1) > div:nth-of-type(4) > div:nth-of-type(1) > a:nth-of-type(2)')

                    all_data.append({
                        '类目': categoryName,
                        '封装': item.get('encap'),
                        '描述': item.get('goodsDesc'),
                        '型号': item.get('goodsName'),
                        '品牌': brand_info.get('brandName')+brand_info.get('brandCn'),
                        '价格': '',
                        '来源': '华秋数据',
                        '编号': item.get('erpGoodsSn'),
                    })

            if all_data:
                df = pd.DataFrame(all_data)
                try:
                    df = df[COLUMNS_ORDER]
                    df = df[df['型号'].notna()]
                except KeyError as e:
                    print(f"hqsc_sql_get缺少必要列：{e}")
                return df
            else:
                print("hqsc_sql_get未提取到任何数据")
                return None
        else:
            print(f'hqsc_sql_get请求失败，状态码：{response.status_code}')
            return None

    except Exception as e:
        print(f'hqsc_sql_get请求异常：{str(e)}')
        return None


def hqsc_order(keyword):
    url = 'https://search-10.hqchip.com/search/v3/single'
    keyword = urllib.parse.quote(urllib.parse.quote(keyword))
    params = {
        'k': '10',
        'keyword': keyword,
        'esKeyword': keyword,
        'limit': 10,
        'matchModelName': 0,
        #'callback': 'jQuery17204400649516315549_1749947876290',
        #'_': '1749947876600'
    }
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
        'Accept': '*/*',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Referer': 'https://www.hqchip.com/',
        'Sec-Ch-Ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'script',
        'Sec-Fetch-Mode': 'no-cors',
        'Sec-Fetch-Site': 'same-site'
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            # 处理JSONP响应，提取JSON数据
            jsonp_response = response.text

            json_start = jsonp_response.find('{')
            json_end = jsonp_response.rfind('}') + 1
            json_data = jsonp_response[json_start:json_end]
            data = json.loads(json_data)

            all_data = []
            if 'result' in data and 'purchasingList' in data['result']:
                goods_list = data['result']['purchasingList']
                # print(goods_list)
                for item in goods_list:
                    brand_info = item.get('selfBrandName', {})
                    #/html/body/div/div/div/div[4]/div[2]/div[2]/h1/div
                    categoryName = hqsc_get_html_nodes(item.get('modelNameUrl'), 'body > div > div > div > div:nth-child(4) > div:nth-child(2) > div:nth-child(2) > h1 > div')
                    print(f"categoryName: {categoryName}")
                    #去除categoryName字符串 含有 brand_info.get('brandName') 和 brand_info.get('brandCn')  item.get('modelName') 的部分
                    categoryName = categoryName.replace(brand_info.get('brandName'), '').strip()
                    categoryName = categoryName.replace(brand_info.get('brandCn'), '').strip()
                    categoryName = categoryName.replace(item.get('modelName'), '').strip()
                    all_data.append({
                        '类目': categoryName,
                        '封装': item.get('encapNorm'),
                        '描述': item.get('desc'),
                        '型号': item.get('modelName'),
                        '品牌': brand_info.get('brandName')+brand_info.get('brandCn'),
                        '价格': item.get('tiered', [[None, None, None, None, None]])[-1][-2] if item.get('tiered') else None,
                        '来源': '华秋预定',
                        '编号': item.get('goodsId')
                    })

            if all_data:
                df = pd.DataFrame(all_data)
                try:
                    df = df[COLUMNS_ORDER]
                    df = df[df['型号'].notna()]
                except KeyError as e:
                    print(f"hqsc_order缺少必要列：{e}")
                return df
            else:
                print("hqsc_order未提取到任何数据")
                return None
        else:
            print(f'hqsc_order请求失败，状态码：{response.status_code}')
            return None

    except Exception as e:
        print(f'hqsc_order请求异常：{str(e)}')
        return None


def lcsc_order(keyword):
    url = 'https://overseas.szlcsc.com/overseas/global/search'
    keyword = urllib.parse.quote(urllib.parse.quote(keyword))
    params = {
        'keyword': keyword,
        'pageNumber': 1,
        'noShowSelf': 'false',
        'from': keyword
    }
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
        'Accept': 'application/json',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Referer': 'https://so.szlcsc.com/',
        'Origin': 'https://so.szlcsc.com',
        'Sec-Ch-Ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-site'
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            data = response.json()
            # print(f"lcsc_order返回的json数据：{data}")
            # 保存 data 到文件
            # with open('lcsc_order_data.json', 'w', encoding='utf-8') as f:
            #     json.dump(data, f, ensure_ascii=False, indent=4)
            if data['result'][2]['total'] == 0:
                print("lcsc_order未找到相关商品")
                return None
            all_data = []
            if 'result' in data and 'products' in data['result'][2] :
                goods_list = data['result'][2]['products']
                # print(f"lcsc_order返回的goods_list数据：{goods_list}")
                for item in goods_list:
                    all_data.append({
                        '类目': '',
                        '型号': item.get('productCodeManufacturer'),
                        '品牌': item.get('brandName'),
                        '封装': item.get('selfStandard'),
                        '编号': item.get('productCode'),
                        '描述': item.get('selfParamAll'),
                        '来源': '立创预定',
                        '价格': item.get('tieredPrices', [[None, None, None, None, None]])[-1].get('price') if item.get('tieredPrices') else None,
                    })

            if all_data:
                df = pd.DataFrame(all_data)
                try:
                    df = df[COLUMNS_ORDER]
                    df = df[df['型号'].notna()]
                except KeyError as e:
                    print(f"lcsc_order缺少必要列：{e}")
                return df
            else:
                print("lcsc_order未提取到任何数据")
                return None
        else:
            print(f'lcsc_order请求失败，状态码：{response.status_code}')
            return None

    except Exception as e:
        print(f'lcsc_order请求异常：{str(e)}')
        return None

# 定义全局变量
COLUMNS_ORDER = ['类目','型号','封装','描述','品牌','价格','来源','编号']

# 使用示例
if __name__ == '__main__':
    df0 = lcsc_self('0402 100K 1%')
    if df0 is not None:
        print("\n lcsc_search返回的 DataFrame：")
        print(df0)
    df1=hqsc_self('0402 100K 1%')
    if df1 is not None: 
        print("\n hqchip_search返回的 DataFrame：")
        print(df1)
    # df2=hqsc_sql_get('LK1511B')
    # if df2 is not None:
    #     print("\n hqsc_search_v2返回的 DataFrame：")
    #     print(df2)
    # df3=hqsc_order('LK1511B')
    # if df3 is not None:
    #     print("\n hqsc_order返回的 DataFrame：")
    #     print(df3)
    # df4=lcsc_order('0805 NLCM0805')
    # if df4 is not None:
    #     print("\n hqsc_order返回的 DataFrame：")
    #     print(df4)
