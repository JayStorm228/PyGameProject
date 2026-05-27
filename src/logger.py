# ROOT/src/logger.py
import os
import logging
from logging.handlers import RotatingFileHandler

def setup_logger(
    name: str = "game_logger",
    logs_dir: str = "logs",
    log_file: str = "game.log",
    level: int = logging.INFO
) -> logging.Logger:
    """
    Инициализирует и настраивает централизованный логгер для проекта.
    Выводит сообщения в консоль и в файл с автоматической ротацией [1].
    """
    # Безопасное создание директории под логи относительно корня ROOT
    if not os.path.exists(logs_dir):
        os.makedirs(logs_dir)

    logger = logging.getLogger(name)

    # Предотвращаем повторное добавление обработчиков при множественных вызовах
    if logger.handlers:
        return logger

    logger.setLevel(level)

    # Единый формат записи: Время [Уровень] (Файл:Строка) - Сообщение
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] (%(filename)s:%(lineno)d) - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 1. Обработчик вывода в консоль
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 2. Обработчик записи в файл с авторотацией (макс. 1 МБ, храним до 3 резервных файлов) [1]
    file_path = os.path.join(logs_dir, log_file)
    file_handler = RotatingFileHandler(
        file_path,
        maxBytes=1_048_576,  # 1 MB
        backupCount=3,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
