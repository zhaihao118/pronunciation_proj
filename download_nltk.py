import os
import nltk

# 设置代理
os.environ['http_proxy'] = 'http://127.0.0.1:1080'
os.environ['https_proxy'] = 'http://127.0.0.1:1080'

print("开始下载NLTK数据...")

try:
    # 下载所需的NLTK数据包
    nltk.download('punkt')
    print("✓ punkt 下载完成")
    
    nltk.download('averaged_perceptron_tagger')
    print("✓ averaged_perceptron_tagger 下载完成")
    
    nltk.download('wordnet')
    print("✓ wordnet 下载完成")
    
    nltk.download('cmudict')
    print("✓ cmudict 下载完成")
    
    nltk.download('averaged_perceptron_tagger_eng')
    print("✓ averaged_perceptron_tagger_eng 下载完成")
    
    print("所有NLTK数据下载完成！")
    
except Exception as e:
    print(f"下载失败: {e}")