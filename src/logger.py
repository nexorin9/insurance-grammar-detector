"""
日志模块
实现统一的日志记录功能
"""

import logging
import sys
from pathlib import Path
from datetime import datetime


class Logger:
    """日志记录器"""

    LEVELS = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR
    }

    def __init__(self, name='insurance_grammar_detector', log_dir=None, log_level='INFO'):
        self.name = name
        self.logger = logging.getLogger(name)
        self.logger.setLevel(self.LEVELS.get(log_level, logging.INFO))

        # 清除已有的处理器
        self.logger.handlers = []

        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.LEVELS.get(log_level, logging.INFO))
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

        # 文件处理器（可选）
        if log_dir:
            self.log_dir = Path(log_dir)
            self.log_dir.mkdir(parents=True, exist_ok=True)

            log_file = self.log_dir / f"{name}_{datetime.now().strftime('%Y%m%d')}.log"
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(self.LEVELS.get(log_level, logging.INFO))
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

    def debug(self, message, **kwargs):
        self.logger.debug(message, extra=kwargs)

    def info(self, message, **kwargs):
        self.logger.info(message, extra=kwargs)

    def warning(self, message, **kwargs):
        self.logger.warning(message, extra=kwargs)

    def error(self, message, **kwargs):
        self.logger.error(message, extra=kwargs)

    def format_error(self, error):
        """格式化错误信息"""
        if isinstance(error, Exception):
            return f"{type(error).__name__}: {str(error)}"
        return str(error)


def get_logger(name='insurance_grammar_detector', **kwargs):
    """获取日志记录器实例"""
    return Logger(name, **kwargs)