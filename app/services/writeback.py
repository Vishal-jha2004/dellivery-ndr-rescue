from app.services.reattempt import validate_reattempt


def schedule_delivery_reattempt(
    tms_client,
    awb,
    date,
    slot,
    note,
    idempotency_key,
    customer_confirmed
):
    """Validate and schedule a confirmed delivery reattempt."""

    if not customer_confirmed:
        return {
            "success": False,
            "message": "Customer confirmation is required."
        }

    is_valid, message = validate_reattempt(date, slot)

    if not is_valid:
        return {
            "success": False,
            "message": message
        }

    if not idempotency_key or not idempotency_key.strip():
        return {
            "success": False,
            "message": "Idempotency key is required."
        }

    response = tms_client.schedule_reattempt(
        awb=awb,
        date=date,
        slot=slot,
        note=note,
        idempotency_key=idempotency_key
    )

    return {
        "success": True,
        "message": "Delivery reattempt scheduled successfully.",
        "tms_response": response.json()
    }

def update_customer_address(
    tms_client,
    awb,
    line1,
    landmark,
    city,
    pincode,
    idempotency_key,
    customer_confirmed
):
    """Validate and update a confirmed customer address."""

    if not customer_confirmed:
        return {
            "success": False,
            "message": "Customer confirmation is required."
        }

    if not all([line1, city, pincode]):
        return {
            "success": False,
            "message": "Complete address, city and pincode are required."
        }

    if not idempotency_key or not idempotency_key.strip():
        return {
            "success": False,
            "message": "Idempotency key is required."
        }

    pincode_response = tms_client.check_pincode(pincode)
    pincode_data = pincode_response.json()

    if not pincode_data.get("valid"):
        return {
            "success": False,
            "message": "Invalid pincode."
        }

    if not pincode_data.get("serviceable"):
        return {
            "success": False,
            "message": "Delivery is not available at this pincode."
        }

    response = tms_client.update_address(
        awb=awb,
        line1=line1,
        landmark=landmark,
        city=city,
        pincode=pincode,
        idempotency_key=idempotency_key
    )

    return {
        "success": True,
        "message": "Customer address updated successfully.",
        "tms_response": response.json()
    }

def switch_customer_to_prepaid(
    tms_client,
    awb,
    idempotency_key,
    customer_confirmed
):
    """Switch a confirmed shipment to prepaid."""

    if not customer_confirmed:
        return {
            "success": False,
            "message": "Customer confirmation is required."
        }

    if not idempotency_key or not idempotency_key.strip():
        return {
            "success": False,
            "message": "Idempotency key is required."
        }

    response = tms_client.switch_to_prepaid(
        awb=awb,
        idempotency_key=idempotency_key
    )

    return {
        "success": True,
        "message": "Payment mode changed to prepaid successfully.",
        "tms_response": response.json()
    }

def confirm_return_to_origin(
    tms_client,
    awb,
    reason,
    idempotency_key,
    customer_confirmed
):
    """Confirm RTO only after customer confirmation."""

    if not customer_confirmed:
        return {
            "success": False,
            "message": "Customer confirmation is required."
        }

    if not reason or not reason.strip():
        return {
            "success": False,
            "message": "RTO reason is required."
        }

    if not idempotency_key or not idempotency_key.strip():
        return {
            "success": False,
            "message": "Idempotency key is required."
        }

    response = tms_client.confirm_rto(
        awb=awb,
        reason=reason,
        idempotency_key=idempotency_key
    )

    return {
        "success": True,
        "message": "Return to origin confirmed successfully.",
        "tms_response": response.json()
    }

def process_customer_opt_out(
    tms_client,
    awb,
    idempotency_key
):
    """Register customer opt-out in TMS."""

    if not idempotency_key or not idempotency_key.strip():
        return {
            "success": False,
            "message": "Idempotency key is required."
        }

    response = tms_client.opt_out(
        awb=awb,
        idempotency_key=idempotency_key
    )

    return {
        "success": True,
        "message": "Customer opt-out registered successfully.",
        "tms_response": response.json()
    }