from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.import_error import ImportError
from app.schemas.import_error import ImportErrorResponse

router = APIRouter(
    prefix="/import-errors",
    tags=["import-errors"]
)

@router.get("/", response_model=List[ImportErrorResponse])
def get_import_errors(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Получение списка ошибок импорта
    """
    errors = db.query(ImportError).order_by(ImportError.created_at.desc()).offset(skip).limit(limit).all()
    return errors

@router.get("/{error_id}", response_model=ImportErrorResponse)
def get_import_error(
    error_id: int,
    db: Session = Depends(get_db)
):
    """
    Получение конкретной ошибки импорта по ID
    """
    error = db.query(ImportError).filter(ImportError.error_id == error_id).first()
    if not error:
        raise HTTPException(status_code=404, detail="Ошибка импорта не найдена")
    return error

@router.delete("/{error_id}")
def delete_import_error(
    error_id: int,
    db: Session = Depends(get_db)
):
    """
    Удаление ошибки импорта
    """
    error = db.query(ImportError).filter(ImportError.error_id == error_id).first()
    if not error:
        raise HTTPException(status_code=404, detail="Ошибка импорта не найдена")
    
    db.delete(error)
    db.commit()
    return {"message": "Ошибка импорта удалена"}

@router.delete("/")
def clear_all_import_errors(
    db: Session = Depends(get_db)
):
    """
    Очистка всех ошибок импорта
    """
    try:
        db.query(ImportError).delete()
        db.commit()
        return {"message": "Все ошибки импорта удалены"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при очистке: {str(e)}")