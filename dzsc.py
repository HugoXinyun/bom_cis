import requests
from bs4 import BeautifulSoup
import pandas as pd   
import urllib  # 添加缺失的urllib模块导入
import json
import traceback
from urllib.parse import quote
# from utils import df_to_sqlite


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
                ex_param = item.get('standard')+' '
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
                    if item_data.get('result') and item_data['result'].get('param'):  
                        if item_data['result']['param'].get('温度系数'):
                            ex_param +=' '+item_data['result']['param']['温度系数']
                        if item_data['result']['param'].get('工作温度'):
                            ex_param +=' '+ item_data['result']['param']['工作温度']
                        if item_data['result']['param'].get('工作电压'):
                            ex_param +=' '+ item_data['result']['param']['工作电压']
                        if item_data['result']['param'].get('额定电流'):
                            ex_param +=' '+ item_data['result']['param']['额定电流']
                all_data.append({
                    '类目': item.get('catalogName'),
                    '型号': item.get('model'),
                    '封装': item.get('standard'),
                    '描述': f"{item.get('name')} {ex_param}".strip(),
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
                #把df中所有列中的的'（' 替换成'(';'）' 替换成')' ;'µ' 替换成'u'
                df = df.replace({'（': '(', '）': ')', 'µ': 'u'}, regex=True)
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
        # print(f"读取的DataFrame：\n{df.head(10)}")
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
    # df0 = lcsc_self('0402 0.1uF 10%  10V')
    # if df0 is not None:
    #     print("\n lcsc_search返回的 DataFrame：")
    #     print(df0)
    df1=hqsc_self('TF-015-N')
    if df1 is not None: 
        print("\n hqsc_self返回的 DataFrame：")
        print(df1)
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
    df5=cis_self('HY-1100E','cis.xlsx')
    if df5 is not None: 
        print("\n cis_self返回的 DataFrame：")
        print(df5)
        #保存f5到excle文件 cis.xlsx 全部以文本方式保存
        # df5.to_excel('cis.xlsx', index=False)
