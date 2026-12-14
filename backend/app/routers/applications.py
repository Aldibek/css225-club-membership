from fastapi import APIRouter

from app.deps import CurrentUser, DbSession
from app.schemas.common import Message
from app.schemas.membership import MembershipRead
from app.services import membership_service

router = APIRouter(prefix="/api/applications", tags=["applications"])

ERRORS = {
    401: {"model": Message},
    403: {"model": Message},
    404: {"model": Message},
    409: {"model": Message},
}


@router.post("/{application_id}/approve", response_model=MembershipRead, responses=ERRORS)
def approve(application_id: int, user: CurrentUser, db: DbSession):
    """Leader of the application's club only. Pending -> approved."""
    return membership_service.decide(db, user, application_id, approve=True)


@router.post("/{application_id}/reject", response_model=MembershipRead, responses=ERRORS)
def reject(application_id: int, user: CurrentUser, db: DbSession):
    """Leader of the application's club only. Pending -> rejected."""
    return membership_service.decide(db, user, application_id, approve=False)


@router.post("/{application_id}/cancel", response_model=MembershipRead, responses=ERRORS)
def cancel(application_id: int, user: CurrentUser, db: DbSession):
    """The applicant withdraws their own pending application."""
    return membership_service.cancel(db, user, application_id)
