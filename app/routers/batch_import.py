from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
import csv
import io
import json
import logging
from typing import List, Dict, Any
from decimal import Decimal
from datetime import datetime
import tempfile
import os

from app.database import get_db
from app.models.import_error import ImportError
from app.schemas.batch_import import (
    BatchImportRequest, 
    BatchImportResponse, 
    BatchImportTemplateResponse
)

router = APIRouter(
    prefix="/batch-import",
    tags=["batch-import"]
)

logger = logging.getLogger(__name__)

# Маппинг типов данных для валидации
TYPE_VALIDATORS = {
    "integer": lambda x: int(x) if x and str(x).strip() != "" else None,
    "decimal": lambda x: Decimal(str(x)) if x and str(x).strip() != "" else None,
    "string": lambda x: str(x) if x is not None else None,
    "boolean": lambda x: str(x).lower() in ["true", "1", "yes", "y", "t"] if x else False,
    "timestamp": lambda x: datetime.fromisoformat(str(x)) if x and str(x).strip() != "" else None,
    "date": lambda x: datetime.strptime(str(x), "%Y-%m-%d").date() if x and str(x).strip() != "" else None,
}

def validate_value(value: Any, expected_type: str) -> tuple:
    """
    Валидация значения по типу данных
    Возвращает (валидное значение, ошибка если есть)
    """
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return None, None
    
    try:
        validator = TYPE_VALIDATORS.get(expected_type.lower())
        if validator:
            return validator(value), None
        else:
            return str(value), None
    except ValueError as e:
        return None, f"Неверный формат для типа {expected_type}: {str(e)}"
    except Exception as e:
        return None, f"Ошибка преобразования: {str(e)}"

def get_table_info(db: Session, table_name: str) -> Dict[str, Dict[str, Any]]:
    """
    Получение информации о таблице: колонки, типы данных, ограничения
    """
    table_info = {}
    
    # Получаем информацию о колонках
    query = text("""
        SELECT 
            column_name,
            data_type,
            is_nullable,
            column_default,
            character_maximum_length
        FROM information_schema.columns
        WHERE table_name = :table_name
        ORDER BY ordinal_position
    """)
    
    result = db.execute(query, {"table_name": table_name}).fetchall()
    
    for row in result:
        column_name = row.column_name
        data_type = row.data_type
        
        # Преобразуем типы PostgreSQL в наши валидаторы
        type_mapping = {
            'integer': 'integer',
            'bigint': 'integer',
            'smallint': 'integer',
            'numeric': 'decimal',
            'decimal': 'decimal',
            'real': 'decimal',
            'double precision': 'decimal',
            'character varying': 'string',
            'text': 'string',
            'varchar': 'string',
            'boolean': 'boolean',
            'timestamp without time zone': 'timestamp',
            'timestamp with time zone': 'timestamp',
            'date': 'date',
        }
        
        expected_type = type_mapping.get(data_type, 'string')
        
        table_info[column_name] = {
            "data_type": expected_type,
            "is_nullable": row.is_nullable == 'YES',
            "has_default": row.column_default is not None,
            "required": not (row.is_nullable == 'YES' or row.column_default is not None),
            "max_length": row.character_maximum_length
        }
    
    # Получаем информацию об ограничениях UNIQUE
    unique_query = text("""
        SELECT 
            kcu.column_name,
            tc.constraint_type
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
        WHERE tc.table_name = :table_name
            AND tc.constraint_type IN ('PRIMARY KEY', 'UNIQUE')
        ORDER BY kcu.ordinal_position
    """)
    
    unique_result = db.execute(unique_query, {"table_name": table_name}).fetchall()
    
    for row in unique_result:
        if row.column_name in table_info:
            table_info[row.column_name]["is_unique"] = True
    
    return table_info

def validate_csv_row(row: Dict[str, Any], table_info: Dict[str, Dict], row_num: int) -> tuple:
    """
    Валидация строки CSV
    Возвращает (валидированные данные, список ошибок)
    """
    validated_data = {}
    errors = []
    
    # Проверяем обязательные поля
    for column, info in table_info.items():
        if info["required"] and (column not in row or row[column] is None or str(row[column]).strip() == ""):
            errors.append(f"Строка {row_num}: Отсутствует обязательное поле '{column}'")
    
    # Валидируем каждое поле
    for column, value in row.items():
        if column not in table_info:
            # Игнорируем лишние поля
            continue
            
        column_info = table_info[column]
        
        # Проверяем NULL для не-NULL полей
        if (not column_info["is_nullable"] and not column_info["has_default"] and 
            (value is None or (isinstance(value, str) and value.strip() == ""))):
            errors.append(f"Строка {row_num}: Поле '{column}' не может быть пустым")
            continue
        
        # Проверяем максимальную длину для строк
        if (column_info["max_length"] and value and isinstance(value, str) and 
            len(value) > column_info["max_length"]):
            errors.append(f"Строка {row_num}: Поле '{column}' превышает максимальную длину "
                         f"{column_info['max_length']} символов")
            continue
        
        # Валидируем значение по типу
        if value is not None and (not isinstance(value, str) or str(value).strip() != ""):
            validated_value, error = validate_value(value, column_info["data_type"])
            if error:
                errors.append(f"Строка {row_num}: Поле '{column}' - {error}")
            else:
                validated_data[column] = validated_value
        elif value is None or (isinstance(value, str) and value.strip() == ""):
            # Пустое значение для nullable поля
            if column_info["is_nullable"] or column_info["has_default"]:
                validated_data[column] = None
            else:
                errors.append(f"Строка {row_num}: Поле '{column}' не может быть пустым")
    
    return validated_data, errors

def insert_batch_data(db: Session, table_name: str, data: List[Dict[str, Any]], 
                      file_name: str, row_offset: int = 0) -> tuple:
    """
    Вставка данных пачкой с обработкой ошибок
    Возвращает (успешно вставлено, ошибки)
    """
    success_count = 0
    all_errors = []
    batch_size = 50  # Меньший размер для лучшего контроля
    
    for i in range(0, len(data), batch_size):
        batch = data[i:i+batch_size]
        batch_errors = []
        
        try:
            # Подготавливаем данные для массовой вставки
            if not batch:
                continue
                
            columns = list(batch[0].keys())
            placeholders = ', '.join([f":{col}" for col in columns])
            column_names = ', '.join(columns)
            
            insert_query = text(f"""
                INSERT INTO {table_name} ({column_names})
                VALUES ({placeholders})
            """)
            
            # Выполняем вставку построчно для лучшего контроля ошибок
            for j, row_data in enumerate(batch):
                try:
                    # Преобразуем Decimal для PostgreSQL
                    processed_row = {}
                    for key, value in row_data.items():
                        if isinstance(value, Decimal):
                            processed_row[key] = float(value)
                        else:
                            processed_row[key] = value
                    
                    db.execute(insert_query, processed_row)
                    success_count += 1
                    
                except IntegrityError as e:
                    # Ошибка целостности (UNIQUE, FOREIGN KEY и т.д.)
                    error_msg = str(e.orig).split('\n')[0]
                    actual_row_num = row_offset + i + j + 2  # +2 для заголовка и 1-базированного счета
                    
                    # Извлекаем более понятное сообщение
                    if "unique constraint" in error_msg.lower():
                        error_msg = "Нарушение уникальности (дублирующееся значение)"
                    elif "foreign key constraint" in error_msg.lower():
                        error_msg = "Нарушение внешнего ключа (несуществующая ссылка)"
                    elif "check constraint" in error_msg.lower():
                        error_msg = "Нарушение проверочного ограничения (недопустимое значение)"
                    
                    batch_errors.append(f"Строка {actual_row_num}: {error_msg}")
                    
                    # Сохраняем ошибку в таблицу
                    import_error = ImportError(
                        file_name=file_name,
                        row_data=row_data,
                        error_message=error_msg
                    )
                    db.add(import_error)
                    
                except Exception as e:
                    error_msg = str(e).split('\n')[0]
                    actual_row_num = row_offset + i + j + 2
                    batch_errors.append(f"Строка {actual_row_num}: {error_msg}")
                    
                    import_error = ImportError(
                        file_name=file_name,
                        row_data=row_data,
                        error_message=error_msg
                    )
                    db.add(import_error)
            
            # Коммитим после каждого батча
            if batch_errors:
                # Если были ошибки в этом батче, откатываем только этот батч
                db.rollback()
                all_errors.extend(batch_errors)
            else:
                db.commit()
                
        except Exception as e:
            db.rollback()
            error_msg = f"Ошибка при вставке батча строк {i+1}-{i+len(batch)}: {str(e)}"
            all_errors.append(error_msg)
            logger.error(error_msg, exc_info=True)
    
    return success_count, all_errors

@router.post("/", response_model=BatchImportResponse)
async def batch_import(
    table_name: str = Form(..., description="Название таблицы для импорта"),
    file: UploadFile = File(..., description="CSV файл с данными"),
    db: Session = Depends(get_db)
):
    """
    Массовая загрузка данных из CSV файла
    
    Поддерживаемые таблицы: users, cars, addresses, trips, bookings, payments, reviews
    
    📁 Загрузите CSV файл с заголовками в первой строке
    """
    SUPPORTED_TABLES = ["users", "cars", "addresses", "trips", "bookings", "payments", "reviews"]
    
    try:
        # 1. Проверка таблицы
        if table_name not in SUPPORTED_TABLES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Неподдерживаемая таблица",
                    "message": f"Таблица '{table_name}' не поддерживается.",
                    "supported_tables": SUPPORTED_TABLES
                }
            )
        
        # 2. Проверка файла
        if not file.filename.endswith('.csv'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Неверный формат файла",
                    "message": "Поддерживаются только CSV файлы.",
                    "received_file": file.filename
                }
            )
        
        # 3. Чтение и парсинг CSV файла
        try:
            content = await file.read()
            content_str = content.decode('utf-8')
            
            # Используем временный файл для чтения CSV
            csv_file = io.StringIO(content_str)
            
            # Определяем разделитель
            sample = content_str[:1024]
            dialect = csv.Sniffer().sniff(sample)
            
            csv_reader = csv.DictReader(csv_file, dialect=dialect)
            
            # Проверяем, что файл не пустой
            if csv_reader.fieldnames is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "error": "Пустой файл",
                        "message": "CSV файл пустой или не содержит заголовков."
                    }
                )
            
            # Читаем все строки
            rows = list(csv_reader)
            if not rows:
                return BatchImportResponse(
                    total_records=0,
                    success_count=0,
                    error_count=0,
                    errors=["Файл не содержит данных (только заголовки)"],
                    file_name=file.filename
                )
                
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Кодировка файла",
                    "message": "Файл должен быть в кодировке UTF-8."
                }
            )
        except csv.Error as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Ошибка формата CSV",
                    "message": f"Некорректный формат CSV файла: {str(e)}"
                }
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Ошибка чтения файла",
                    "message": f"Не удалось прочитать файл: {str(e)}"
                }
            )
        
        # 4. Получаем информацию о таблице
        try:
            table_info = get_table_info(db, table_name)
            if not table_info:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "error": "Таблица не найдена",
                        "message": f"Таблица '{table_name}' не найдена в базе данных."
                    }
                )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "error": "Ошибка базы данных",
                    "message": f"Ошибка при получении информации о таблице: {str(e)}"
                }
            )
        
        # 5. Валидация всех строк
        validated_data = []
        validation_errors = []
        
        for i, row in enumerate(rows):
            # Конвертируем все значения в строки для единообразия
            processed_row = {}
            for key, value in row.items():
                if value is None or (isinstance(value, str) and value.strip() == ""):
                    processed_row[key] = None
                else:
                    processed_row[key] = str(value).strip()
            
            row_data, errors = validate_csv_row(processed_row, table_info, i + 2)  # +2 для заголовка
            
            if errors:
                validation_errors.extend(errors)
                
                # Сохраняем ошибки валидации в базу
                for error in errors:
                    import_error = ImportError(
                        file_name=file.filename,
                        row_data=row,
                        error_message=error
                    )
                    db.add(import_error)
            elif row_data:
                validated_data.append(row_data)
        
        # Если есть ошибки валидации, коммитим их и возвращаем
        if validation_errors:
            try:
                db.commit()
            except:
                db.rollback()
            
            return BatchImportResponse(
                total_records=len(rows),
                success_count=0,
                error_count=len(validation_errors),
                errors=validation_errors[:50],  # Ограничиваем вывод ошибок
                file_name=file.filename
            )
        
        # 6. Вставка данных
        try:
            success_count, insertion_errors = insert_batch_data(
                db, table_name, validated_data, 
                file.filename
            )
            
            # Коммитим оставшиеся операции (ошибки уже сохранены)
            db.commit()
            
            # Формируем ответ
            response = BatchImportResponse(
                total_records=len(rows),
                success_count=success_count,
                error_count=len(insertion_errors),
                errors=insertion_errors[:50],
                file_name=file.filename
            )
            
            # Логируем результат
            logger.info(f"Batch import completed: {success_count} successes, "
                       f"{len(insertion_errors)} errors for table {table_name}")
            
            return response
                
        except Exception as e:
            db.rollback()
            logger.error(f"Ошибка при вставке данных: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "error": "Ошибка при вставке данных",
                    "message": f"Не удалось загрузить данные: {str(e)}"
                }
            )
            
    except HTTPException:
        # Перебрасываем HTTP исключения как есть
        raise
    except Exception as e:
        logger.error(f"Непредвиденная ошибка в batch_import: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Внутренняя ошибка сервера",
                "message": f"Произошла непредвиденная ошибка: {str(e)}"
            }
        )

@router.get("/supported-tables")
def get_supported_tables():
    """
    Получение списка поддерживаемых таблиц для импорта
    """
    return {
        "supported_tables": [
            "users", "cars", "addresses", "trips", "bookings", "payments", "reviews"
        ],
        "description": "Все таблицы поддерживают импорт данных в формате CSV",
        "required_format": "CSV с заголовками в первой строке, UTF-8 кодировка",
        "max_file_size": "10MB"
    }

@router.get("/template/{table_name}", response_model=BatchImportTemplateResponse)
def get_csv_template(table_name: str, db: Session = Depends(get_db)):
    """
    Получение шаблона CSV для указанной таблицы
    
    Скачайте шаблон, заполните данными и загрузите через POST /api/batch-import/
    """
    SUPPORTED_TABLES = ["users", "cars", "addresses", "trips", "bookings", "payments", "reviews"]
    
    if table_name not in SUPPORTED_TABLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Неподдерживаемая таблица",
                "message": f"Таблица '{table_name}' не поддерживается.",
                "supported_tables": SUPPORTED_TABLES
            }
        )
    
    # Получаем информацию о колонках
    try:
        table_info = get_table_info(db, table_name)
        
        if not table_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": "Таблица не найдена",
                    "message": f"Таблица '{table_name}' не найдена в базе данных."
                }
            )
        
        # Формируем заголовки CSV (исключаем автоматические поля)
        headers = []
        descriptions = []
        example_data = {}
        
        for column, info in table_info.items():
            if column in ["created_at", "updated_at", "profile_id", "log_id", "error_id"]:
                continue  # Пропускаем автоматические и технические поля
            
            # Определяем, обязательное ли поле
            if info["required"]:
                requirement = " (ОБЯЗАТЕЛЬНОЕ)"
            else:
                requirement = " (опциональное)"
            
            # Формируем описание
            desc = f"{column}{requirement} - тип: {info['data_type']}"
            if info.get('max_length'):
                desc += f", макс. длина: {info['max_length']}"
            if info.get('is_unique'):
                desc += ", уникальное"
            
            headers.append(column)
            descriptions.append(desc)
            
            # Генерируем примеры данных
            if column == "email":
                example_data[column] = "user@example.com"
            elif column == "phone":
                example_data[column] = "+79161234567"
            elif "password" in column:
                example_data[column] = "secure_password123"
            elif "price" in column or "amount" in column:
                example_data[column] = "1000.50"
            elif "rating" in column:
                example_data[column] = "4.5"
            elif "date" in column or "time" in column:
                example_data[column] = "2024-01-15"
            elif "is_" in column or column == "is_active" or column == "is_driver":
                example_data[column] = "true"
            elif column.endswith("_id"):
                example_data[column] = "1"
            elif column == "capacity":
                example_data[column] = "4"
            elif column == "comfort_level":
                example_data[column] = "comfort"
            elif column == "trip_status":
                example_data[column] = "scheduled"
            elif column == "booking_status":
                example_data[column] = "confirmed"
            elif column == "payment_status":
                example_data[column] = "completed"
            elif column == "payment_method":
                example_data[column] = "card"
            elif column == "role":
                example_data[column] = "driver"
            elif column == "address_type":
                example_data[column] = "home"
            elif column == "country":
                example_data[column] = "Россия"
            elif column == "city":
                example_data[column] = "Москва"
            elif column == "make":
                example_data[column] = "Toyota"
            elif column == "model":
                example_data[column] = "Camry"
            elif column == "license_plate":
                example_data[column] = "А123БВ77"
            elif column == "color":
                example_data[column] = "Черный"
            elif column == "year":
                example_data[column] = "2023"
            elif column == "first_name":
                example_data[column] = "Иван"
            elif column == "last_name":
                example_data[column] = "Иванов"
            elif column == "username":
                example_data[column] = "ivanov"
            elif column == "transaction_id":
                example_data[column] = "TRX123456789"
            elif column == "comment" or column == "description" or column == "bio":
                example_data[column] = "Пример текста"
            elif column == "latitude":
                example_data[column] = "55.7558"
            elif column == "longitude":
                example_data[column] = "37.6173"
            elif column == "postal_code":
                example_data[column] = "101000"
            else:
                example_data[column] = "пример"
        
        # Создаем CSV с заголовками и примером
        import io
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=headers)
        writer.writeheader()
        writer.writerow(example_data)
        
        csv_content = output.getvalue()
        
        return BatchImportTemplateResponse(
            table_name=table_name,
            headers=headers,
            descriptions=descriptions,
            csv_template=csv_content,
            example_data=example_data
        )
        
    except Exception as e:
        logger.error(f"Ошибка при генерации шаблона: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Ошибка генерации шаблона",
                "message": f"Не удалось сгенерировать шаблон: {str(e)}"
            }
        )

@router.get("/download-template/{table_name}")
def download_csv_template(table_name: str, db: Session = Depends(get_db)):
    """
    Скачивание шаблона CSV файла для указанной таблицы
    """
    try:
        template_response = get_csv_template(table_name, db)
        
        # Создаем файл для скачивания
        from fastapi.responses import StreamingResponse
        
        csv_content = template_response.csv_template
        csv_bytes = csv_content.encode('utf-8')
        
        return StreamingResponse(
            io.BytesIO(csv_bytes),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename={table_name}_template.csv",
                "Content-Type": "text/csv; charset=utf-8"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Ошибка при создании файла",
                "message": f"Не удалось создать файл для скачивания: {str(e)}"
            }
        )