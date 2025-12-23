#!/usr/bin/env python3
import os
import sys
import logging
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init_database():
    """Инициализация базы данных"""
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_name = os.getenv("DB_NAME")
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    
    # Создаем подключение без выбора базы данных
    admin_engine = create_engine(
        f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/postgres"
    )
    
    try:
        # Создаем базу данных если не существует
        with admin_engine.connect() as conn:
            conn.execute(text("COMMIT"))
            result = conn.execute(
                text(f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'")
            )
            database_exists = result.scalar()
            
            if not database_exists:
                logger.info(f"Creating database {db_name}...")
                conn.execute(text(f"CREATE DATABASE {db_name}"))
                logger.info(f"Database {db_name} created successfully")
            else:
                logger.info(f"Database {db_name} already exists")
        
        # Подключаемся к нашей базе данных
        engine = create_engine(
            f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        )
        
        # Запускаем SQL скрипты
        init_dir = os.path.join(os.path.dirname(__file__), "..", "db", "init")
        sql_files = ["01_tables.sql", "02_triggers.sql", "03_functions.sql", "04_views.sql", "05_indexes.sql"]
        
        with engine.connect() as conn:
            for sql_file in sql_files:
                file_path = os.path.join(init_dir, sql_file)
                if os.path.exists(file_path):
                    logger.info(f"Executing {sql_file}...")
                    with open(file_path, 'r', encoding='utf-8') as f:
                        sql_content = f.read()
                    
                    # Разделяем на отдельные команды
                    commands = sql_content.split(';')
                    for command in commands:
                        command = command.strip()
                        if command:
                            try:
                                conn.execute(text(command))
                            except Exception as e:
                                logger.warning(f"Error executing command in {sql_file}: {e}")
                                continue
                    
                    conn.commit()
                    logger.info(f"{sql_file} executed successfully")
        
        logger.info("Database initialization completed successfully")
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    init_database()