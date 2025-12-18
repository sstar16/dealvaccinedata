
# Ollama 安装和使用指南
# 如果要使用真实的LLM功能，请按照以下步骤操作

echo "================================"
echo "Ollama LLM 环境配置指南"
echo "================================"

echo "
步骤 1: 安装 Ollama
-------------------
# Linux / macOS
curl -fsSL https://ollama.ai/install.sh | sh

# Windows
# 从 https://ollama.ai/install 下载并运行安装程序

# 验证安装
ollama --version
"

echo "
步骤 2: 下载 LLaMA 3.2 模型
-------------------
# 8B参数版本（推荐，速度快）
ollama pull llama3.2

# 或 70B参数版本（更准确，但需要更多资源）
# ollama pull llama3.2:70b
"

echo "
步骤 3: 测试模型
-------------------
# 启动交互式会话
ollama run llama3.2

# 在提示符下输入测试：
# >>> Extract vaccine names from: 'This study evaluates 4CMenB (Bexsero) vaccine'
# >>> 按 Ctrl+D 退出
"

echo "
步骤 4: 安装 Python 客户端
-------------------
pip install ollama
"

echo "
步骤 5: 运行带LLM的数据清洗
-------------------
# 修改 data_cleaning_integration.py 第362行:
# llm_cleaner = LLMEnhancedCleaner(use_real_llm=True)

# 然后运行
python data_cleaning_integration.py
"

echo "
性能建议
-------------------
- GPU: 建议使用NVIDIA GPU，可显著加速推理
- RAM: 8B模型至少需要16GB内存，70B模型需要64GB+
- 批量处理: 将多个记录合并为一次LLM调用以提高效率
"

echo "
故障排除
-------------------
1. 如果Ollama无法启动:
   sudo systemctl start ollama

2. 如果模型下载失败:
   - 检查网络连接
   - 尝试使用代理
   
3. 如果内存不足:
   - 使用更小的模型（如7B）
   - 减少并发处理数量
"

echo "
================================
配置完成后即可体验真实的LLM增强数据清洗！
================================
"
