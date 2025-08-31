import os
import json
import requests
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import config

load_dotenv()

app = Flask(__name__)

def parse_expense(text):
    """
    解析消费记录文本，提取商品、金额和类别信息
    
    Args:
        text (str): 消费记录文本，例如 "昨天用美团外卖点了份麦当劳，花了45.5元"
    
    Returns:
        dict: 包含 item, amount, category 字段的字典
    """
    # 检查API密钥
    api_key = os.getenv('DOUBAO_API_KEY') or config.DOUBAO_API_KEY
    print(f"API密钥: {api_key[:10]}..." if api_key else "API密钥未设置")  # 调试信息
    
    if not api_key:
        raise ValueError("请设置API密钥")
    
    # 豆包API配置
    doubao_url = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    # 构建prompt
    prompt = f"""
请分析以下消费记录文本，提取核心信息并以JSON格式返回。

消费记录：{text}

请提取以下信息：
1. item: 商品或服务名称
2. amount: 消费金额（必须是数字，不要包含货币符号）
3. category: 消费类别（如：餐饮、交通、购物、娱乐、医疗、教育、其他）

要求：
- 必须返回有效的JSON格式
- amount必须是数字类型
- category必须是中文类别名称
- 如果无法确定类别，使用"其他"

示例输出格式：
{{
    "item": "麦当劳套餐",
    "amount": 45.5,
    "category": "餐饮"
}}

请直接返回JSON字符串，不要包含其他说明文字：
"""
    
    try:
        # 调用豆包API
        payload = {
            "model": "doubao-seed-1-6-250615",
            "messages": [
                {"role": "system", "content": "你是一个专业的消费记录解析助手，能够准确提取消费信息并以JSON格式返回。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1,  # 低温度确保输出一致性
            "max_tokens": 200
        }
        
        response = requests.post(doubao_url, headers=headers, json=payload)
        response.raise_for_status()  # 检查HTTP错误
        
        # 获取AI响应
        response_data = response.json()
        ai_response = response_data['choices'][0]['message']['content'].strip()
        
        # 尝试解析JSON
        try:
            result = json.loads(ai_response)
            
            # 验证必要字段
            required_fields = ['item', 'amount', 'category']
            for field in required_fields:
                if field not in result:
                    raise ValueError(f"AI响应缺少必要字段: {field}")
            
            # 确保amount是数字
            if not isinstance(result['amount'], (int, float)):
                raise ValueError("金额必须是数字类型")
            
            return result
            
        except json.JSONDecodeError as e:
            raise ValueError(f"AI响应不是有效的JSON格式: {e}")
            
    except Exception as e:
        raise Exception(f"调用豆包API时出错: {e}")

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/test')
def test():
    return "Flask应用运行正常！"

@app.route('/process', methods=['POST'])
def process_expense():
    """
    处理消费记录解析请求
    """
    try:
        # 获取请求数据
        data = request.get_json()
        print(f"收到的请求数据: {data}")  # 调试信息
        
        if not data or 'text' not in data:
            print("错误: 缺少文本数据")  # 调试信息
            return jsonify({'error': '缺少文本数据'}), 400
        
        expense_text = data['text']
        print(f"消费文本: {expense_text}")  # 调试信息
        
        if not expense_text.strip():
            print("错误: 文本不能为空")  # 调试信息
            return jsonify({'error': '文本不能为空'}), 400
        
        # 调用parse_expense函数解析消费记录
        print("开始解析消费记录...")  # 调试信息
        result = parse_expense(expense_text)
        print(f"解析结果: {result}")  # 调试信息
        
        # 返回解析结果
        return jsonify(result)
        
    except ValueError as e:
        print(f"ValueError: {e}")  # 调试信息
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        print(f"Exception: {e}")  # 调试信息
        return jsonify({'error': f'处理失败: {str(e)}'}), 500

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('error.html', 
                         error_title='服务器内部错误',
                         error_message='抱歉，服务器出现了问题。请稍后重试。'), 500

if __name__ == '__main__':
    # 检查API密钥
    api_key = os.getenv('DOUBAO_API_KEY') or config.DOUBAO_API_KEY
    if api_key:
        print(f"API密钥已设置: {api_key[:10]}...")
    else:
        print("警告: API密钥未设置")
    
    app.run(debug=True, host='0.0.0.0', port=8080) 