from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.reports import build_report_summary
from ..services.security import get_current_user

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/summary", response_model=schemas.ReportSummary)
def get_summary(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    return build_report_summary(db)
