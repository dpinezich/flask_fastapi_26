"""Showcase: customising OpenAPI / Swagger UI with rich metadata.

Start (in this example's folder):
    uvicorn app:app --reload --port 5401
Open:
    http://127.0.0.1:5401/docs
    http://127.0.0.1:5401/redoc
    http://127.0.0.1:5401/openapi.json
"""
import inspect
from datetime import date, datetime, timezone

from fastapi import Body, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

app = FastAPI(
    title="Bookings API",
    version="1.0.0",
    # cleandoc removes the indentation; otherwise Markdown turns 4+ spaces into a code block
    description=inspect.cleandoc("""
        ## Bookings API

        Internal API for the hotel-reservation system.

        ### Endpoints
        - `POST /bookings` — Create a booking
        - `GET /bookings` — Search bookings
    """),
    contact={"name": "Platform Team", "email": "platform@example.com"},
    openapi_tags=[
        {"name": "bookings", "description": "Create and manage bookings."},
        {"name": "health", "description": "Liveness/readiness probes."},
    ],
)


class BookingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    guest_name: str = Field(
        ...,
        min_length=1,
        max_length=80,
        description="Full name of the primary guest.",
        examples=["Ada Lovelace", "Alan Turing"],
    )
    guest_email: EmailStr = Field(
        ...,
        description="Email address for confirmation.",
        examples=["ada@example.com"],
    )
    check_in: date = Field(..., description="ISO date (YYYY-MM-DD).")
    check_out: date = Field(..., description="ISO date (YYYY-MM-DD).")
    guests: int = Field(default=1, ge=1, le=8, description="Number of guests (1–8).")

    @model_validator(mode="after")
    def _date_order(self) -> "BookingIn":
        if self.check_in >= self.check_out:
            raise ValueError("check_out must be after check_in")
        return self


class BookingOut(BaseModel):
    id: int
    guest_name: str
    guest_email: EmailStr
    check_in: date
    check_out: date
    guests: int
    created_at: datetime


_bookings: dict[int, BookingOut] = {}
_next_id = 1


@app.post(
    "/bookings",
    response_model=BookingOut,
    status_code=status.HTTP_201_CREATED,
    tags=["bookings"],
    summary="Create a booking",
    description="Creates a booking; returns it with an assigned `id` and `created_at`.",
    response_description="The created booking",
    responses={
        409: {"description": "Room already booked for the requested range."},
        422: {"description": "Invalid input (dates, guest count, …)."},
    },
)
def create_booking(
    payload: BookingIn = Body(
        openapi_examples={
            "simple": {
                "summary": "Single guest, one night",
                "value": {
                    "guest_name": "Ada Lovelace",
                    "guest_email": "ada@example.com",
                    "check_in": "2026-05-01",
                    "check_out": "2026-05-02",
                    "guests": 1,
                },
            },
            "family": {
                "summary": "Family of four, weekend",
                "value": {
                    "guest_name": "Alan Turing",
                    "guest_email": "alan@example.com",
                    "check_in": "2026-06-12",
                    "check_out": "2026-06-14",
                    "guests": 4,
                },
            },
        },
    ),
):
    global _next_id
    bid = _next_id
    _next_id += 1
    record = BookingOut(id=bid, created_at=datetime.now(timezone.utc), **payload.model_dump())
    _bookings[bid] = record
    return record


@app.get(
    "/bookings",
    response_model=list[BookingOut],
    tags=["bookings"],
    summary="List bookings",
)
def list_bookings():
    return list(_bookings.values())


@app.get(
    "/bookings/{booking_id}",
    response_model=BookingOut,
    tags=["bookings"],
    summary="Fetch one booking",
    responses={404: {"description": "Not found"}},
)
def get_booking(booking_id: int):
    if booking_id not in _bookings:
        raise HTTPException(404, "Booking not found")
    return _bookings[booking_id]


@app.get("/healthz", tags=["health"], summary="Liveness probe")
def healthz():
    return {"status": "ok"}
