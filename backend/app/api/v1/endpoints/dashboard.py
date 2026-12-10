
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.ticket import Ticket

router = APIRouter()


@router.get("/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket_query = db.query(Ticket).filter(
        Ticket.organization_id == current_user.organization_id
    )

    # Admin: All organization tickets
    if current_user.role == "admin":
        pass

    # Employee: Only tickets created by this employee
    elif current_user.role == "employee":
        ticket_query = ticket_query.filter(
            Ticket.created_by == current_user.id
        )

    # Support Engineer: Only assigned tickets
    elif current_user.role == "support_engineer":
        ticket_query = ticket_query.filter(
            Ticket.assigned_to == current_user.id
        )

    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view dashboard statistics"
        )

    total_tickets = ticket_query.count()

    open_tickets = ticket_query.filter(
        Ticket.status == "open"
    ).count()

    in_progress_tickets = ticket_query.filter(
        Ticket.status == "in_progress"
    ).count()

    resolved_tickets = ticket_query.filter(
        Ticket.status == "resolved"
    ).count()

    closed_tickets = ticket_query.filter(
        Ticket.status == "closed"
    ).count()

    sla_breaches = ticket_query.filter(
        (Ticket.response_breached == True) |
        (Ticket.resolution_breached == True)
    ).count()

    return {
        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "in_progress_tickets": in_progress_tickets,
        "resolved_tickets": resolved_tickets,
        "closed_tickets": closed_tickets,
        "sla_breaches": sla_breaches
    }
