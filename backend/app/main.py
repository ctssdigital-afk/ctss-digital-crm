import logging
import uuid
from datetime import datetime, timezone
from typing import Annotated, Literal, get_args

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.auth import (
    SESSION_COOKIE_NAME,
    create_session_token,
    require_admin,
    require_trusted_origin,
    verify_google_claims,
)
from app.config import get_settings
from app.database import get_db
from app.email_service import send_confirmation_email
from app.models import AdminUser, Customer, ServiceRequest
from app.schemas import (
    ContactCreate,
    ContactResponse,
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
    GoogleLoginRequest,
    NoteCreate,
    NoteUpdate,
    RequestCreate,
    RequestResponse,
    RequestUpdate,
    RequestStatus,
    StatusUpdate,
)

logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title="Chinni Lawn & Sprinkler Services", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DbSession = Annotated[Session, Depends(get_db)]
AdminEmail = Annotated[str, Depends(require_admin)]
admin_router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/auth/config")
def auth_config() -> dict[str, str]:
    return {"google_client_id": settings.google_client_id}


@app.post("/api/auth/google")
def google_login(
    payload: GoogleLoginRequest,
    request: Request,
    response: Response,
    db: DbSession,
) -> dict[str, str]:
    require_trusted_origin(request)
    if not settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured",
        )
    claims = verify_google_claims(payload.credential, settings.google_client_id)
    email = claims["email"]
    admin = db.get(AdminUser, email)
    if admin is None or not admin.is_active:
        logger.warning("Rejected admin sign-in for allowlisted email %s", email)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is not an active admin")

    admin.last_login_at = datetime.now(timezone.utc)
    db.commit()
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=create_session_token(email),
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="strict",
        max_age=settings.session_jwt_expiry_minutes * 60,
        path="/",
    )
    return {"email": email}


@app.get("/api/auth/session")
def get_admin_session(admin_email: AdminEmail) -> dict[str, str]:
    return {"email": admin_email}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response) -> dict[str, str]:
    require_trusted_origin(request)
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="strict",
        path="/",
    )
    return {"status": "ok"}


@app.post(
    "/api/customers",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_customer(payload: CustomerCreate, db: DbSession) -> Customer:
    customer = Customer(**payload.model_dump())
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


@app.get(
    "/api/customers",
    response_model=list[CustomerResponse],
    dependencies=[Depends(require_admin)],
)
def list_customers(
    db: DbSession,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
) -> list[Customer]:
    return db.query(Customer).order_by(Customer.customer_id).offset(skip).limit(limit).all()


@app.get(
    "/api/customers/{customer_id}",
    response_model=CustomerResponse,
    dependencies=[Depends(require_admin)],
)
def get_customer(customer_id: int, db: DbSession) -> Customer:
    return _get_customer_or_404(db, customer_id)


@app.put(
    "/api/customers/{customer_id}",
    response_model=CustomerResponse,
    dependencies=[Depends(require_admin)],
)
def update_customer(customer_id: int, payload: CustomerUpdate, db: DbSession) -> Customer:
    customer = _get_customer_or_404(db, customer_id)
    for key, value in payload.model_dump().items():
        setattr(customer, key, value)
    db.commit()
    db.refresh(customer)
    return customer


@app.delete(
    "/api/customers/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def delete_customer(customer_id: int, db: DbSession) -> Response:
    customer = _get_customer_or_404(db, customer_id)
    db.delete(customer)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This customer has service requests and cannot be deleted.",
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/api/requests",
    response_model=RequestResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_request(payload: RequestCreate, db: DbSession) -> ServiceRequest:
    _get_customer_or_404(db, payload.customer_id)
    request = ServiceRequest(**payload.model_dump())
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


@app.get(
    "/api/requests",
    response_model=list[RequestResponse],
    dependencies=[Depends(require_admin)],
)
def list_requests(
    db: DbSession,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
) -> list[ServiceRequest]:
    return db.query(ServiceRequest).order_by(ServiceRequest.request_id).offset(skip).limit(limit).all()


@app.get(
    "/api/requests/{request_id}",
    response_model=RequestResponse,
    dependencies=[Depends(require_admin)],
)
def get_request(request_id: int, db: DbSession) -> ServiceRequest:
    return _get_request_or_404(db, request_id)


@app.put(
    "/api/requests/{request_id}",
    response_model=RequestResponse,
    dependencies=[Depends(require_admin)],
)
def update_request(
    request_id: int,
    payload: RequestUpdate,
    db: DbSession,
    admin_email: AdminEmail,
) -> ServiceRequest:
    request = _get_request_or_404(db, request_id)
    _get_customer_or_404(db, payload.customer_id)
    updated_values = payload.model_dump()
    updated_details = dict(updated_values["request_details"])
    history = request.request_details.get("status_history")
    history = list(history) if isinstance(history, list) else []
    if request.request_details.get("status") != updated_details.get("status"):
        if updated_details.get("status") not in get_args(RequestStatus):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Status must be one of the supported request statuses",
            )
        history.append(
            {
                "status": updated_details.get("status"),
                "timestamp": _utc_timestamp(),
                "user": admin_email,
            }
        )
        updated_details["updated_at"] = _utc_timestamp()
    updated_details["status_history"] = history
    updated_values["request_details"] = updated_details
    for key, value in updated_values.items():
        setattr(request, key, value)
    db.commit()
    db.refresh(request)
    return request


@app.delete(
    "/api/requests/{request_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def delete_request(request_id: int, db: DbSession) -> Response:
    request = _get_request_or_404(db, request_id)
    db.delete(request)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/api/contact", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
def submit_contact(
    payload: ContactCreate,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> ContactResponse:
    customer_details = {
        "address": payload.address,
        "email": str(payload.email),
        "phone": payload.phone,
    }
    request_details = {
        "customer_snapshot": {"name": payload.name, **customer_details},
        "request_text": payload.service_request,
        "service_activity": payload.service_request,
        "notes": "",
        "invoice_information": {},
        "status": "requested",
        "created_at": _utc_timestamp(),
        "updated_at": _utc_timestamp(),
    }

    try:
        with db.begin():
            customer = Customer(customer_name=payload.name, customer_details=customer_details)
            db.add(customer)
            db.flush()
            request = ServiceRequest(customer_id=customer.customer_id, request_details=request_details)
            db.add(request)
            db.flush()
            customer_id = customer.customer_id
            request_id = request.request_id
    except IntegrityError as exc:
        logger.exception("Could not save contact request")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="We could not save your request right now. Please try again.",
        ) from exc

    background_tasks.add_task(send_confirmation_email, str(payload.email), payload.name)
    return ContactResponse(customer_id=customer_id, request_id=request_id)


@admin_router.get("/requests")
def list_admin_requests(
    db: DbSession,
    tab: Literal["ongoing", "paid"] = Query(...),
) -> list[dict]:
    requests = (
        db.query(ServiceRequest)
        .options(joinedload(ServiceRequest.customer))
        .all()
    )
    matching = [
        item
        for item in requests
        if (item.request_details.get("status") == "paid") == (tab == "paid")
    ]
    matching.sort(
        key=lambda item: (
            str(item.request_details.get("created_at") or ""),
            item.request_id,
        ),
        reverse=True,
    )
    return [_admin_request_summary(item) for item in matching]


@admin_router.patch("/requests/{request_id}/status")
def update_admin_request_status(
    request_id: int,
    payload: StatusUpdate,
    db: DbSession,
    admin_email: AdminEmail,
) -> dict:
    request = _get_request_or_404(db, request_id)
    details = dict(request.request_details)
    if details.get("status") != payload.status:
        history = details.get("status_history")
        history = list(history) if isinstance(history, list) else []
        history.append(
            {
                "status": payload.status,
                "timestamp": _utc_timestamp(),
                "user": admin_email,
            }
        )
        details["status"] = payload.status
        details["status_history"] = history
        details["updated_at"] = _utc_timestamp()
        request.request_details = details
        db.commit()
        db.refresh(request)
    return _admin_request_summary(request)


@admin_router.get("/requests/{request_id}/notes")
def list_request_notes(request_id: int, db: DbSession) -> list[dict]:
    request = _get_request_or_404(db, request_id)
    notes = request.request_details.get("notes")
    return notes if isinstance(notes, list) else []


@admin_router.post("/requests/{request_id}/notes", status_code=status.HTTP_201_CREATED)
def add_request_note(
    request_id: int,
    payload: NoteCreate,
    db: DbSession,
    admin_email: AdminEmail,
) -> dict:
    request = _get_request_or_404(db, request_id)
    details = dict(request.request_details)
    notes = details.get("notes")
    notes = list(notes) if isinstance(notes, list) else []
    note = {
        "id": str(uuid.uuid4()),
        "text": payload.text,
        "timestamp": _utc_timestamp(),
        "user": admin_email,
    }
    notes.append(note)
    details["notes"] = notes
    details["updated_at"] = _utc_timestamp()
    request.request_details = details
    db.commit()
    return note


@admin_router.patch("/requests/{request_id}/notes/{note_id}")
def update_request_note(
    request_id: int,
    note_id: str,
    payload: NoteUpdate,
    db: DbSession,
) -> dict:
    request = _get_request_or_404(db, request_id)
    details = dict(request.request_details)
    notes = details.get("notes")
    notes = list(notes) if isinstance(notes, list) else []
    for index, note in enumerate(notes):
        if isinstance(note, dict) and note.get("id") == note_id:
            updated_note = {**note, "text": payload.text}
            notes[index] = updated_note
            details["notes"] = notes
            details["updated_at"] = _utc_timestamp()
            request.request_details = details
            db.commit()
            return updated_note
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")


@admin_router.delete(
    "/requests/{request_id}/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_request_note(request_id: int, note_id: str, db: DbSession) -> Response:
    request = _get_request_or_404(db, request_id)
    details = dict(request.request_details)
    notes = details.get("notes")
    notes = list(notes) if isinstance(notes, list) else []
    filtered_notes = [
        note for note in notes
        if not isinstance(note, dict) or note.get("id") != note_id
    ]
    if len(filtered_notes) == len(notes):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    details["notes"] = filtered_notes
    details["updated_at"] = _utc_timestamp()
    request.request_details = details
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _admin_request_summary(request: ServiceRequest) -> dict:
    details = request.request_details
    return {
        "request_id": request.request_id,
        "customer_id": request.customer_id,
        "customer_name": request.customer.customer_name,
        "customer_details": request.customer.customer_details,
        "request_details": details,
        "request_text": details.get("request_text") or details.get("service_activity") or "",
        "status": details.get("status"),
        "date_received": details.get("created_at"),
    }


def _get_customer_or_404(db: Session, customer_id: int) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return customer


def _get_request_or_404(db: Session, request_id: int) -> ServiceRequest:
    request = db.get(ServiceRequest, request_id)
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    return request


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


app.include_router(admin_router)
