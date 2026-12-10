
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.schemas.ticket import TicketAssign
import uuid
from app.models.ticket_event import TicketEvent
from app.schemas.ticket import TicketEventResponse
from app.services.audit_service import create_audit_log
from app.db.session import get_db
from app.models.ticket import Ticket
from app.models.ticket_comment import TicketComment
from app.models.user import User
from app.services.sla_service import calculate_sla_deadlines
from datetime import datetime, timezone
from app.schemas.ticket import (
    TicketCreate,
    TicketResponse,
    TicketUpdate,
    TicketCommentCreate,
    TicketCommentResponse
)

from app.api.deps import get_current_user, require_roles

router = APIRouter()


def get_accessible_ticket(ticket_id, db, current_user):
    # Validate ticket ID
    try:
        ticket_uuid = uuid.UUID(str(ticket_id))
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid ticket ID"
        )

    query = db.query(Ticket).filter(
        Ticket.id == ticket_uuid,
        Ticket.organization_id == current_user.organization_id
    )

    if current_user.role == "admin":
        pass

    elif current_user.role == "support_engineer":
        query = query.filter(
            Ticket.assigned_to == current_user.id
        )

    elif current_user.role == "employee":
        query = query.filter(
            Ticket.created_by == current_user.id
        )

    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this ticket"
        )

    ticket = query.first()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    return ticket



# =====================================
# CREATE TICKET API
# =====================================




@router.post(
    "/",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED
)
def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Get the current UTC time
    created_at = datetime.now(timezone.utc)

    # Calculate SLA deadlines based on ticket priority
    sla_deadlines = calculate_sla_deadlines(
        db=db,
        organization_id=current_user.organization_id,
        priority=ticket_data.priority,
        created_at=created_at
    )

    if not sla_deadlines:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No active SLA policy found for priority: {ticket_data.priority}"
        )

    # Create ticket with SLA deadlines
    new_ticket = Ticket(
        organization_id=current_user.organization_id,
        created_by=current_user.id,
        title=ticket_data.title,
        description=ticket_data.description,
        category=ticket_data.category,
        priority=ticket_data.priority,
        status="open",
        created_at=created_at,
        response_due_at=sla_deadlines["response_due_at"],
        resolution_due_at=sla_deadlines["resolution_due_at"]
    )

    db.add(new_ticket)
    db.flush()

    new_event = TicketEvent(
        ticket_id=new_ticket.id,
        user_id=current_user.id,
        event_type="ticket_created",
        old_value=None,
        new_value="open"
    )

    db.add(new_event)

    # Create system-wide audit log
    create_audit_log(
        db=db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="ticket_created",
        entity_type="ticket",
        entity_id=new_ticket.id,
        details={
            "title": new_ticket.title,
            "priority": new_ticket.priority,
            "status": new_ticket.status,
            "response_due_at": sla_deadlines["response_due_at"].isoformat(),
            "resolution_due_at": sla_deadlines["resolution_due_at"].isoformat()
        }
    )

    db.commit()
    db.refresh(new_ticket)

    return TicketResponse(
        id=str(new_ticket.id),
        title=new_ticket.title,
        description=new_ticket.description,
        category=new_ticket.category,
        priority=new_ticket.priority,
        status=new_ticket.status,
        created_at=new_ticket.created_at
    )

# =====================================
# VIEW MY TICKETS API
# =====================================

@router.get(
    "/my-tickets",
    response_model=list[TicketResponse]
)
def get_my_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tickets = db.query(Ticket).filter(
        Ticket.created_by == current_user.id,
        Ticket.organization_id == current_user.organization_id
    ).order_by(
        Ticket.created_at.desc()
    ).all()

    return [
        TicketResponse(
            id=str(ticket.id),
            title=ticket.title,
            description=ticket.description,
            category=ticket.category,
            priority=ticket.priority,
            status=ticket.status,
            created_at=ticket.created_at,

            first_response_at=ticket.first_response_at,
            response_due_at=ticket.response_due_at,
            resolved_at=ticket.resolved_at,
            resolution_due_at=ticket.resolution_due_at,
            response_breached=ticket.response_breached,
            resolution_breached=ticket.resolution_breached
        )
        for ticket in tickets
    ]


# =====================================
# VIEW ALL TICKETS API
# =====================================

@router.get(
    "/",
    response_model=list[TicketResponse]
)
def get_all_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin", "support_engineer")
    )
):
   
    ticket_query = db.query(Ticket).filter(
        Ticket.organization_id == current_user.organization_id
    )

    # Admin can view every ticket in the organization.
    if current_user.role == "admin":
        pass

    # Support engineers can view only their assigned tickets.
    elif current_user.role == "support_engineer":
        ticket_query = ticket_query.filter(
            Ticket.assigned_to == current_user.id
        )

    tickets = ticket_query.order_by(
        Ticket.created_at.desc()
    ).all()


    return [
        TicketResponse(
            id=str(ticket.id),
            title=ticket.title,
            description=ticket.description,
            category=ticket.category,
            priority=ticket.priority,
            status=ticket.status,
            created_at=ticket.created_at,

            first_response_at=ticket.first_response_at,
            response_due_at=ticket.response_due_at,
            resolved_at=ticket.resolved_at,
            resolution_due_at=ticket.resolution_due_at,
            response_breached=ticket.response_breached,
            resolution_breached=ticket.resolution_breached
        )
        for ticket in tickets
    ]


# =====================================
# UPDATE TICKET STATUS API
# =====================================




@router.patch(
    "/{ticket_id}/status",
    response_model=TicketResponse
)
def update_ticket_status(
    ticket_id: str,
    ticket_data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin", "support_engineer")
    )
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.organization_id == current_user.organization_id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    if ticket_data.status is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status is required"
        )

    allowed_statuses = [
        "open",
        "in_progress",
        "resolved",
        "closed"
    ]

    if ticket_data.status not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid ticket status"
        )

    old_status = ticket.status
    ticket.status = ticket_data.status

    if old_status != ticket_data.status:

        # Record resolution timestamp only on first resolution
        if (
            ticket_data.status == "resolved"
            and ticket.resolved_at is None
        ):
            resolved_at = datetime.now(timezone.utc)
            ticket.resolved_at = resolved_at

            # Check resolution SLA
            if ticket.resolution_due_at:
                ticket.resolution_breached = (
                    resolved_at > ticket.resolution_due_at
                )

            # Record resolution SLA event
            resolution_event = TicketEvent(
                ticket_id=ticket.id,
                user_id=current_user.id,
                event_type="resolution_recorded",
                old_value=None,
                new_value=resolved_at.isoformat()
            )

            db.add(resolution_event)

            # Create resolution audit log
            create_audit_log(
                db=db,
                organization_id=current_user.organization_id,
                user_id=current_user.id,
                action="ticket_resolution_recorded",
                entity_type="ticket",
                entity_id=ticket.id,
                details={
                    "resolved_at": resolved_at.isoformat(),
                    "resolution_breached": ticket.resolution_breached
                }
            )

        # Ticket-specific status event
        new_event = TicketEvent(
            ticket_id=ticket.id,
            user_id=current_user.id,
            event_type="status_changed",
            old_value=old_status,
            new_value=ticket_data.status
        )

        db.add(new_event)

        # System-wide status audit log
        create_audit_log(
            db=db,
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            action="ticket_status_updated",
            entity_type="ticket",
            entity_id=ticket.id,
            details={
                "old_status": old_status,
                "new_status": ticket_data.status
            }
        )

    db.commit()
    db.refresh(ticket)

    return TicketResponse(
        id=str(ticket.id),
        title=ticket.title,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        created_at=ticket.created_at,

        first_response_at=ticket.first_response_at,
        response_due_at=ticket.response_due_at,
        resolved_at=ticket.resolved_at,
        resolution_due_at=ticket.resolution_due_at,
        response_breached=ticket.response_breached,
        resolution_breached=ticket.resolution_breached
    )


# =====================================
# UPDATE TICKET PRIORITY API
# =====================================


@router.patch(
    "/{ticket_id}/priority",
    response_model=TicketResponse
)
def update_ticket_priority(
    ticket_id: str,
    ticket_data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin", "support_engineer")
    )
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.organization_id == current_user.organization_id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    if ticket_data.priority is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Priority is required"
        )

    allowed_priorities = ["low", "medium", "high", "critical"]

    if ticket_data.priority not in allowed_priorities:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid ticket priority"
        )

    old_priority = ticket.priority
    new_priority = ticket_data.priority

    if old_priority != new_priority:

        # Calculate deadlines using the original ticket creation time.
        sla_deadlines = calculate_sla_deadlines(
            db=db,
            organization_id=ticket.organization_id,
            priority=new_priority,
            created_at=ticket.created_at
        )

        if not sla_deadlines:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No active SLA policy found for this priority"
            )

        ticket.priority = new_priority

        ticket.response_due_at = sla_deadlines["response_due_at"]
        ticket.resolution_due_at = sla_deadlines["resolution_due_at"]

        # Record priority change.
        new_event = TicketEvent(
            ticket_id=ticket.id,
            user_id=current_user.id,
            event_type="priority_changed",
            old_value=old_priority,
            new_value=new_priority
        )
        db.add(new_event)

        # Record SLA deadline recalculation.
        sla_event = TicketEvent(
            ticket_id=ticket.id,
            user_id=current_user.id,
            event_type="sla_deadlines_recalculated",
            old_value=None,
            new_value=(
                f"Response: {ticket.response_due_at.isoformat()}, "
                f"Resolution: {ticket.resolution_due_at.isoformat()}"
            )
        )
        db.add(sla_event)

        create_audit_log(
            db=db,
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            action="ticket_priority_updated",
            entity_type="ticket",
            entity_id=ticket.id,
            details={
                "old_priority": old_priority,
                "new_priority": new_priority,
                "response_due_at": ticket.response_due_at.isoformat(),
                "resolution_due_at": ticket.resolution_due_at.isoformat()
            }
        )

    db.commit()
    db.refresh(ticket)

    return TicketResponse(
        id=str(ticket.id),
        title=ticket.title,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        created_at=ticket.created_at,

        first_response_at=ticket.first_response_at,
        response_due_at=ticket.response_due_at,
        resolved_at=ticket.resolved_at,
        resolution_due_at=ticket.resolution_due_at,
        response_breached=ticket.response_breached,
        resolution_breached=ticket.resolution_breached
    )


# =====================================
# DELETE TICKET API
# =====================================

@router.delete("/{ticket_id}")
def delete_ticket(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin")
    )
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.organization_id == current_user.organization_id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    db.delete(ticket)
    db.commit()

    return {
        "message": "Ticket deleted successfully",
        "ticket_id": ticket_id
    }


# =====================================
# ADD TICKET COMMENT API
# =====================================


@router.post(
    "/{ticket_id}/comments",
    response_model=TicketCommentResponse,
    status_code=status.HTTP_201_CREATED
)
def add_ticket_comment(
    ticket_id: str,
    comment_data: TicketCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket = get_accessible_ticket(
    ticket_id=ticket_id,
    db=db,
    current_user=current_user
)

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    new_comment = TicketComment(
        ticket_id=ticket.id,
        user_id=current_user.id,
        comment=comment_data.comment
    )

    db.add(new_comment)
    db.flush()

    # Track the first response from a support engineer
    if (
        current_user.role == "support_engineer"
        and ticket.first_response_at is None
    ):
        ticket.first_response_at = new_comment.created_at

        # Check whether the response met the SLA deadline
        if ticket.response_due_at:
            ticket.response_breached = (
                ticket.first_response_at > ticket.response_due_at
            )

        # Record the SLA response event
        response_event = TicketEvent(
            ticket_id=ticket.id,
            user_id=current_user.id,
            event_type="first_response_recorded",
            old_value=None,
            new_value=ticket.first_response_at.isoformat()
        )

        db.add(response_event)

        # Create audit log
        create_audit_log(
            db=db,
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            action="first_response_recorded",
            entity_type="ticket",
            entity_id=ticket.id,
            details={
                "response_breached": ticket.response_breached,
                "first_response_at": ticket.first_response_at.isoformat()
            }
        )

    db.commit()
    db.refresh(new_comment)

    return TicketCommentResponse(
        id=str(new_comment.id),
        ticket_id=str(new_comment.ticket_id),
        user_id=str(new_comment.user_id),
        user_name=current_user.full_name,
        comment=new_comment.comment,
        created_at=new_comment.created_at
    )


# =====================================
# VIEW TICKET COMMENTS API
# =====================================

@router.get(
    "/{ticket_id}/comments",
    response_model=list[TicketCommentResponse]
)
def get_ticket_comments(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket = get_accessible_ticket(
    ticket_id=ticket_id,
    db=db,
    current_user=current_user
)

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    comments = db.query(
        TicketComment,
        User.full_name
    ).join(
        User,
        TicketComment.user_id == User.id
    ).filter(
        TicketComment.ticket_id == ticket.id
    ).order_by(
        TicketComment.created_at.asc()
    ).all()

    return [
        TicketCommentResponse(
            id=str(comment.id),
            ticket_id=str(comment.ticket_id),
            user_id=str(comment.user_id),
            user_name=user_name,
            comment=comment.comment,
            created_at=comment.created_at
        )
        for comment, user_name in comments
    ]


@router.patch("/{ticket_id}/assign")
def assign_ticket(
    ticket_id: str,
    assignment: TicketAssign,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin", "support_engineer")
    )
):
    # Validate the ticket ID before using it in a database query.
    try:
        ticket_uuid = uuid.UUID(ticket_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid ticket ID"
        )

    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_uuid,
        Ticket.organization_id == current_user.organization_id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    # Validate the assigned support engineer ID.
    try:
        assigned_user_id = uuid.UUID(assignment.assigned_to)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID"
        )

    # Only active support engineers in the same organization can be assigned.
    support_engineer = db.query(User).filter(
        User.id == assigned_user_id,
        User.organization_id == current_user.organization_id,
        User.role == "support_engineer",
        User.is_active.is_(True)
    ).first()

    if not support_engineer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active support engineer not found"
        )

    old_assigned_to = ticket.assigned_to
    ticket.assigned_to = support_engineer.id

    # Record both the ticket event and system-wide audit log only when changed.
    if old_assigned_to != support_engineer.id:
        new_event = TicketEvent(
            ticket_id=ticket.id,
            user_id=current_user.id,
            event_type="ticket_assigned",
            old_value=str(old_assigned_to) if old_assigned_to else None,
            new_value=str(support_engineer.id)
        )
        db.add(new_event)

        create_audit_log(
            db=db,
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            action="ticket_assigned",
            entity_type="ticket",
            entity_id=ticket.id,
            details={
                "old_assigned_to": (
                    str(old_assigned_to) if old_assigned_to else None
                ),
                "new_assigned_to": str(support_engineer.id),
                "assigned_user_name": support_engineer.full_name
            }
        )

    db.commit()
    db.refresh(ticket)

    return {
        "message": "Ticket assigned successfully",
        "ticket_id": str(ticket.id),
        "assigned_to": str(support_engineer.id),
        "assigned_user_name": support_engineer.full_name
    }

@router.get("/assigned-to-me", response_model=list[TicketResponse])
def get_assigned_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("support_engineer"))
):
    tickets = db.query(Ticket).filter(
        Ticket.assigned_to == current_user.id,
        Ticket.organization_id == current_user.organization_id
    ).order_by(
        Ticket.created_at.desc()
    ).all()

    return [
        TicketResponse(
            id=str(ticket.id),
            title=ticket.title,
            description=ticket.description,
            category=ticket.category,
            priority=ticket.priority,
            status=ticket.status,
            created_at=ticket.created_at,

            first_response_at=ticket.first_response_at,
            response_due_at=ticket.response_due_at,
            resolved_at=ticket.resolved_at,
            resolution_due_at=ticket.resolution_due_at,
            response_breached=ticket.response_breached,
            resolution_breached=ticket.resolution_breached
        )
        for ticket in tickets
    ]


@router.get("/{ticket_id}/events", response_model=list[TicketEventResponse])
def get_ticket_events(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket = get_accessible_ticket(
    ticket_id=ticket_id,
    db=db,
    current_user=current_user
)

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    # Retrieve ticket events and user names
    events = db.query(
        TicketEvent,
        User.full_name
    ).outerjoin(
        User,
        TicketEvent.user_id == User.id
    ).filter(
        TicketEvent.ticket_id == ticket.id
    ).order_by(
        TicketEvent.created_at.desc()
    ).all()

    return [
        TicketEventResponse(
            id=str(event.id),
            ticket_id=str(event.ticket_id),
            user_id=str(event.user_id) if event.user_id else None,
            event_type=event.event_type,
            old_value=event.old_value,
            new_value=event.new_value,
            created_at=event.created_at,
            user_name=user_name
        )
        for event, user_name in events
    ]


# =====================================
# GET SINGLE TICKET BY ID API
# =====================================

@router.get(
    "/{ticket_id}",
    response_model=TicketResponse
)
def get_ticket_by_id(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket = get_accessible_ticket(
        ticket_id=ticket_id,
        db=db,
        current_user=current_user
    )

    return TicketResponse(
        id=str(ticket.id),
        title=ticket.title,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        created_at=ticket.created_at,

        first_response_at=ticket.first_response_at,
        response_due_at=ticket.response_due_at,
        resolved_at=ticket.resolved_at,
        resolution_due_at=ticket.resolution_due_at,

        response_breached=ticket.response_breached,
        resolution_breached=ticket.resolution_breached
    )



