"""
错误处理模块
定义统一的异常类
"""

class InsuranceGrammarError(Exception):
    """基础异常类"""
    def __init__(self, message, code=None, details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}

    def __str__(self):
        if self.code:
            return f"[{self.code}] {self.message}"
        return self.message


class DataFormatError(InsuranceGrammarError):
    """数据格式错误"""
    pass


class RuleGenerationError(InsuranceGrammarError):
    """规则生成错误"""
    pass


class ValidationError(InsuranceGrammarError):
    """验证错误"""
    pass


class ConfigError(InsuranceGrammarError):
    """配置错误"""
    pass