import requests
from bs4 import BeautifulSoup
import pandas as pd   
import urllib  # 添加缺失的urllib模块导入
import json
import traceback
from urllib.parse import quote
# from utils import df_to_sqlite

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

def hqsc_self2(keyword):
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
            # # #保存 soup 到文件
            # with open('soup_content.html', 'w', encoding='utf-8') as f:
            #     f.write(str(soup))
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
            # with open('result_data.json', 'w', encoding='utf-8') as f:
            #     json.dump(result_data, f, ensure_ascii=False, indent=4)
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
    encoded_keyword = quote(keyword)
    params = {
        'keyword': encoded_keyword,
        'pageNumber': 1,
    }
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Referer': 'https://m.szlcsc.com/',
        'Origin': 'https://m.szlcsc.com',
        'Sec-Ch-Ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0',
        'x-lc-source': 'h5'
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
            # 保存返回的JSON数据到文件
            # with open('lcsc_order_response.json', 'w', encoding='utf-8') as f:
            #     json.dump(data, f, ensure_ascii=False, indent=4)    
            # print(f"lcsc_order返回的json数据：{data}")
            # 适配新的JSON结构
            if not data.get('result') or not isinstance(data['result'], list):
                print("lcsc_order未找到相关商品")
                return None
            all_data = []
            for provider in data['result']:
                products = provider.get('products', [])
                for item in products:
                    # 价格优先取 tieredPrices 最后一档
                    price = None
                    if item.get('tieredPrices'):
                        price = item['tieredPrices'][-1].get('price')
                    # 描述优先取 selfProductIntro，否则取 productDesc
                    desc = item.get('selfParamAll') or item.get('selfProductIntro')
                    # 型号优先取 productCodeManufacturer，否则 productCodeProvider
                    model = item.get('productCodeManufacturer') or item.get('productCodeProvider')
                    # 封装优先取 selfStandard，否则 encapsulationModel
                    standard = item.get('selfStandard') or item.get('encapsulationModel')
                    all_data.append({
                        '类目': None,  # 新结构无类目字段，留空
                        '型号': model,
                        '封装': standard,
                        '描述': desc,
                        '品牌': item.get('brandName'),
                        '价格': price,
                        '来源': '立创预定',
                        '编号': item.get('productCode'),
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
def lcsc_self(keyword):
    url = 'https://so.szlcsc.com/phone/p/product/search'
    encoded_keyword = quote(keyword)
    params = {
        'keyword': encoded_keyword,
        'pageSize': 10,
        'currPage': 1,
        'sort': 0
    }
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Referer': 'https://m.szlcsc.com/',
        'Origin': 'https://m.szlcsc.com',
        'Sec-Ch-Ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0',
        'x-lc-source': 'h5'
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
            if not data.get('result') or not data['result'].get('productList'):
                print("lcsc_order未找到相关商品")
                return None
            goods_list = data['result']['productList']
            all_data = []
            for item in goods_list:
                # 价格优先取 priceDiscount.priceList 最后一档
                price = None
                price_discount = item.get('priceDiscount')
                if price_discount and price_discount.get('priceList'):
                    price = price_discount['priceList'][-1].get('price')
                else:
                    # 如果没有折扣价格，尝试取 priceList 最后一档
                    id = item.get('productSignId')
                    url= f'https://item.szlcsc.com/phone/p/{id}'
                    response = requests.get(url, headers=headers, timeout=10)
                    if response.status_code == 200:
                        item_data = response.json()
                        if item_data.get('result') and item_data['result'].get('priceList'):
                            price = item_data['result']['priceList'][-1].get('price')
                        else:
                            print(f"lcsc_order未找到价格信息，商品编号：{id}")
                all_data.append({
                    '类目': item.get('catalogName'),
                    '型号': item.get('model'),
                    '封装': item.get('standard'),
                    '描述': item.get('name'),
                    '品牌': item.get('brandName'),
                    '价格': price,
                    '来源': '立创自营',
                    '编号': item.get('code'),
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


def hqsc_self(keyword):
    url = 'https://m.hqchip.com/ajax/search.html'
    encoded_keyword = quote(keyword)
    params = {
        'keyword': encoded_keyword,
    }
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Referer': 'https://m.hqchip.com/search/',
        'Origin': 'https://m.hqchip.com',
        'Sec-Ch-Ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0',
        'x-lc-source': 'h5'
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
            #data保存到文件
            # with open('hqchip_search_result.json', 'w', encoding='utf-8') as file:
            #     json.dump(data, file, ensure_ascii=False, indent=4)
            all_data = []
            pd_list = data.get('PD', [])
            for item in pd_list:
                # 价格优先取 TieredPrice 最后一档
                price = None
                if item.get('TieredPrice'):
                    price = item['TieredPrice'][-1][1]
                # 型号
                model = item.get('ModelName') or item.get('goods_name')
                # 封装
                encap = item.get('encap') or item.get('encapNorm') or (item.get('attr', {}).get('封装/外壳'))
                # 描述
                desc = item.get('Desc') or item.get('goods_desc')
                # 品牌
                brand = item.get('brand_name') or (item.get('SelfBrand', {}).get('brand_name')) or item.get('BrandName')
                # 类目
                category = item.get('cat_name') or item.get('cat_name1') or item.get('cat_name2') or item.get('GoodsSn')
                # 编号
                code = item.get('erpGoodsSn') or item.get('goodsNo') or item.get('goods_no')
                all_data.append({
                    '类目': category,
                    '型号': model,
                    '封装': encap,
                    '描述': desc,
                    '品牌': brand,
                    '价格': price,
                    '来源': '华秋自营',
                    '编号': code,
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

def cis_self(keyword,xlsx_path):
    """
    从指定的Excel文件中读取数据，并根据关键词进行筛选。
    
    参数:
    keyword (str): 用于筛选的关键词。
    xlsx_path (str): Excel文件的路径。
    
    返回:
    pd.DataFrame: 筛选后的DataFrame，包含指定列。
    """
    try:
        df = pd.read_excel(xlsx_path, dtype=str)
        # 筛选包含关键词的行
        filtered_df = df[df.apply(lambda row: row.astype(str).str.contains(keyword, case=False).any(), axis=1)]
        # 只保留指定列
        filtered_df = filtered_df[COLUMNS_ORDER]
        return filtered_df
    except Exception as e:
        print(f"cis_self函数异常：{e}")
        return None

# 定义全局变量
COLUMNS_ORDER = ['类目','型号','封装','描述','品牌','价格','来源','编号']

if __name__ == '__main__':
    # df0 = lcsc_self('0402 100K 1%')
    # if df0 is not None:
    #     print("\n lcsc_search返回的 DataFrame：")
    #     print(df0)
    # df1=hqsc_self('0402 100K 1%')
    # if df1 is not None: 
    #     print("\n hqchip_search返回的 DataFrame：")
    #     print(df1)
    # df2=hqsc_sql_get('LK1511B')
    # if df2 is not None:
    #     print("\n hqsc_search_v2返回的 DataFrame：")
    #     print(df2)
    # df3=hqsc_order('LK1511B')
    # if df3 is not None:
    #     print("\n hqsc_order返回的 DataFrame：")
    #     print(df3)
    # df4=lcsc_self('1kΩ@100MHz 0402 磁珠')
    # if df4 is not None:
    #     print("\n lcsc_order DataFrame：")
    #     print(df4)
    # df4=hqsc_self('FPC 0.5-30 LT')
    # if df4 is not None:
    #     print("\n hqsc_self DataFrame：")
    #     print(df4)
    #     #保存f4到excle文件 cis.xlsx 全部以文本方式保存

    #     df4.to_excel('cis.xlsx', index=False)
    df5=cis_self('TCS7191CB_MH','cis.xlsx')
    if df5 is not None: 
        print("\n cis_self返回的 DataFrame：")
        print(df5)
        #保存f5到excle文件 cis.xlsx 全部以文本方式保存
        # df5.to_excel('cis.xlsx', index=False)
