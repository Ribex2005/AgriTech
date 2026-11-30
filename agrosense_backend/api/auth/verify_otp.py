from rest_framework.decorators import api_view
from rest_framework.response import Response
from api.mongo_client import get_db
from .jwt_utils import generate_token
from datetime import datetime
import uuid


def generate_user_id():
    return f"USR_{uuid.uuid4().hex[:6]}"


@api_view(["POST"])
def verify_otp(request):
    email = request.data.get("email")
    otp = request.data.get("otp")
    name = request.data.get("name")  # optional

    if not email or not otp:
        return Response(
            {"message": "Email and OTP are required"},
            status=400
        )

    db = get_db()
    if db is None:
        return Response(
            {"message": "Database service unavailable"},
            status=503
        )

    now = datetime.utcnow()

    # Check OTP validity (and expiry if stored)
    record = db.otp_store.find_one({
        "email": email,
        "otp": otp,
        "$or": [
            {"expires_at": {"$gt": now}},
            {"expires_at": {"$exists": False}},
        ],
    })

    if not record:
        return Response(
            {"message": "Invalid or expired OTP"},
            status=400
        )

    # Find or create user
    user = db.users.find_one({"email": email})

    if not user:
        user = {
            "user_id": generate_user_id(),
            "email": email,
            "name": name if name else email.split("@")[0],
            "language": "en",
            "is_verified": True,
            "created_at": now,
            "last_login": now,
        }
        db.users.insert_one(user)
    else:
        update_data = {"last_login": now}
        if name:
            update_data["name"] = name

        db.users.update_one(
            {"email": email},
            {"$set": update_data}
        )

        # Refresh user object
        user = db.users.find_one({"email": email})

    # OTP is single-use, so delete it
    db.otp_store.delete_many({"email": email})

    # Generate JWT token
    token = generate_token(user["user_id"])

    # Return token and user info
    return Response({
        "message": "Login successful",
        "user_id": user["user_id"],
        "email": email,
        "token": token
    })
