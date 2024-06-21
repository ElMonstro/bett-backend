import logging


class AppLogger:
    """A higher-level abstraction over Python's logging module, providing a simplified
    and customizable logging interface.

    Attributes:
        _level (int): Default logging level (e.g., logging.INFO).
        _format (str): Default format for log messages.
        _handler (logging.Handler): Default log message handler.

    Args:
        name (str): Name of the logger, typically the module's __name__.
        level (int, optional): Logging level, defaults to logging.INFO if not specified.
        log_format (str, optional): Format string for log messages.
        handler (logging.Handler, optional): Log message handler.

    Methods:
        info, debug, warning, error, critical:
            Functions for logging messages at respective levels.
    """

    _level = logging.INFO
    _format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    _handler = logging.StreamHandler()
    _initkwargs = {"exc_info": 1, "stack_info": False, "stacklevel": 1}

    def __init__(self, name, level=None, handler=None, log_format=None):
        """Initialize Logger instance with a given name, level, format, and handler."""
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level or self._level)
        self.handler = handler or self._handler
        self.formatter = logging.Formatter(log_format or self._format)
        self.handler.setFormatter(self.formatter)
        self.logger.addHandler(self.handler)

    def debug(self, message):
        """Logs a 'debug' level message."""
        self.logger.debug(message, **self._initkwargs)

    def info(self, message):
        """Logs an 'info' level message."""
        self.logger.info(message)

    def warning(self, message):
        """Logs a 'warning' level message."""
        self.logger.warning(message, **self._initkwargs)

    def error(self, message):
        """Logs an 'error' level message."""
        self.logger.error(message, **self._initkwargs)

    def critical(self, message):
        """Logs a 'critical' level message."""
        self.logger.critical(message, **self._initkwargs)

    def exception(self, message):
        """Logs an 'error' level message, including traceback information."""
        self.logger.exception(message, **self._initkwargs)
