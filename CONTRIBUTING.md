# 贡献指南

感谢你对 VoiceCompanion 的关注！以下是参与贡献的指南。

## 开发环境设置

```bash
# 克隆项目
git clone <repo-url>
cd voicecompanion

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# 安装开发依赖
pip install -e ".[full]"
```

## 代码规范

- Python 3.8+
- 所有类和方法必须有完整的 docstring
- 使用类型注解（type hints）
- 遵循 PEP 8 风格
- 使用 logging 标准库记录日志

## 提交 PR

1. Fork 项目
2. 创建特性分支
3. 编写代码和测试
4. 确保所有测试通过
5. 提交 Pull Request

## 测试

```bash
python -m pytest tests/
```
