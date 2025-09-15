import requests
import json

def test_api():
    base_url = "http://127.0.0.1:5000"
    
    # 测试 /pronounce/hello 端点
    try:
        print("正在测试 /pronounce/hello 端点...")
        response = requests.get(f"{base_url}/pronounce/hello")
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("响应数据:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(f"错误: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("连接错误: Flask应用可能没有运行")
    except Exception as e:
        print(f"测试失败: {e}")

    # 测试其他单词
    test_words = ["world", "python", "test"]
    for word in test_words:
        try:
            print(f"\n正在测试单词: {word}")
            response = requests.get(f"{base_url}/pronounce/{word}")
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"单词: {data.get('word', 'N/A')}")
                print(f"ARPAbet: {data.get('arpabet', 'N/A')}")
                print(f"IPA: {data.get('ipa', 'N/A')}")
                print(f"有音频: {'是' if data.get('audio') else '否'}")
            else:
                print(f"错误: {response.text}")
                
        except Exception as e:
            print(f"测试单词 {word} 失败: {e}")

if __name__ == "__main__":
    test_api()